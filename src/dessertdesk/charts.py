"""Two pictures for the README: the average morning, and the same comparison under other assumptions."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, SOFT, COCOA, CREAM, CHERRY = "#2e1a12", "#7b6455", "#6b3a22", "#e6d3b8", "#c2303a"
NAMES = {"list": "Down a cafe list", "near": "Nearest the kitchen", "street": "Street by street"}


def draw(folder: Path, summary: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 3))
    for y, key in enumerate(["street", "near", "list"]):
        plan = summary["plans"][key]
        late = plan["orders"] - plan["on_time"]
        ax.barh(y, plan["on_time"], color=COCOA, height=0.6)
        ax.barh(y, late, left=plan["on_time"] + 0.06, color=CREAM, height=0.6)
        ax.text(plan["on_time"] / 2, y, f"{plan['on_time']:.0f} on time", color="white", ha="center", va="center")
        if late > 1:
            ax.text(plan["on_time"] + late / 2, y, f"{late:.0f} late", color=INK, ha="center", va="center")
        ax.text(plan["orders"] + 0.3, y, f"Rs {plan['earns']:,.0f} a morning, {plan['km']:.0f} km", color=INK, va="center")
    ax.set_yticks(range(3), [NAMES[k] for k in ("street", "near", "list")])
    ax.set_xlim(0, 25)
    ax.set_xticks([])
    ax.spines[["top", "right", "bottom", "left"]].set_visible(False)
    ax.tick_params(length=0, labelcolor=INK)
    ax.set_title("120 pitches, one rider: orders on an average morning", loc="left", color=INK)
    fig.savefig(folder / "mornings.png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    rows = [("As planned", summary["plans"]), *[(w["change"], w["plans"]) for w in summary["what_if"]]][::-1]
    fig, ax = plt.subplots(figsize=(8, 0.55 * len(rows) + 1.2))
    for y, (_, plans) in enumerate(rows):
        values = {k: plans[k]["earns"] for k in NAMES}
        ax.plot([min(values.values()), max(values.values())], [y, y], color=CREAM, lw=3, zorder=1)
        for key, colour in (("list", SOFT), ("near", "#d99a3d"), ("street", CHERRY)):
            ax.scatter(values[key], y, s=80, color=colour, edgecolor="white", linewidth=1.5, zorder=2, label=NAMES[key] if y == 0 else None)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.set_xlim(0, None)
    ax.set_xlabel("Rs earned on an average morning, after ingredients and riding", color=SOFT)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0, colors=SOFT)
    ax.tick_params(axis="y", labelcolor=INK)
    ax.legend(loc="lower center", bbox_to_anchor=(0.4, 1), ncol=3, frameon=False, labelcolor=INK)
    fig.savefig(folder / "what_if.png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)