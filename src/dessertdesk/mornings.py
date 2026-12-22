"""Simulate delivery mornings: which pitches became orders, and how many boxes one rider lands in time.

The page repeats this file in JavaScript. Both use the same small random generator, so both get the same answer.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .places import KM_LAT, KM_LON


def rolls(leads: np.ndarray, draws: np.ndarray) -> np.ndarray:
    """One number in [0, 1) per lead and morning (mulberry32). A lead keeps its luck whichever plan it is in."""
    with np.errstate(over="ignore"):
        a = (leads.astype(np.uint32)[:, None] + np.uint32(1)) * np.uint32(1000003) + (draws.astype(np.uint32) + np.uint32(1)) * np.uint32(7919)
        a = a + np.uint32(0x6D2B79F5)
        t = (a ^ (a >> np.uint32(15))) * (np.uint32(1) | a)
        t = (t + (t ^ (t >> np.uint32(7))) * (np.uint32(61) | t)) ^ t
        return (t ^ (t >> np.uint32(14))) / 4294967296


def nearest_first(start: list[float], away: list[list[float]]) -> list[int]:
    """Ride to the nearest stop left, again and again."""
    left, order = list(range(len(start))), []
    row = start
    while left:
        best = min(left, key=row.__getitem__)
        left.remove(best)
        order.append(best)
        row = away[best]
    return order


def untangle(order: list[int], start: list[float], away: list[list[float]]) -> list[int]:
    """2-opt for a one-way ride: turn a stretch of the ride around while that makes it shorter."""
    n, better = len(order), True
    while better:
        better = False
        for i in range(n - 1):
            before = start if i == 0 else away[order[i - 1]]
            for j in range(i + 1, n):
                old = before[order[i]] + (away[order[j]][order[j + 1]] if j + 1 < n else 0)
                new = before[order[j]] + (away[order[i]][order[j + 1]] if j + 1 < n else 0)
                if new < old - 1e-9:
                    order[i : j + 1] = order[i : j + 1][::-1]
                    better = True
    return order


@dataclass
class Desk:
    """Everything needed to judge a pitching plan from one kitchen."""

    leads: pd.DataFrame
    kitchen: tuple[float, float]
    cfg: dict

    def __post_init__(self):
        self.y = self.leads["lat"].to_numpy() * KM_LAT
        self.x = self.leads["lon"].to_numpy() * KM_LON
        run, kinds = self.cfg["run"], self.cfg["kinds"]
        self.home = np.hypot(self.y - self.kitchen[0] * KM_LAT, self.x - self.kitchen[1] * KM_LON) * run["detour"]
        self.away = np.hypot(self.y[:, None] - self.y, self.x[:, None] - self.x)
        self.road = self.away * run["detour"]
        kind = self.leads["kind"]
        self.chance = kind.map({k: v["wins"] for k, v in kinds.items()}).to_numpy(float)
        self.earns = kind.map({k: v["order"] * self.cfg["margin"] for k, v in kinds.items()}).to_numpy(float)
        self.won = rolls(np.arange(len(self.leads)), np.arange(self.cfg["mornings"])) < self.chance[:, None]

    def ride(self, stops: list[int], tidy: bool = True) -> tuple[list[int], float, int]:
        """The order of stops, the road km there and back, and how many stops are reached in time."""
        if not len(stops):
            return [], 0.0, 0
        start, away = self.home[stops].tolist(), self.road[np.ix_(stops, stops)].tolist()
        order = nearest_first(start, away)
        if tidy:
            order = untangle(order, start, away)
        run, clock, total, on_time = self.cfg["run"], 0.0, 0.0, 0
        for i, stop in enumerate(order):
            leg = start[stop] if i == 0 else away[order[i - 1]][stop]
            total += leg
            clock += leg / run["kmh"] * 60
            on_time += clock <= run["minutes"]  # the box is handed over on arrival; paperwork follows
            clock += run["minutes_per_stop"]
        return [stops[i] for i in order], total + start[order[-1]], on_time

    def judge(self, plan: list[int], mornings: int | None = None, tidy: bool = True) -> dict:
        """Averages over many mornings. A late box earns nothing."""
        plan = np.sort(np.asarray(plan, dtype=int))
        orders = landed = road = money = 0.0
        n = mornings or self.cfg["mornings"]
        for m in range(n):
            stops = plan[self.won[plan, m]].tolist()
            order, distance, on_time = self.ride(stops, tidy)
            orders += len(stops)
            landed += on_time
            road += distance
            money += self.earns[order[:on_time]].sum() - distance * self.cfg["run"]["rs_per_km"]
        return {"orders": orders / n, "on_time": landed / n, "km": road / n, "earns": money / n}

    def street(self, centre: int, taken: set[int]) -> list[int]:
        """One pitching day: the doors nearest to a starting door that nobody has pitched yet."""
        near = np.argsort(self.away[centre], kind="stable")
        return [int(i) for i in near if int(i) not in taken][: self.cfg["pitches_per_day"]]