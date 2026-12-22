import pandas as pd
import pytest

from dessertdesk import places

AREAS = pd.DataFrame({"name": ["West", "East"], "lat": [17.4, 17.4], "lon": [78.3, 78.6]})


def sort(cfg, *rows):
    raw = pd.DataFrame([{"id": i, "name": n, "kind": k, "branded": b, "lat": 17.4 + i / 100, "lon": 78.31} for i, (n, k, b) in enumerate(rows)])
    return places.sort_leads(raw, AREAS, cfg)


@pytest.mark.parametrize(
    ("name", "kind", "why"),
    [
        ("Cafe Coffee Day", "cafe", "chain"),
        ("Cafe Coffe day", "cafe", "chain"),
        ("Starbucks", "cafe", "chain"),
        ("Pizza Hut", "restaurant", "chain"),
        ("Just Bake", "cafe", "rival"),
        ("Theory Cafe & Desert Bar", "cafe", "rival"),
        ("Conçu", "cafe", "rival"),
        ("Swathi Tiffins", "cafe", "poor fit"),
        ("JNTUH - CANTEEN", "cafe", "poor fit"),
        ("Muthoot Finance", "office", "not an office"),
        ("SK Fast Food", "office", "not an office"),
    ],
)
def test_who_is_left_out_and_why(cfg, name, kind, why):
    keep, out = sort(cfg, (name, kind, False), ("Lush Cafe", "cafe", False))
    assert list(keep["name"]) == ["Lush Cafe"] and out == {why: 1}


@pytest.mark.parametrize(
    ("name", "kind"), [("Paradise Cafe", "cafe"), ("Cafe Latte", "cafe"), ("Google", "office"), ("Autumn Leaf", "cafe"), ("The Messy Fork", "restaurant")]
)
def test_good_buyers_stay(cfg, name, kind):
    assert len(sort(cfg, (name, kind, False))[0]) == 1


def test_a_brand_tag_marks_a_chain(cfg):
    assert sort(cfg, ("Plain Name", "cafe", True), ("Lush Cafe", "cafe", False))[1] == {"chain": 1}


def test_everyone_is_counted_once(cfg, root):
    raw = places.read(root / "data" / "leads.csv", ["id", "name", "kind", "branded", "lat", "lon"])
    keep, out = places.sort_leads(raw, places.read(root / "data" / "areas.csv", ["name", "lat", "lon"]), cfg)
    assert len(keep) + sum(out.values()) == len(raw)


def test_one_place_mapped_twice_is_one_lead(cfg):
    raw = pd.DataFrame([{"id": i, "name": n, "kind": "cafe", "branded": False, "lat": 17.4, "lon": 78.31} for i, n in enumerate(["Rio Cafe", "rio cafe "])])
    keep, out = places.sort_leads(raw, AREAS, cfg)
    assert len(keep) == 1 and out == {"mapped twice": 1} and keep["area"][0] == "West"


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("name,lat\nA,17.4\n", "no column lon"),
        ("name,lat,lon\n", "is empty"),
        ("name,lat,lon\n,17.4,78.4\n", "without a name"),
        ("name,lat,lon\nA,12.9,77.6\n", "outside Hyderabad"),
    ],
)
def test_bad_files_are_refused(tmp_path, text, message):
    (tmp_path / "x.csv").write_text(text, encoding="utf-8")
    with pytest.raises(places.DataError, match=message):
        places.read(tmp_path / "x.csv", ["name", "lat", "lon"])


def test_an_unknown_kitchen_is_refused():
    with pytest.raises(places.DataError, match="no suburb called Venus"):
        places.find_kitchen(AREAS, "Venus")