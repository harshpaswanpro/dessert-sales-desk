"""dessertdesk run                       rebuild results/, assets/ and docs/tool/index.html from data/
dessertdesk report crm_accounts.csv    a weekly note from a CRM file you have updated
dessertdesk check "message" --name X   look for unproven claims in a message
"""

import argparse
import copy
import json
import logging
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

from . import charts, crm, places, plan, proof, site

log = logging.getLogger("dessertdesk")

WHAT_IF = {
    "Rider averages 25 km/h": {"run": {"kmh": 25}},
    "Four hours to deliver": {"run": {"minutes": 240}},
    "Every pitch has the same odds": {"kinds": {k: {"wins": 0.08} for k in ("cafe", "restaurant", "office")}},
    "Half as many wins": {"kinds": {"cafe": {"wins": 0.075}, "restaurant": {"wins": 0.03}, "office": {"wins": 0.02}}},
}


def settings(root: Path) -> dict:
    cfg = yaml.safe_load((root / "config.yml").read_text(encoding="utf-8"))
    hour, minute = map(int, cfg["run"]["leaves"].split(":"))
    end = hour * 60 + minute + cfg["run"]["minutes"]
    cfg["run"]["arrives"] = f"{end // 60:02d}:{end % 60:02d}"
    return cfg


def changed(cfg: dict, change: dict) -> dict:
    new = copy.deepcopy(cfg)
    for part, values in change.items():
        for key, value in values.items():
            if isinstance(value, dict):
                new[part][key].update(value)
            else:
                new[part][key] = value
    return new


def run(root: Path) -> dict:
    cfg, data = settings(root), root / "data"
    areas = places.read(data / "areas.csv", ["name", "lat", "lon"])
    raw = places.read(data / "leads.csv", ["type", "id", "name", "kind", "branded", "lat", "lon"])
    leads, left_out = places.sort_leads(raw, areas, cfg)
    log.info("%s places on the map, %s worth a visit, left out: %s", len(raw), len(leads), left_out)

    spots = {name: places.find_kitchen(areas, name) for name in cfg["kitchens"]}
    home = cfg["kitchens"][0]
    jobs = [(spot, cfg) for spot in spots.values()] + [(spots[home], changed(cfg, change)) for change in WHAT_IF.values()]
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:  # each case is planned on its own, so the answers do not change
        done = list(pool.map(plan.three_ways, *zip(*[(leads, areas, *job) for job in jobs], strict=True)))

    kitchens = {}
    for (name, spot), (chosen, scores, days) in zip(spots.items(), done, strict=False):
        kitchens[name] = {"at": spot, "days": days, "list": chosen["list"], "near": chosen["near"], "scores": scores}
        log.info("%s: list Rs %.0f, nearest Rs %.0f, street Rs %.0f a morning", name, *(scores[k]["earns"] for k in ("list", "near", "street")))
    first = kitchens[home]
    what_if = [{"change": label, "plans": scores} for label, (_, scores, _) in zip(WHAT_IF, done[len(spots) :], strict=True)]
    summary = {
        "mapped": len(raw),
        "leads": len(leads),
        "kinds": {k: int((leads["kind"] == k).sum()) for k in cfg["kinds"]},
        "left_out": left_out,
        "kitchen": home,
        "pitches": cfg["days"] * cfg["pitches_per_day"],
        "plans": first["scores"],
        "days": [leads.loc[d, "area"].value_counts().index[0] for d in first["days"]],
        "kitchens": {k: v["scores"] for k, v in kitchens.items()},
        "what_if": what_if,
    }

    results = root / "results"
    results.mkdir(exist_ok=True)
    table = crm.accounts(leads, first["days"], home, cfg)
    board = crm.tasks(table, cfg["start"])
    for name, frame in (("crm_accounts.csv", table), ("board_14_days.csv", board)):
        frame.to_csv(results / name, index=False, lineterminator="\n", encoding="utf-8")
    text = json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False)
    (results / "summary.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    charts.draw(root / "assets", summary)
    site.write_page(root / "docs" / "tool" / "index.html", site.page_data(leads, pd.read_csv(data / "roads.csv"), kitchens, board, cfg, summary))
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dessertdesk", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("run")
    weekly = commands.add_parser("report")
    weekly.add_argument("file", type=Path)
    weekly.add_argument("--today", type=date.fromisoformat, default=date.today())
    message = commands.add_parser("check")
    message.add_argument("message")
    message.add_argument("--name", required=True)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        if args.command == "run":
            run(args.root)
        elif args.command == "report":
            kinds = settings(args.root)["kinds"]
            crm_kinds = pd.read_csv(args.file)["Type"].str.lower().map({k: v["wins"] for k, v in kinds.items()})
            print(crm.report(args.file, args.today, float(crm_kinds.mean())))
        else:
            cfg = settings(args.root)
            account = {"name": args.name, "area": "that area", "doors": cfg["pitches_per_day"]}
            problems = proof.check(args.message, args.name, proof.facts_for(account, cfg))
            print("\n".join(f"- {words}: {why}" for words, why in problems) or "Nothing to fix.")
            return 1 if problems else 0
    except (places.DataError, FileNotFoundError, ValueError, KeyError) as error:
        log.error("%s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())