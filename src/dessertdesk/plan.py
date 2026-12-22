"""Three ways to spend the same number of pitches."""

import numpy as np
import pandas as pd

from .mornings import Desk
from .places import km


def by_list(desk: Desk) -> list[int]:
    """Work down a downloaded list: every cafe in alphabetical order, then restaurants."""
    rank = {"cafe": 0, "restaurant": 1, "office": 2}
    table = desk.leads.assign(_k=desk.leads["kind"].map(rank), _n=desk.leads["name"].str.lower())
    return [int(i) for i in table.sort_values(["_k", "_n", "id"]).index[: desk.cfg["days"] * desk.cfg["pitches_per_day"]]]


def by_distance(desk: Desk) -> list[int]:
    """Knock on the doors nearest the kitchen."""
    return [int(i) for i in np.argsort(desk.home, kind="stable")[: desk.cfg["days"] * desk.cfg["pitches_per_day"]]]


def by_street(desk: Desk, areas: pd.DataFrame, mornings: int = 60) -> list[list[int]]:
    """Add one pitching day at a time, each on the streets that raise the average morning most."""
    away = km(areas["lat"].to_numpy()[:, None], areas["lon"].to_numpy()[:, None], desk.leads["lat"].to_numpy(), desk.leads["lon"].to_numpy())
    centres = sorted({int(i) for i in away.argmin(axis=1)})
    days, taken = [], set()
    for _ in range(desk.cfg["days"]):
        options = {tuple(desk.street(c, taken)) for c in centres}
        flat = sorted(taken)
        scored = [(round(desk.judge([*flat, *o], mornings, tidy=False)["earns"], 6), o) for o in sorted(options)]
        best = max(scored, key=lambda s: s[0])[1]
        days.append(list(best))
        taken |= set(best)
    return days


def three_ways(leads: pd.DataFrame, areas: pd.DataFrame, kitchen: tuple[float, float], cfg: dict) -> tuple[dict, dict, list[list[int]]]:
    desk = Desk(leads, kitchen, cfg)
    days = by_street(desk, areas)
    chosen = {"list": by_list(desk), "near": by_distance(desk), "street": [i for day in days for i in day]}
    scores = {k: {n: round(float(v), 2) for n, v in desk.judge(p).items()} for k, p in chosen.items()}
    return chosen, scores, days
