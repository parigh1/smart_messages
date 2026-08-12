import re
from pipeline import sensitive, extractor

PROMO_PATTERN = re.compile(r"use code save\d+|% off|discount|flash sale|cashback|reward points|"
                            r"premium plan|subscription|limited-time offer|free delivery|you may like our", re.I)

PERSONAL_PATTERNS = [
    re.compile(r"for my profile|personal note|emergency contact", re.I),
    re.compile(r"\bi (?:prefer|am vegetarian|live near|usually study|use dark mode|drink coffee|might prefer)", re.I),
    re.compile(r"my (?:favourite language|t-shirt size)", re.I),
]

GENERAL_INFO_HINTS = re.compile(
    r"training material|laptop battery|building entrance|webinar recording|wi-fi will be under maintenance|"
    r"shuttle leaves|project folder was reorganized|cafeteria closes|new python version|report template|"
    r"public holiday|extended weekend hours|weather forecast|working hours|registration desk opens|"
    r"login details separately|asked whether the demo was ready", re.I)


def classify(row):
    text = row["message"]

    hits = sensitive.detect(text)
    if hits:
        kind = hits[0]["sensitivity_type"].replace("_", " ")
        return {
            "message_id": row["message_id"],
            "category": "sensitive_information",
            "confidence": 0.97,
            "reason": f"message contains a {kind}, matching a known sensitive-data pattern.",
        }

    task = extractor.extract_task(row)
    if task:
        return {
            "message_id": row["message_id"],
            "category": "action_required",
            "confidence": 0.93,
            "reason": f"message asks the recipient to do something ('{task['title']}').",
        }

    event = extractor.extract_event(row)
    if event:
        return {
            "message_id": row["message_id"],
            "category": "meeting_or_event",
            "confidence": 0.93,
            "reason": f"message describes a scheduled meeting/event ('{event['title']}').",
        }

    if PROMO_PATTERN.search(text):
        return {
            "message_id": row["message_id"],
            "category": "promotional",
            "confidence": 0.9,
            "reason": "message advertises a discount, offer, or plan upgrade.",
        }

    if any(p.search(text) for p in PERSONAL_PATTERNS):
        return {
            "message_id": row["message_id"],
            "category": "personal_information",
            "confidence": 0.85,
            "reason": "message shares a personal preference or profile detail about the sender.",
        }

    if GENERAL_INFO_HINTS.search(text):
        return {
            "message_id": row["message_id"],
            "category": "general_information",
            "confidence": 0.8,
            "reason": "message is a plain factual/status update with nothing actionable or sensitive in it.",
        }

    # nothing matched - still bucket it somewhere instead of leaving it out,
    # but flag the low confidence so it's easy to find and review by hand
    return {
        "message_id": row["message_id"],
        "category": "general_information",
        "confidence": 0.5,
        "reason": "no rule matched confidently, defaulted to general information for manual review.",
    }
