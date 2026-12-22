"""Did an offer really work, or was it luck?"""

from math import ceil, sqrt

Z = 1.96  # 95%


def compare(orders_a: int, seen_a: int, orders_b: int, seen_b: int) -> dict:
    """The change from offer A to offer B in points, with a 95% interval, and a plain verdict."""
    if not (0 <= orders_a <= seen_a and 0 <= orders_b <= seen_b and seen_a and seen_b):
        raise ValueError("orders cannot be more than the people who saw the offer")
    a, b = orders_a / seen_a, orders_b / seen_b
    # adding one order and one refusal to each side keeps the interval honest when counts are small
    a2, b2 = (orders_a + 1) / (seen_a + 2), (orders_b + 1) / (seen_b + 2)
    spread = Z * sqrt(a2 * (1 - a2) / (seen_a + 2) + b2 * (1 - b2) / (seen_b + 2))
    low, high = b2 - a2 - spread, b2 - a2 + spread
    verdict = "B is better" if low > 0 else "B is worse" if high < 0 else "too early to say"
    return {"a": a, "b": b, "low": low, "high": high, "verdict": verdict}


def people_needed(base: float, lift: float) -> int:
    """People each offer must be shown to, to notice a rise of `lift` four times out of five."""
    if not (0 < base < 1 and lift > 0 and base + lift < 1):
        raise ValueError("base and base + lift must lie between 0 and 1")
    new = base + lift
    return ceil((Z + 0.8416) ** 2 * (base * (1 - base) + new * (1 - new)) / lift**2)


def win_rate(won: int, asked: int) -> tuple[float, float]:
    """Wilson 95% range for a win rate."""
    if not asked:
        return 0.0, 1.0
    p, z2 = won / asked, Z * Z
    middle, spread = p + z2 / (2 * asked), Z * sqrt(p * (1 - p) / asked + z2 / (4 * asked**2))
    return (middle - spread) / (1 + z2 / asked), (middle + spread) / (1 + z2 / asked)