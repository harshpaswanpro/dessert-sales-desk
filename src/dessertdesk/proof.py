"""Check an outreach message before it is sent. Every number must be a known fact, and empty praise is flagged.

Rules only, no language model: the same message always gets the same answer.
"""

import re

PRAISE = (
    "best", "finest", "world-class", "world class", "amazing", "incredible", "unforgettable", "irresistible", "premium quality", "unmatched",
    "no. 1", "number one", "guaranteed", "guarantee", "100%", "everyone loves", "highest quality", "mouth-watering", "mouthwatering",
)
STOCK = (
    "hope this message finds you", "hope this finds you", "in today's", "fast-paced", "elevate", "delve", "game-changer", "game changer",
    "take your business to the next level", "seamless", "unlock", "revolutionize", "synergy", "look no further",
)
NUMBER = re.compile(r"\d[\d,]*(?::\d\d)?(?:\.\d+)?%?")
MOST_WORDS = 80


def facts_for(account: dict, cfg: dict) -> dict[str, str]:
    """The only numbers a message to this account may use, and where each comes from."""
    return {
        str(account["doors"]): f"doors on the plan for {account['area']} that day",
        cfg["run"]["leaves"]: "when the rider leaves (config.yml)",
        cfg["run"]["arrives"]: "when every box must have arrived (config.yml)",
    }


def check(message: str, name: str, facts: dict[str, str]) -> list[tuple[str, str]]:
    """Problems as (the words, why). An empty list means the message can go."""
    low, found = message.lower().replace("\u2019", "'"), []
    if name.lower().replace("\u2019", "'") not in low:
        found.append((name, "the account's own name is missing"))
    for gap in re.findall(r"\[[^\]]*\]|\{[^}]*\}|\bXX+\b", message):
        found.append((gap, "a blank was left unfilled"))
    without_name = re.sub(re.escape(name), " ", message, flags=re.I)
    for number in dict.fromkeys(NUMBER.findall(without_name)):
        if number.rstrip(",.") not in facts:
            found.append((number, "no record backs this number"))
    for words, why in ((PRAISE, "praise without proof"), (STOCK, "stock phrase")):
        found += [(w, why) for w in words if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", low)]
    if "?" not in message:
        found.append(("?", "it asks for nothing"))
    count = len(message.split())
    if count > MOST_WORDS:
        found.append((f"{count} words", f"longer than {MOST_WORDS} words"))
    return found


def first_message(account: dict, cfg: dict, kitchen: str) -> str:
    return (
        f"Hello, is this {account['name']}? I'm calling from a dessert kitchen in {kitchen}. We make brownies, tres leches and kunafa for cafes and offices, "
        f"delivered by {cfg['run']['arrives']} in the morning. We are visiting {account['doors']} places around {account['area']} that day. "
        "May I bring a small tasting box for whoever chooses your desserts?"
    )