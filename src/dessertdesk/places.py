"""Load and check the map data, and decide who is worth a street visit."""

from pathlib import Path

import numpy as np
import pandas as pd

BOX = {"lat": (17.2, 17.65), "lon": (78.2, 78.7)}
KM_LAT, KM_LON = 110.7, 106.2  # km per degree at Hyderabad


class DataError(ValueError):
    """The input data cannot be used as it is."""


def km(lat_a, lon_a, lat_b, lon_b):
    """Straight-line km, good to well under 1% inside one city."""
    return np.hypot((np.asarray(lat_a) - lat_b) * KM_LAT, (np.asarray(lon_a) - lon_b) * KM_LON)


def read(path: Path, columns: list[str]) -> pd.DataFrame:
    table = pd.read_csv(path)
    missing = set(columns) - set(table.columns)
    if missing:
        raise DataError(f"{path.name} has no column {', '.join(sorted(missing))}")
    if table.empty:
        raise DataError(f"{path.name} is empty")
    if table["name"].isna().any():
        raise DataError(f"{path.name} has rows without a name")
    for axis, (low, high) in BOX.items():
        if not table[axis].between(low, high).all():
            raise DataError(f"{path.name} has places outside Hyderabad")
    return table


def sort_leads(raw: pd.DataFrame, areas: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, dict]:
    """Keep independent buyers. Count everyone left out, by reason, so nothing disappears quietly."""
    unknown = set(raw["kind"]) - set(cfg["kinds"])
    if unknown:
        raise DataError(f"leads.csv has a kind that config.yml does not: {', '.join(sorted(unknown))}")
    low = raw["name"].str.lower().str.strip()
    office = raw["kind"] == "office"

    def says(key: str) -> pd.Series:
        return low.str.contains(cfg[key].replace("(", "(?:"), regex=True)

    reason = pd.Series("", index=raw.index)
    for label, rows in (
        ("chain", ~office & (raw["branded"] | says("chains"))),
        ("rival", ~office & says("rivals")),
        ("poor fit", ~office & says("poor_fit")),
        ("not an office", office & says("not_offices")),
    ):
        reason[(reason == "") & rows] = label
    repeat = pd.DataFrame({"n": low, "a": raw["lat"].round(3), "b": raw["lon"].round(3)}).duplicated()
    reason[(reason == "") & repeat] = "mapped twice"
    keep = raw[reason == ""].drop(columns="branded").reset_index(drop=True)
    away = km(keep["lat"].to_numpy()[:, None], keep["lon"].to_numpy()[:, None], areas["lat"].to_numpy(), areas["lon"].to_numpy())
    keep = keep.assign(area=areas["name"].to_numpy()[away.argmin(axis=1)])
    return keep, reason[reason != ""].value_counts().sort_index().to_dict()


def find_kitchen(areas: pd.DataFrame, name: str) -> tuple[float, float]:
    row = areas[areas["name"] == name]
    if row.empty:
        raise DataError(f"areas.csv has no suburb called {name}")
    return float(row["lat"].iloc[0]), float(row["lon"].iloc[0])