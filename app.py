import json
import os

from flask import Flask, render_template, request

app = Flask(__name__)
OUT_DIR = "outputs"


def load(name):
    path = os.path.join(OUT_DIR, name)
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return json.load(f)


CLASSIFICATIONS = load("classifications.json")
TASKS_EVENTS = load("tasks_and_events.json")
SENSITIVE = load("sensitive_report.json")
MANDATORY = load("mandatory_ids_summary.json")

CATEGORIES = ["action_required", "meeting_or_event", "personal_information",
              "general_information", "promotional", "sensitive_information"]


@app.route("/")
def home():
    counts = {c: 0 for c in CATEGORIES}
    for row in CLASSIFICATIONS:
        counts[row["category"]] = counts.get(row["category"], 0) + 1
    return render_template(
        "index.html",
        counts=counts,
        total=len(CLASSIFICATIONS),
        task_count=len([t for t in TASKS_EVENTS if t["type"] == "task"]),
        event_count=len([t for t in TASKS_EVENTS if t["type"] == "event"]),
        sensitive_count=len(SENSITIVE),
    )


@app.route("/messages")
def messages():
    category = request.args.get("category", CATEGORIES[0])
    rows = [r for r in CLASSIFICATIONS if r["category"] == category]
    return render_template("messages.html", rows=rows, category=category, categories=CATEGORIES)


@app.route("/tasks-events")
def tasks_events():
    item_type = request.args.get("type", "task")
    rows = [r for r in TASKS_EVENTS if r["type"] == item_type]
    return render_template("tasks_events.html", rows=rows, item_type=item_type)


@app.route("/sensitive")
def sensitive():
    return render_template("sensitive.html", rows=SENSITIVE)


@app.route("/mandatory")
def mandatory():
    return render_template("mandatory.html", rows=MANDATORY)


@app.route("/lookup")
def lookup():
    mid = request.args.get("id", "").strip().upper()
    result = next((r for r in CLASSIFICATIONS if r["message_id"] == mid), None)
    items = [t for t in TASKS_EVENTS if t["source_message_id"] == mid]
    sens = [s for s in SENSITIVE if s["message_id"] == mid]
    return render_template("lookup.html", mid=mid, result=result, items=items, sens=sens)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
