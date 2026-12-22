from datetime import date

import pandas as pd
import pytest

from dessertdesk import crm, proof
from dessertdesk.experiment import compare, people_needed, win_rate
from dessertdesk.places import DataError

ACCOUNT = {"name": "Lush Cafe", "area": "Kondapur", "doors": 12}


def problems(text, cfg):
    return dict(proof.check(text, "Lush Cafe", proof.facts_for(ACCOUNT, cfg)))


def test_the_standard_message_passes(cfg):
    assert problems(proof.first_message(ACCOUNT, cfg, "Madhapur"), cfg) == {}


@pytest.mark.parametrize(
    ("text", "caught"),
    [
        ("Lush Cafe, 500 cafes already buy from us. Shall we talk?", "500"),
        ("Lush Cafe, sales rise 30% with us. Shall we talk?", "30%"),
        ("Lush Cafe, we make the best brownies. Shall we talk?", "best"),
        ("I hope this message finds you well, Lush Cafe. Shall we talk?", "hope this message finds you"),
        ("Hello Lush Cafe, is [Owner name] free?", "[Owner name]"),
        ("Hello Rio Cafe, shall we talk?", "Lush Cafe"),
        ("Hello Lush Cafe, we deliver desserts.", "?"),
        ("Lush Cafe " + "word " * 90 + "?", "93 words"),
    ],
)
def test_careless_messages_are_caught(cfg, text, caught):
    assert caught in problems(text, cfg)


def test_a_number_in_the_accounts_own_name_is_not_a_claim(cfg):
    assert proof.check("Hello Cafe 555, shall we talk?", "Cafe 555", proof.facts_for(ACCOUNT, cfg)) == []


def test_words_are_matched_whole(cfg):
    assert "best" not in problems("Lush Cafe, which asbestos? Bestow?", cfg)


def test_a_small_test_is_too_early_and_a_big_one_is_not():
    assert compare(40, 400, 52, 400)["verdict"] == "too early to say"
    assert compare(300, 3000, 390, 3000)["verdict"] == "B is better"
    assert compare(390, 3000, 300, 3000)["verdict"] == "B is worse"


def test_the_sample_size_finds_the_lift_four_times_in_five():
    import numpy as np

    n, rng = people_needed(0.10, 0.03), np.random.default_rng(1)
    hits = [compare(int(a), n, int(b), n)["verdict"] == "B is better" for a, b in zip(rng.binomial(n, 0.10, 2000), rng.binomial(n, 0.13, 2000), strict=True)]
    assert n == 1772 and 0.77 < sum(hits) / 2000 < 0.83


def test_impossible_tests_are_refused():
    with pytest.raises(ValueError):
        compare(11, 10, 1, 10)
    with pytest.raises(ValueError):
        people_needed(0.5, 0.6)


def test_win_rate_range():
    low, high = win_rate(3, 40)
    assert low == pytest.approx(0.0258, abs=1e-3) and high == pytest.approx(0.1986, abs=1e-3)
    assert win_rate(0, 0) == (0.0, 1.0)


@pytest.fixture
def table(make_leads, cfg):
    return crm.accounts(make_leads([("cafe", i) for i in range(4)]), [[0, 1], [2], [], [], [], [3]], "Madhapur", cfg)


def test_the_second_week_starts_after_a_weekend(table):
    assert list(table["Pitch date"]) == ["2027-01-04", "2027-01-04", "2027-01-05", "2027-01-11"]
    assert table.loc[0, ["Follow-up 1", "Follow-up 2", "Follow-up 3"]].tolist() == ["2027-01-06", "2027-01-09", "2027-01-14"]


def test_the_plan_must_start_on_a_monday(make_leads, cfg):
    with pytest.raises(DataError, match="Monday"):
        crm.accounts(make_leads([("cafe", 1)]), [[0]], "Madhapur", {**cfg, "start": date(2027, 1, 5)})


def test_the_weekly_report_counts_what_the_file_says(table, tmp_path):
    table["Stage"] = ["Won", "Pitched", "To pitch", "To pitch"]
    table.to_csv(tmp_path / "crm.csv", index=False)
    note = crm.report(tmp_path / "crm.csv", date(2027, 1, 7), 0.15)
    assert "| Won | 1 |" in note and "1 of 2 (50%)" in note and "**Pitches behind plan:** 1" in note
    assert "**Open accounts due a follow-up:** 1\n- Place 1" in note


def test_an_untouched_file_claims_no_wins(table, tmp_path):
    table.to_csv(tmp_path / "crm.csv", index=False)
    note = crm.report(tmp_path / "crm.csv", date(2027, 1, 4), 0.15)
    assert "nothing pitched yet" in note and "**Pitches behind plan:** 0" in note


def test_a_misspelt_stage_is_refused(table, tmp_path):
    table.assign(Stage="won!").to_csv(tmp_path / "crm.csv", index=False)
    with pytest.raises(DataError, match="stage this report does not know"):
        crm.report(tmp_path / "crm.csv", date(2027, 1, 4), 0.15)


def test_the_board_covers_14_days_and_every_task_has_proof(table):
    board = crm.tasks(table, date(2027, 1, 4))
    assert board["Due Date"].min() == "2027-01-04" and board["Due Date"].max() <= "2027-01-17"
    assert board["Notes"].str.startswith("Done when: ").all() and set(board["Section/Column"]) == {"Audit", "Build", "Ship", "Pitch"}
    assert pd.to_datetime(board["Due Date"]).map(lambda d: d.weekday()).max() < 5