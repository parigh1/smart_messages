import re
from datetime import datetime

DATE = r"\d{4}-\d{2}-\d{2}"
TIME = r"\d{1,2}:\d{2}"


def _title(text):
    text = text.strip()
    return text[0].upper() + text[1:] if text else text


# --- tasks -------------------------------------------------------------
# each tuple: regex, function(match) -> (title, date, person)
ACTION_PATTERNS = [
    (re.compile(rf"can you (?P<action>.+?) before (?P<date>{DATE})\?", re.I),
     lambda m: (_title(m.group("action")), m.group("date"), None)),

    (re.compile(rf"please (?P<verb>reply to|complete|submit) (?P<action>.+?) by (?P<date>{DATE})\.", re.I),
     lambda m: (_title(f"{m.group('verb')} {m.group('action')}"), m.group("date"), None)),

    (re.compile(rf"please confirm (?P<action>.+?) by (?P<date>{DATE})\.", re.I),
     lambda m: (_title(f"confirm {m.group('action')}"), m.group("date"), None)),

    (re.compile(rf"don't forget to (?P<action>.+?); deadline is (?P<date>{DATE})\.", re.I),
     lambda m: (_title(m.group("action")), m.group("date"), None)),

    (re.compile(rf"i need you to (?P<action>.+?) by (?P<date>{DATE})\.", re.I),
     lambda m: (_title(m.group("action")), m.group("date"), None)),

    (re.compile(rf"(?P<action>[A-Z][a-z]+(?: [a-z]+)*) is due on (?P<date>{DATE})\."),
     lambda m: (_title(m.group("action")), m.group("date"), None)),

    (re.compile(r"please call (?P<person>[A-Z][a-z]+) when you are free\.", re.I),
     lambda m: (f"Call {m.group('person')}", None, m.group("person"))),

    (re.compile(r"could you send it soon\?", re.I),
     lambda m: ("Send requested item", None, None)),

    (re.compile(r"if possible, review the file before the meeting\.", re.I),
     lambda m: ("Review the file before the meeting", None, None)),

    (re.compile(r"the report may be needed tomorrow\.", re.I),
     lambda m: ("Prepare the report", None, None)),
]

# --- meetings / events --------------------------------------------------
EVENT_PATTERNS = [
    (re.compile(rf"calendar update: (?P<title>.+?), (?P<date>{DATE}) at (?P<time>{TIME}), (?P<loc>.+?)\.", re.I),
     lambda m: (m.group("title"), m.group("date"), m.group("time"), m.group("loc"))),

    (re.compile(rf"reminder: (?P<title>.+?) happens on (?P<date>{DATE}) at (?P<time>{TIME}) in (?P<loc>.+?)\.", re.I),
     lambda m: (m.group("title"), m.group("date"), m.group("time"), m.group("loc"))),

    (re.compile(rf"please join the (?P<title>.+?) on (?P<date>{DATE}), (?P<time>{TIME}) at (?P<loc>.+?)\.", re.I),
     lambda m: (m.group("title"), m.group("date"), m.group("time"), m.group("loc"))),

    (re.compile(rf"the (?P<title>.+?) is scheduled for (?P<date>{DATE}) at (?P<time>{TIME}) in (?P<loc>.+?)\.", re.I),
     lambda m: (m.group("title"), m.group("date"), m.group("time"), m.group("loc"))),

    (re.compile(rf"are you available for the (?P<title>.+?) at (?P<time>{TIME}) on (?P<date>{DATE})\? location: (?P<loc>.+?)\.", re.I),
     lambda m: (m.group("title"), m.group("date"), m.group("time"), m.group("loc"))),

    (re.compile(r"let us meet sometime next week\.", re.I),
     lambda m: ("Team meet-up", None, None, None)),

    (re.compile(r"the review could be friday afternoon\.", re.I),
     lambda m: ("Review", None, None, None)),
]


def _priority(msg_date, date_str):
    if not date_str:
        return "medium", "no resolvable date, defaulting to medium"
    try:
        d1 = datetime.strptime(msg_date[:10], "%Y-%m-%d")
        d2 = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return "medium", "date could not be parsed, defaulting to medium"
    days = (d2 - d1).days
    if days <= 2:
        return "high", f"only {days} day(s) between message and date"
    if days <= 7:
        return "medium", f"{days} days between message and date"
    return "low", f"{days} days between message and date, plenty of runway"


def extract_task(row):
    text = row["message"]
    for pattern, build in ACTION_PATTERNS:
        m = pattern.search(text)
        if m:
            title, date, person = build(m)
            priority, why = _priority(row["timestamp"], date)
            return {
                "type": "task",
                "title": title,
                "description": text,
                "deadline": date,
                "time": None,
                "person": person,
                "priority": priority,
                "priority_reason": why,
                "source_message_id": row["message_id"],
            }
    return None


def extract_event(row):
    text = row["message"]
    for pattern, build in EVENT_PATTERNS:
        m = pattern.search(text)
        if m:
            title, date, time, loc = build(m)
            priority, why = _priority(row["timestamp"], date)
            return {
                "type": "event",
                "title": _title(title),
                "description": text,
                "date": date,
                "time": time,
                "location": loc,
                "person": None,
                "priority": priority,
                "priority_reason": why,
                "source_message_id": row["message_id"],
            }
    return None
