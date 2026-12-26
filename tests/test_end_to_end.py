import json
import re
import shutil

import pandas as pd
import pytest

from dessertdesk.__main__ import main


@pytest.fixture(scope="module")
def built(root, tmp_path_factory):
    out = tmp_path_factory.mktemp("project")
    shutil.copytree(root / "data", out / "data")
    shutil.copy(root / "config.yml", out)
    assert main(["--root", str(out), "run"]) == 0
    return out


def summary(folder):
    return json.loads((folder / "results" / "summary.json").read_text(encoding="utf-8"))


def test_the_published_numbers_are_reproduced(built, root):
    assert summary(built) == summary(root)


def test_the_readme_quotes_the_real_numbers(root):
    text, s = (root / "README.md").read_text(encoding="utf-8"), summary(root)
    for key in ("list", "near", "street"):
        assert f"₹{s['plans'][key]['earns']:,.0f}" in text and f"{s['plans'][key]['km']:.0f} km" in text
    assert f"{s['leads']:,} real" in text


def test_the_main_finding_holds_from_every_kitchen(built):
    for plans in summary(built)["kitchens"].values():
        assert plans["list"]["orders"] > plans["street"]["orders"]
        assert plans["street"]["earns"] > plans["near"]["earns"] > plans["list"]["earns"]


def test_the_page_is_one_file_with_everything_inside(built):
    html = (built / "docs" / "tool" / "index.html").read_text(encoding="utf-8")
    data = json.loads(re.search(r"^const D=(.*);$", html, re.M).group(1))
    assert len(data["leads"]) == summary(built)["leads"] and "<script src" not in html and "<link" not in html.replace('<link rel="canonical"', "")
    for kitchen in data["kitchens"].values():
        assert len({i for day in kitchen["days"] for i in day}) == 120


def test_the_crm_file_is_ready_to_import(built):
    crm = pd.read_csv(built / "results" / "crm_accounts.csv")
    assert len(crm) == 120 and crm["Map link"].is_unique and (crm["Stage"] == "To pitch").all()
    assert not crm["First message"].str.contains(r"\{|\[").any()


def test_the_report_command_reads_the_crm_file(built, capsys):
    assert main(["--root", str(built), "report", str(built / "results" / "crm_accounts.csv"), "--today", "2027-01-15"]) == 0
    assert "| To pitch | 120 |" in capsys.readouterr().out


def test_the_check_command_blocks_a_bad_message(built, capsys):
    assert main(["--root", str(built), "check", "The best desserts, Rio Cafe!", "--name", "Rio Cafe"]) == 1
    assert "best" in capsys.readouterr().out


def test_no_contact_details_are_published(built, root):
    for path in [*(root / "data").glob("*.csv"), built / "results" / "crm_accounts.csv"]:
        text = pd.read_csv(path).select_dtypes(exclude="number").drop(columns=["line", "Map link"], errors="ignore").to_csv(index=False)
        assert not re.search(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)", text) and not re.search(r"\w@[\w-]+\.[a-z]", text)


def test_a_missing_file_gives_a_clean_error(tmp_path, root):
    shutil.copy(root / "config.yml", tmp_path)
    assert main(["--root", str(tmp_path), "run"]) == 1