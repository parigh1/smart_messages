import csv

# the dataset wraps every "real" sentence in one of these filler openers,
# probably to make plain string matching harder. stripping them first makes
# every other regex in the project much simpler.
PREFIXES = [
    "For today: ", "Quick update: ", "FYI: ", "One more thing: ",
    "Please note: ", "Important: ", "Just checking\u2014", "Can you help? ",
    "Hi, ", "Remember that ", "Just so you know, ",
]


def strip_prefix(text):
    for p in PREFIXES:
        if text.startswith(p):
            return text[len(p):]
    return text


def load_messages(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    # dataset is already chronological but sort anyway in case someone
    # re-exports/reorders the csv later
    rows.sort(key=lambda r: r["timestamp"])
    return rows


def load_mandatory_ids(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [row["message_id"] for row in csv.DictReader(f)]
