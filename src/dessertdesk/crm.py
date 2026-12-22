"""Turn the plan into files a CRM and a task board can import, and read the CRM file back as a weekly report."""

from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from . import proof
from .experiment import win_rate
from .places import DataError

STAGES = ["To pitch", "Pitched", "Tasting", "Won", "Lost"]
FOLLOW_UPS = (2, 5, 10)  # days after the pitch

# day, column, task, what counts as done
TASKS = [
    (1, "Audit", "List every open B2B lead and who last spoke to them", "One list, no duplicates, each with an owner and a next date"),
    (1, "Audit", "Read every delivery-app listing as a customer would", "Name, photo, price, weight and allergens checked on each item; gaps counted"),
    (2, "Audit", "Ride along on one morning delivery and time it", "Leave, arrive and hand-over times for every stop"),
    (2, "Build", "Import crm_accounts.csv and set up the five stages", "120 accounts in, each with a pitch day and three follow-up dates"),
    (3, "Build", "Replace the guesses in config.yml with real numbers", "Kitchen address, order value, margin and minutes per stop; plan run again"),
    (4, "Ship", "Fix the ten worst listing gaps", "Before and after screenshots, with the date"),
    (5, "Ship", "Report week 1", "Pitches, tastings, wins, boxes on time, overdue follow-ups"),
    (8, "Build", "Put the dispatch and hygiene checklists on the task board", "Used on three mornings in a row, with every box signed"),
    (9, "Ship", "Start one offer test on one dessert", "Success measure and number of people written down before it starts"),
    (10, "Ship", "Send tasting boxes to ten food creators near won accounts", "Boxes sent, posts made and orders with their code counted"),
    (11, "Build", "Automate the daily sales and dispatch note", "Sent by 12:00 with no typing; checked by hand against two days"),
    (12, "Ship", "Report week 2 and choose the next streets", "Real win rate beside the guess; keep, change or stop each street"),
]


def accounts(leads: pd.DataFrame, days: list[list[int]], kitchen: str, cfg: dict) -> pd.DataFrame:
    start = cfg["start"]
    if start.weekday() != 0:
        raise DataError("start in config.yml must be a Monday")
    rows = []
    for d, stops in enumerate(days):
        when = start + timedelta(days=d // 5 * 7 + d % 5)
        for i in stops:
            lead = leads.loc[i]
            account = {"name": lead["name"], "area": lead["area"], "doors": len(stops)}
            message = proof.first_message(account, cfg, kitchen)
            problems = proof.check(message, account["name"], proof.facts_for(account, cfg))
            if problems:
                raise DataError(f"the first message for {account['name']} fails its own check: {problems}")
            rows.append(
                {
                    "Company name": lead["name"],
                    "City": "Hyderabad",
                    "Area": lead["area"],
                    "Type": lead["kind"].title(),
                    "Stage": STAGES[0],
                    "Pitch date": when.isoformat(),
                    **{f"Follow-up {n}": (when + timedelta(days=gap)).isoformat() for n, gap in enumerate(FOLLOW_UPS, 1)},
                    "Assumed order (Rs)": cfg["kinds"][lead["kind"]]["order"],
                    "Map link": f"https://www.openstreetmap.org/{lead['type']}/{lead['id']}",
                    "First message": message,
                    "Decision maker": "",
                    "Notes": "",
                }
            )
    return pd.DataFrame(rows)


def tasks(crm: pd.DataFrame, start: date) -> pd.DataFrame:
    """The 14-day board, in the column names that Asana's CSV import expects."""
    rows = [(start + timedelta(days=day - 1), column, task, done) for day, column, task, done in TASKS]
    for when, day in crm.groupby("Pitch date"):
        places = ", ".join(day["Area"].value_counts().index[:2])
        rows.append((date.fromisoformat(when), "Pitch", f"Pitch {len(day)} doors around {places}", "Every door has a stage, a name and a next date in the CRM"))
    rows.sort(key=lambda r: (r[0], r[1]))
    return pd.DataFrame([{"Task Name": t, "Section/Column": c, "Due Date": w.isoformat(), "Notes": f"Done when: {d}"} for w, c, t, d in rows])


def report(path: Path, today: date, assumed: float) -> str:
    """A weekly note in Markdown from the CRM file. It counts only what the file says."""
    crm = pd.read_csv(path)
    missing = {"Company name", "Area", "Stage", "Pitch date", "Follow-up 1", "Follow-up 2", "Follow-up 3"} - set(crm.columns)
    if missing:
        raise DataError(f"{path.name} has no column {', '.join(sorted(missing))}")
    odd = set(crm["Stage"]) - set(STAGES)
    if odd:
        raise DataError(f"{path.name} has a stage this report does not know: {', '.join(sorted(map(str, odd)))}")
    count = crm["Stage"].value_counts().reindex(STAGES, fill_value=0)
    asked = int(count.drop("To pitch").sum())
    won = int(count["Won"])
    low, high = win_rate(won, asked)
    day = today.isoformat()
    late = crm[(crm["Stage"] == "To pitch") & (crm["Pitch date"] < day)]
    waiting = crm[crm["Stage"].isin(["Pitched", "Tasting"]) & (crm["Follow-up 1"] <= day)]
    lines = [f"# Sales note, {day}", "", "| Stage | Accounts |", "|---|---|", *[f"| {s} | {n} |" for s, n in count.items()], ""]
    if asked:
        lines.append(f"**Win rate:** {won} of {asked} ({won / asked:.0%}). The true rate could be {low:.0%} to {high:.0%}. The plan assumed {assumed:.0%}.")
    else:
        lines.append("**Win rate:** nothing pitched yet.")
    lines += ["", f"**Pitches behind plan:** {len(late)}", "", f"**Open accounts due a follow-up:** {len(waiting)}"]
    lines += [f"- {r['Company name']} ({r['Area']}), pitched {r['Pitch date']}" for _, r in waiting.head(10).iterrows()]
    areas = crm[crm["Stage"] != "To pitch"].groupby("Area")["Stage"].agg(asked="size", won=lambda x: (x == "Won").sum())
    if won:
        top = areas.sort_values(["won", "asked"], ascending=[False, True]).head(3)
        lines += ["", "**Where it is working:** " + "; ".join(f"{a} {int(r.won)} of {int(r.asked)}" for a, r in top.iterrows() if r.won)]
    return "\n".join(lines) + "\n"