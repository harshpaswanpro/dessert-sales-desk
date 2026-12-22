from itertools import permutations

import numpy as np
import pytest

from dessertdesk import plan
from dessertdesk.mornings import Desk, nearest_first, rolls, untangle
from dessertdesk.places import km

KITCHEN = (17.4, 78.4)


def test_the_dice_match_the_page():
    """Worked out with the JavaScript version, so the page and the code agree."""
    got = rolls(np.array([0, 5, 1252]), np.array([0, 299]))[:, 0].tolist()
    assert got == pytest.approx([0.21178210200741887, 0.8959157795179635, 0.6953200022689998], abs=1e-12)


def test_the_dice_are_fair():
    r = rolls(np.arange(1200), np.arange(300))
    assert abs(r.mean() - 0.5) < 0.005 and abs((r < 0.06).mean() - 0.06) < 0.002
    assert abs(np.corrcoef(r[:, 0], r[:, 1])[0, 1]) < 0.1 and abs(np.corrcoef(r[0], r[1])[0, 1]) < 0.2


def test_a_known_ride(cfg, make_leads):
    desk = Desk(make_leads([("cafe", 6), ("cafe", 3)]), KITCHEN, cfg)
    order, road, on_time = desk.ride([0, 1])
    assert order == [1, 0] and on_time == 2 and road == pytest.approx(12 * 1.4, rel=1e-6)


def test_a_box_that_arrives_late_does_not_count(cfg, make_leads):
    reach = cfg["run"]["kmh"] * cfg["run"]["minutes"] / 60 / cfg["run"]["detour"]
    desk = Desk(make_leads([("cafe", reach - 0.1), ("cafe", reach + 0.1)]), KITCHEN, cfg)
    assert desk.ride([0])[2] == 1 and desk.ride([1])[2] == 0


def test_nobody_won_means_no_ride(cfg, make_leads):
    assert Desk(make_leads([("cafe", 1)]), KITCHEN, cfg).ride([]) == ([], 0.0, 0)


def test_rides_are_close_to_the_shortest_possible():
    rng, extra = np.random.default_rng(3), []
    for _ in range(40):
        p = rng.random((7, 2))
        start, away = np.hypot(*p.T).tolist(), np.hypot(*(p[:, None] - p).transpose(2, 0, 1)).tolist()

        def length(o, start=start, away=away):
            return start[o[0]] + sum(away[a][b] for a, b in zip(o, o[1:], strict=False))

        first = nearest_first(start, away)
        tidy = untangle(list(first), start, away)
        assert sorted(tidy) == list(range(7)) and length(tidy) <= length(first) + 1e-9
        extra.append(length(tidy) / min(length(o) for o in permutations(range(7))))
    assert np.mean(extra) < 1.03


def test_a_day_is_the_nearest_doors_not_yet_taken(cfg, make_leads):
    desk = Desk(make_leads([("office", e) for e in range(20)]), KITCHEN, cfg)
    assert sorted(desk.street(0, {1, 2})) == [0, *range(3, 14)]


def test_each_plan_spends_the_same_pitches_and_never_twice(cfg, root):
    from dessertdesk import places

    areas = places.read(root / "data" / "areas.csv", ["name", "lat", "lon"])
    leads, _ = places.sort_leads(places.read(root / "data" / "leads.csv", ["id", "name", "kind", "branded", "lat", "lon"]), areas, cfg)
    desk = Desk(leads, places.find_kitchen(areas, "Madhapur"), cfg)
    street = [i for day in plan.by_street(desk, areas, mornings=10) for i in day]
    for chosen in (plan.by_list(desk), plan.by_distance(desk), street):
        assert len(chosen) == len(set(chosen)) == 120
    assert set(leads.loc[plan.by_list(desk), "kind"]) == {"cafe"}


def test_the_plan_prefers_a_cluster_to_scattered_doors(cfg, make_leads):
    """Twelve cafes on one corner, twelve spread 3 km apart. One day to spend."""
    import pandas as pd

    leads = make_leads([("cafe", 5 + i / 100) for i in range(12)] + [("cafe", -3 * i) for i in range(1, 13)])
    areas = pd.DataFrame({"name": ["Corner", "Spread"], "lat": [17.4, 17.4], "lon": [78.4 + 5 / 106.2, 78.4 - 20 / 106.2]})
    days = plan.by_street(Desk(leads, KITCHEN, {**cfg, "days": 1}), areas)
    assert [sorted(day) for day in days] == [list(range(12))]


def test_distance():
    assert km(17.4, 78.4, 17.5, 78.4) == pytest.approx(11.07, abs=0.02) and km(17.4, 78.4, 17.4, 78.5) == pytest.approx(10.62, abs=0.02)