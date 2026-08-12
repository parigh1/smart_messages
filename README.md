# Message Pipeline (L1 Assignment)

Classifies 900 messages into 6 categories, pulls out tasks/events with
dates, and flags + masks anything sensitive. No labelled data was given, so
everything here is rule-based (regex + keyword matching) rather than a
trained classifier - see "Why rules instead of ML" below for why that's a
reasonable choice for this dataset.

## Project layout

```
data/                 messages.csv + mandatory_demo_ids.csv go here (gitignored)
pipeline/
  text_utils.py        csv loading, stripping the random filler prefixes
  classifier.py         Part 1 - category classification
  extractor.py           Part 2 - task/event extraction
  sensitive.py            Part 3 - sensitive data detection + masking
run_pipeline.py       runs everything, writes outputs/*.json
outputs/               generated json (already masked, safe to commit/publish)
app.py                  Flask dashboard for the cloud demo, reads only from outputs/
templates/              html for the dashboard
```

## Running it

```
pip install -r requirements.txt
# drop messages.csv and mandatory_demo_ids.csv into data/
python run_pipeline.py        # writes outputs/*.json
python app.py                  # dashboard on http://localhost:5000
```

## Part 1 - Classification

I looked through the messages before writing any rules and it turns out the
whole dataset is generated from about 120 sentence templates (same
sentence, different date/number each time), each one randomly wrapped in a
filler opener like "For today:", "Quick update:", "Just checking-", etc.
Once you strip that out, the six categories are pretty distinguishable by
sentence structure alone:

- **sensitive_information** - checked first, before anything else. If the
  message matches one of the sensitive-data patterns (password, OTP, bank
  account, etc. - see Part 3), it's classified as sensitive regardless of
  what else is in the sentence. Safety over neatness here.
- **action_required** - matched using the same regex patterns that Part 2
  uses to pull out tasks ("can you... before DATE", "please submit... by
  DATE", "I need you to...", "don't forget to... deadline is...", etc). If
  a task pattern matches, it's action_required.
- **meeting_or_event** - same idea, reuses the event-extraction patterns
  ("calendar update:", "reminder: ... happens on", "is scheduled for",
  "are you available for...").
- **promotional** - keyword/phrase check: "use code SAVE", "% off",
  "discount", "flash sale", "cashback", "reward points", "subscription",
  "premium plan", "you may like our...".
- **personal_information** - phrases like "for my profile", "personal
  note", "emergency contact", or "I prefer / I am vegetarian / I live
  near / I use dark mode" style first-person statements.
- **general_information** - everything left over: plain status updates
  ("the WiFi will be under maintenance", "the report template was
  updated"), plus a genuine fallback for anything that matches nothing
  else (didn't end up needing the fallback for this dataset, but it's
  there so nothing silently gets dropped).

Every classification comes with a confidence score and a one-line reason.
Confidence is just a fixed number per rule type (0.97 for sensitive,
0.93 for task/event pattern matches, 0.9 for promo, 0.85 for personal,
0.8 for the general-info keyword list, 0.5 for the no-match fallback) -
it's not a calibrated probability, just a rough "how sure is this rule"
signal, and it's documented as one.

## Part 2 - Task/event extraction

Each task or event regex captures the action/title, date, time, location
straight out of the sentence with named groups - nothing is inferred or
guessed. If a date isn't a real absolute date (things like "next week",
"Friday afternoon", "soon", "tomorrow"), it's stored as `null` rather than
converted to a guessed calendar date, per the "don't invent missing info"
rule. A few examples that come out this way:

- `"Let us meet sometime next week."` -> event, date: null
- `"The review could be Friday afternoon."` -> event, date: null
- `"Could you send it soon?"` -> task, deadline: null
- `"The report may be needed tomorrow."` -> task, deadline: null (this one
  is also a good "uncertain" example for the video - "tomorrow" is
  relative to the message timestamp and could technically be resolved,
  but I decided not to guess it to stay consistent with the other
  relative-date cases)

Priority is a simple day-count: <=2 days from the message timestamp to
the deadline/event date = high, 3-7 days = medium, more than that = low.
If the date is unresolved, priority defaults to medium and the
`priority_reason` field says why.

`item_id`s are sequential (`TASK_001`, `EVENT_001`, ...) in the order
they were found, walking the csv chronologically.

## Part 3 - Sensitive information

10 patterns, one per sensitive type found in the data: password, OTP,
bank account number, card number, access token, account recovery code,
identification number, home address, phone/contact number, and health
information (test results). Health info isn't one of the types listed in
the brief, but "vitamin D deficiency" felt wrong to leave unmasked, so I
added it as its own type - flagging that as an assumption rather than
hiding it.

Masking replaces the sensitive value with `******` (matches the OTP
example in the brief) and leaves the rest of the sentence untouched, so
you can still tell what kind of message it was without seeing the actual
value. Risk level and recommended action are set per type:

| type | risk | action |
|---|---|---|
| password, OTP, bank account, card, token, recovery code | high | do_not_store |
| identification number | medium | do_not_store |
| home address, contact number | medium | ask_for_confirmation |
| health information | high | do_not_send_to_external_service |

The `outputs/` json files only ever contain masked text - the raw csv
never gets written into any output file, and the dashboard (`app.py`)
reads exclusively from `outputs/`, so the cloud-hosted demo never has the
original dataset anywhere near it.

## Why rules instead of ML

The brief allows traditional ML, embeddings, or custom logic. I went with
regex/keyword rules because the dataset is fully templated - there's no
labelled data to train or validate a model against, so a trained
classifier would just be learning the same ~120 templates through a much
less transparent path. Rules also mean every decision has an exact,
checkable reason, which matches the "important decisions must contain a
reason" requirement directly. The honest limitation: this approach is
tuned to this dataset's phrasing. It won't generalize to messages that
say the same thing in a different way (e.g. "remind me to submit the
report on Friday" instead of "please submit the weekly report by
2026-09-09"). A production version of this would need a semantic layer
(local sentence embeddings compared against a handful of example
sentences per category, or a small fine-tuned classifier) sitting behind
these rules for anything that doesn't match a pattern.

## Assumptions and limitations

- Dates are only recognised in `YYYY-MM-DD` format and times in `HH:MM`,
  matching what's actually in the data. Other formats would need more
  patterns.
- Relative dates ("tomorrow", "next week", "Friday afternoon", "soon")
  are treated as unresolved rather than computed off the message
  timestamp, even though the timestamp is technically available. This
  felt like the safer reading of "don't guess missing information."
  Worth debating either way.
- `person` is only extracted when a name is explicitly named in an
  actionable phrase (e.g. "call Maya") - not inferred from the sender
  field, since the sender is who *sent* the message, not necessarily who
  the task/event is about.
- Priority is a fixed day-count heuristic, not a learned or
  context-aware estimate.
- Sensitive-type list covers what's in this dataset; a real system would
  need more patterns (SSNs, IFSC codes, API keys in different formats,
  etc.) and probably a proper PII-detection library as a second layer,
  not just regex.

## AI-tool usage

Built with help from Claude (Anthropic) for structuring the pipeline,
writing/debugging the regex patterns, and drafting this README. I went
through the actual dataset by hand first to figure out the template
structure and category boundaries before any code was written, and I can
walk through and explain every rule in here.

## Deploying the demo

`app.py` only depends on the json files already in `outputs/`, so it
doesn't need the dataset present in the deployed environment at all.
Easiest options:
- **Render**: connect the repo, build command `pip install -r
  requirements.txt`, start command `python app.py`.
- **Hugging Face Spaces (Docker)**: add a minimal Dockerfile that installs
  requirements.txt and runs `python app.py`, push `outputs/` along with
  it.

Either way, run `python run_pipeline.py` locally first and commit the
resulting `outputs/*.json` (they're masked, so that's safe) - the deploy
step itself never touches `data/`.
