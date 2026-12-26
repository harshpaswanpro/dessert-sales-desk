"""Write docs/tool/index.html: one self-contained page, the city as a slab of brownie."""

import json
from pathlib import Path

import pandas as pd

from . import crm, proof


def page_data(leads: pd.DataFrame, roads: pd.DataFrame, kitchens: dict, board: pd.DataFrame, cfg: dict, summary: dict) -> dict:
    areas, kinds = sorted(leads["area"].unique()), list(cfg["kinds"])

    def line(text: str) -> list[float]:
        return [round(float(v), 4) for pair in text.split(",") for v in pair.split(" ")]

    return {
        "areas": areas,
        "kinds": kinds,
        "leads": [[r.lat, r.lon, kinds.index(r.kind), areas.index(r.area), r.name] for r in leads.itertuples(index=False)],
        "roads": [[r.kind[0], line(r.line)] for r in roads.itertuples(index=False)],
        "kitchens": kitchens,
        "terms": {k: cfg[k] for k in ("days", "pitches_per_day", "run", "kinds", "margin", "mornings")},
        "board": board.values.tolist(),
        "start": cfg["start"].isoformat(),
        "stages": crm.STAGES,
        "rules": {"praise": proof.PRAISE, "stock": proof.STOCK, "words": proof.MOST_WORDS},
        "summary": summary,
    }


def write_page(out: Path, data: dict) -> None:
    template = Path(__file__).with_name("report_template.html").read_text(encoding="utf-8")
    if template.count("/*DATA*/null") != 1:
        raise ValueError("the page template has no single data slot")
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(template.replace("/*DATA*/null", text), encoding="utf-8", newline="\n")