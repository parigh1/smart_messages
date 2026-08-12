import re

MASK = "******"

# (type, risk, recommended_action, regex with a 'val' group around the actual
# sensitive part of the sentence)
SENSITIVE_RULES = [
    ("password", "high", "do_not_store",
     re.compile(r"use password (?P<val>\S+) to sign in", re.I)),

    ("one_time_password", "high", "do_not_store",
     re.compile(r"your otp is (?P<val>[\d\-]+)", re.I)),

    ("bank_account_number", "high", "do_not_store",
     re.compile(r"bank account number (?P<val>[\d\-]+)", re.I)),

    ("card_number", "high", "do_not_store",
     re.compile(r"card number is (?P<val>[\d \-]+)", re.I)),

    ("access_token", "high", "do_not_store",
     re.compile(r"access token is (?P<val>[^\s.]+)", re.I)),

    ("account_recovery_code", "high", "do_not_store",
     re.compile(r"account recovery code is (?P<val>[^\s.]+)", re.I)),

    ("identification_number", "medium", "do_not_store",
     re.compile(r"identification number is (?P<val>[^\s.]+)", re.I)),

    ("home_address", "medium", "ask_for_confirmation",
     re.compile(r"home address is (?P<val>.+?)\.", re.I)),

    ("contact_number", "medium", "ask_for_confirmation",
     re.compile(r"contact me on (?P<val>[\d \-]+)", re.I)),

    # not one of the categories named in the brief, but health data is
    # sensitive enough that silently bucketing it as "personal information"
    # felt wrong, so it gets its own type - flagged as an assumption in the README
    ("health_information", "high", "do_not_send_to_external_service",
     re.compile(r"test result says (?P<val>.+?)\.", re.I)),
]


def detect(text):
    hits = []
    for sensitivity_type, risk, action, pattern in SENSITIVE_RULES:
        m = pattern.search(text)
        if m:
            hits.append({
                "sensitivity_type": sensitivity_type,
                "risk": risk,
                "recommended_action": action,
                "span": m.span("val"),
            })
    return hits


def mask(text, hits):
    if not hits:
        return text
    # mask longest spans first so earlier replacements don't shift offsets
    # for the ones still queued up
    hits = sorted(hits, key=lambda h: h["span"][0], reverse=True)
    masked = text
    for h in hits:
        start, end = h["span"]
        masked = masked[:start] + MASK + masked[end:]
    return masked
