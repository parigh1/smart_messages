import json
import os

from pipeline.text_utils import load_messages, load_mandatory_ids
from pipeline import classifier, extractor, sensitive

DATA_DIR = "data"
OUT_DIR = "outputs"


def main():
    rows = load_messages(os.path.join(DATA_DIR, "messages.csv"))
    mandatory_ids = load_mandatory_ids(os.path.join(DATA_DIR, "mandatory_demo_ids.csv"))

    classifications = []
    tasks_and_events = []
    sensitive_report = []

    task_n = 0
    event_n = 0

    for row in rows:
        result = classifier.classify(row)
        hits = sensitive.detect(row["message"])
        # keep a preview of the message next to each classification so the
        # dashboard has something to show, but never the raw text if it's
        # flagged sensitive
        result["message_preview"] = sensitive.mask(row["message"], hits) if hits else row["message"]
        classifications.append(result)

        task = extractor.extract_task(row)
        if task:
            task_n += 1
            task["item_id"] = f"TASK_{task_n:03d}"
            tasks_and_events.append(task)

        event = extractor.extract_event(row)
        if event:
            event_n += 1
            event["item_id"] = f"EVENT_{event_n:03d}"
            tasks_and_events.append(event)

        if hits:
            masked = result["message_preview"]
            for h in hits:
                sensitive_report.append({
                    "message_id": row["message_id"],
                    "sensitivity_type": h["sensitivity_type"],
                    "risk": h["risk"],
                    "masked_text": masked,
                    "recommended_action": h["recommended_action"],
                })

    os.makedirs(OUT_DIR, exist_ok=True)

    with open(os.path.join(OUT_DIR, "classifications.json"), "w") as f:
        json.dump(classifications, f, indent=2)

    with open(os.path.join(OUT_DIR, "tasks_and_events.json"), "w") as f:
        json.dump(tasks_and_events, f, indent=2)

    with open(os.path.join(OUT_DIR, "sensitive_report.json"), "w") as f:
        json.dump(sensitive_report, f, indent=2)

    by_id = {c["message_id"]: c for c in classifications}
    mandatory_summary = [by_id[mid] for mid in mandatory_ids if mid in by_id]
    with open(os.path.join(OUT_DIR, "mandatory_ids_summary.json"), "w") as f:
        json.dump(mandatory_summary, f, indent=2)

    counts = {}
    for c in classifications:
        counts[c["category"]] = counts.get(c["category"], 0) + 1

    print(f"processed {len(rows)} messages")
    print("category counts:", counts)
    print(f"tasks extracted: {task_n}, events extracted: {event_n}")
    print(f"sensitive messages flagged: {len(sensitive_report)}")


if __name__ == "__main__":
    main()
