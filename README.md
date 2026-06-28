# Provenance Guard

Provenance Guard is a Flask backend that helps creative platforms label text
submissions with attribution context. It classifies writing with multiple
signals, returns a confidence score, stores structured audit evidence, rate
limits submissions, and lets creators appeal a decision.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `.env` in the project root:

```bash
GROQ_API_KEY=your_key_here
```

`.env` is ignored by git. If `GROQ_API_KEY` is missing, the app still runs with
a clearly flagged local development fallback for the LLM signal. Real demos and
grading should use Groq so the first signal is an actual model-based classifier.

Run the app:

```bash
flask --app app:create_app run
```

Run tests:

```bash
python -m unittest
```

The default SQLite database is stored under Flask's `instance/` directory.

## Architecture Narrative

A submitted piece of writing enters through `POST /submit` with `creator_id`,
optional `title`, and raw text `content`. Flask validates the JSON body, checks
required fields, and Flask-Limiter applies the per-IP submission limits. The
validated text then goes to the detection pipeline, which runs the Groq LLM
signal and the stylometric signal against the same content.

Each signal returns an AI probability, confidence value, and supporting details.
The scoring layer combines those outputs as `65% Groq + 35% stylometry`, applies
the classification thresholds, and builds the transparency label. SQLite stores
the submission, signal results, and audit event before the API returns the
structured response to the platform.

If a creator contests the result, `POST /appeals` verifies that the creator owns
the original submission, records the reason, updates the submission status to
`under_review`, and logs the appeal with the original decision.

## Component Organization

The code can be refactored into smaller components for readability. The intended
ownership is:

| File | Components |
| --- | --- |
| `app.py` | Minimal Flask entrypoint. |
| `provenance_guard/__init__.py` | App factory, route registration, database initialization, and limiter setup. |
| `provenance_guard/config.py` | Model names, rate limits, database path, thresholds, and signal weights. |
| `provenance_guard/db.py` | SQLite connection, schema, and database helpers. |
| `provenance_guard/labels.py` | Transparency label templates and label builder. |
| `provenance_guard/scoring.py` | Signal weighting, confidence calculation, and result thresholds. |
| `provenance_guard/audit.py` | Audit event creation and serialization. |
| `provenance_guard/validation.py` | Request validation, normalization, and JSON error helpers. |
| `provenance_guard/routes/submissions.py` | `POST /submit` and root service metadata endpoint. |
| `provenance_guard/routes/appeals.py` | `POST /appeals` and appeal status updates. |
| `provenance_guard/routes/logs.py` | `GET /log` audit-log endpoint. |
| `provenance_guard/routes/dashboard.py` | `GET /dashboard` HTML review page. |
| `provenance_guard/signals/groq_signal.py` | Groq LLM classifier. |
| `provenance_guard/signals/stylometry.py` | Stylometric heuristic scorer. |
| `provenance_guard/signals/fallback_signal.py` | Local development fallback signal. |
| `provenance_guard/templates/dashboard.html` | Dashboard template. |
| `tests/test_routes.py` | Endpoint, validation, appeal, audit, dashboard, and rate-limit tests. |
| `tests/test_scoring.py` | Threshold, confidence, and label tests. |
| `tests/test_signals.py` | Signal-specific tests. |

## API

| Endpoint | Accepts | Returns |
| --- | --- | --- |
| `POST /submit` | `creator_id`, `content`, optional `title` | `submission_id`, result, confidence, AI probability, label text, signals, status |
| `POST /appeals` | `submission_id`, `creator_id`, `reason` | Appeal record and original decision summary |
| `GET /log` | Optional `limit` query parameter | Structured decision and appeal audit events |
| `GET /dashboard` | No body | HTML review page for recent submissions and appeals |

### `POST /submit`

Accepts a creator ID, text content, and optional title. Returns the attribution
result, confidence score, AI probability, transparency label, individual signal
outputs, and content status.

```bash
curl -X POST http://127.0.0.1:5000/submit \
  -H "Content-Type: application/json" \
  -d '{
    "creator_id": "creator-123",
    "title": "Kitchen Window Draft",
    "content": "I wrote the first draft beside the kitchen window while rain tapped the glass..."
  }'
```

Example response:

```json
{
  "submission_id": "7bbf4bb4-cb23-4492-81f7-753c17e7f718",
  "creator_id": "creator-123",
  "title": "Kitchen Window Draft",
  "result": "uncertain",
  "confidence_score": 0.61,
  "ai_probability": 0.61,
  "transparency_label": "Provenance Guard: Authorship is uncertain. The detection signals were mixed or not strong enough, with 61% confidence. This should not be treated as an AI-generated label.",
  "signals": {
    "groq_llm": {
      "ai_probability": 0.58,
      "confidence": 0.58,
      "details": {
        "source": "groq",
        "model": "llama-3.3-70b-versatile",
        "rationale": "Mixed evidence."
      }
    },
    "stylometry": {
      "ai_probability": 0.66,
      "confidence": 0.72,
      "details": {
        "source": "stylometric_heuristics"
      }
    }
  },
  "status": "classified"
}
```

### `POST /appeals`

Captures the creator's reasoning, logs it alongside the original decision, and
updates the submission status to `under_review`.

```bash
curl -X POST http://127.0.0.1:5000/appeals \
  -H "Content-Type: application/json" \
  -d '{
    "submission_id": "7bbf4bb4-cb23-4492-81f7-753c17e7f718",
    "creator_id": "creator-123",
    "reason": "This is my original draft with edits from my notebook."
  }'
```

### `GET /log`

Returns structured audit events.

```bash
curl http://127.0.0.1:5000/log
```

### `GET /dashboard`

Shows a simple HTML review page with recent submissions, results, confidence,
status, and appeal counts. This is a log viewer, not the stretch analytics
dashboard.

## Detection Signals

Provenance Guard uses two distinct signals:

1. Groq LLM classifier: `llama-3.3-70b-versatile` reads the submitted text and
   returns an AI probability, confidence, rationale, and evidence. This captures
   holistic semantic and stylistic cues that are hard to express as hand-written
   rules.
2. Stylometric heuristics: pure Python statistics measure sentence length
   uniformity, type-token ratio, repetition, and punctuation variety. This
   captures structural properties of the text without relying on the LLM.

The final AI probability is weighted as `65% Groq + 35% stylometry`. The LLM gets
the larger weight because it can assess context and tone, while stylometry keeps
the pipeline from depending on one signal.

Signal blind spots:

| Signal | What it misses |
| --- | --- |
| Groq LLM classifier | It can be overconfident, influenced by prompt wording, unavailable if Groq is down or unconfigured, and wrong about unusual human styles. It cannot prove authorship. |
| Stylometric heuristics | It cannot understand meaning, intent, or revision history. Short text produces weak statistics, polished humans can look uniform, and AI can imitate messy human rhythm. |

## Confidence and Uncertainty

The system stores `ai_probability` as the combined probability that the text is
AI-generated. The displayed `confidence_score` is:

```text
max(ai_probability, 1 - ai_probability)
```

Classification thresholds:

| AI probability | Result |
| --- | --- |
| `>= 0.85` | `likely_ai` |
| `<= 0.25` | `likely_human` |
| otherwise | `uncertain` |

The AI threshold is intentionally higher than the human threshold because a
false positive, labeling a creator's human work as AI-generated, is more harmful
than leaving a suspicious submission uncertain. A score near `0.51` produces an
uncertain label, while a score near `0.95` produces a high-confidence AI label.
Tests check those threshold differences directly.

False positive walkthrough: if a human writer submits a polished poem and the
signals mistakenly score it as AI-like, mixed evidence should fall into the
`uncertain` range instead of `likely_ai`. The uncertain label says the work
should not be treated as AI-generated. If the score still crosses the high AI
threshold, the label explicitly tells the creator they may appeal. The appeal
records the creator's reasoning, changes the submission status to
`under_review`, and keeps the original decision and appeal together in the audit
log for human review.

## Transparency Labels

The exact label text is:

| Variant | Result | Exact text |
| --- | --- | --- |
| High-confidence AI | `likely_ai` | `"Provenance Guard: This work is likely AI-generated. The detection score is {confidence_percent}% confidence. The creator may appeal this label."` |
| High-confidence human | `likely_human` | `"Provenance Guard: This work is likely human-created. The detection score is {confidence_percent}% confidence."` |
| Uncertain | `uncertain` | `"Provenance Guard: Authorship is uncertain. The detection signals were mixed or not strong enough, with {confidence_percent}% confidence. This should not be treated as an AI-generated label."` |

## Appeals Workflow

Creators can contest a decision with `POST /appeals`. An appeal requires:

- `submission_id`
- `creator_id`
- `reason`

The API verifies that the creator matches the original submission, inserts an
appeal record, updates the submission status to `under_review`, and writes an
`appeal_submitted` audit event that includes both the appeal reason and the
original classification decision. The system does not automatically reclassify
appealed work.

## Rate Limiting

`POST /submit` is limited per IP address:

| Limit | Reason |
| --- | --- |
| `10 per minute` | Allows normal creative workflows while blocking rapid spam or scripted probing. |
| `100 per day` | Gives active creators room to submit drafts, but caps abuse from one IP. |

Appeals and log reads are not rate limited in this version because the project
requirement specifically targets the submission endpoint.

## Audit Log

Every decision and appeal is stored in SQLite as a structured audit event. Each
decision event includes confidence score, AI probability, signals used, content
hash, and label text. Each appeal event includes the creator's reason and the
original decision.

Sample `GET /log` output with at least three entries:

```json
{
  "events": [
    {
      "id": 3,
      "event_type": "appeal_submitted",
      "submission_id": "sub-002",
      "appeal_id": "appeal-001",
      "created_at": "2026-06-28T16:24:30+00:00",
      "payload": {
        "appeal": {
          "id": "appeal-001",
          "submission_id": "sub-002",
          "creator_id": "creator-77",
          "reason": "This poem was drafted by hand and revised from my journal.",
          "status": "under_review"
        },
        "original_decision": {
          "result": "likely_ai",
          "confidence_score": 0.91,
          "ai_probability": 0.91,
          "transparency_label": "Provenance Guard: This work is likely AI-generated. The detection score is 91% confidence. The creator may appeal this label."
        }
      }
    },
    {
      "id": 2,
      "event_type": "decision_recorded",
      "submission_id": "sub-002",
      "appeal_id": null,
      "created_at": "2026-06-28T16:22:10+00:00",
      "payload": {
        "submission": {
          "id": "sub-002",
          "creator_id": "creator-77",
          "title": "Ever-Changing World",
          "content_hash": "fd389a...",
          "content_excerpt": "Creativity is an essential expression of human potential..."
        },
        "decision": {
          "result": "likely_ai",
          "confidence_score": 0.91,
          "ai_probability": 0.91,
          "transparency_label": "Provenance Guard: This work is likely AI-generated. The detection score is 91% confidence. The creator may appeal this label.",
          "signals": {
            "groq_llm": {
              "ai_probability": 0.93,
              "confidence": 0.90,
              "details": {
                "source": "groq",
                "model": "llama-3.3-70b-versatile"
              }
            },
            "stylometry": {
              "ai_probability": 0.86,
              "confidence": 0.82,
              "details": {
                "source": "stylometric_heuristics"
              }
            }
          },
          "status": "classified"
        }
      }
    },
    {
      "id": 1,
      "event_type": "decision_recorded",
      "submission_id": "sub-001",
      "appeal_id": null,
      "created_at": "2026-06-28T16:19:05+00:00",
      "payload": {
        "submission": {
          "id": "sub-001",
          "creator_id": "creator-14",
          "title": "Kitchen Window Draft",
          "content_hash": "a934e1...",
          "content_excerpt": "I wrote the first draft beside the kitchen window..."
        },
        "decision": {
          "result": "likely_human",
          "confidence_score": 0.82,
          "ai_probability": 0.18,
          "transparency_label": "Provenance Guard: This work is likely human-created. The detection score is 82% confidence.",
          "signals": {
            "groq_llm": {
              "ai_probability": 0.16,
              "confidence": 0.84,
              "details": {
                "source": "groq",
                "model": "llama-3.3-70b-versatile"
              }
            },
            "stylometry": {
              "ai_probability": 0.22,
              "confidence": 0.76,
              "details": {
                "source": "stylometric_heuristics"
              }
            }
          },
          "status": "classified"
        }
      }
    }
  ]
}
```
