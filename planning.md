# Provenance Guard Planning

## Architecture

```text
SUBMISSION FLOW

Creative platform
      |
      | POST /submit: creator_id, title, raw text content
      v
Flask API validation + Flask-Limiter
      |
      | validated metadata + raw text
      v
Detection pipeline
      |
      | raw text
      +------------------------------+
      |                              |
      v                              v
Groq LLM signal                 Stylometric signal
semantic/style judgment         sentence/vocabulary/punctuation stats
      |                              |
      | groq ai_probability,         | stylometry ai_probability,
      | confidence, rationale        | confidence, metrics
      +--------------+---------------+
                     |
                     v
Weighted confidence scoring
65% Groq + 35% stylometry
                     |
                     | combined ai_probability, result, confidence_score
                     v
Transparency label builder
                     |
                     | reader-facing label text
                     v
SQLite persistence
submissions, signal_results, audit_events
                     |
                     | stored decision + structured audit event
                     v
Structured JSON response to platform
submission_id, result, confidence_score, ai_probability, label, signals, status


APPEAL FLOW

Creator
      |
      | POST /appeals: submission_id, creator_id, reason
      v
Appeal API validation
      |
      | appeal request + original submission lookup
      v
Creator/submission ownership check
      |
      | verified appeal reason
      v
SQLite status update
appeals row inserted, submission status set to under_review
      |
      | appeal record + original decision
      v
Audit log
appeal_submitted event
      |
      | appeal JSON with original result/confidence/label
      v
Structured JSON response to creator
```

## Architecture Narrative

A single piece of text starts at the creative platform, which calls
`POST /submit` with the creator ID, optional title, and raw text content. The
Flask API is the entrypoint. It checks that the request is valid JSON, confirms
the required fields are present, and applies the Flask-Limiter rules so one IP
cannot flood the classifier.

After validation, the API passes the raw text into the detection pipeline. The
pipeline runs two components against the same content. The Groq LLM signal asks
`llama-3.3-70b-versatile` for an AI probability, confidence, rationale, and
evidence. The stylometric signal computes structural metrics such as sentence
length uniformity, vocabulary diversity, repetition, and punctuation variety.

The combined AI probability is converted into a result and confidence score.
High AI labels require `ai_probability >= 0.85`, human labels require
`ai_probability <= 0.25`, and everything else remains uncertain. The label
builder turns that decision into reader-facing plain language. The API stores the
submission, individual signal results, and structured audit event in SQLite
before returning the classification response.

If a creator appeals, `POST /appeals` verifies the creator owns the original
submission, records the creator's reason, updates the submission status to
`under_review`, and writes an audit event that includes the appeal and the
original decision. Automated reclassification is intentionally out of scope for
the required version.

## Detection Signal Decisions

| Signal | What it measures | Why this can differ between human and AI writing | Blind spots |
| --- | --- | --- | --- |
| Groq LLM classifier | Holistic semantic and stylistic cues: coherence, tone, phrasing, genericness, and whether the piece reads like generated text. | LLMs can compare the whole passage against broad patterns from human and AI writing, including clues that are difficult to hand-code. | It can be overconfident, influenced by prompt wording, wrong about unusual human styles, and dependent on Groq availability. It cannot prove authorship. |
| Stylometric heuristics | Sentence length uniformity, type-token ratio, repetition, punctuation density, and punctuation variety. | AI writing often has smoother structure, more uniform sentence patterns, and repeated generic phrasing; human drafts often have more uneven rhythm and idiosyncratic word choice. | It misses meaning, intent, and revision history. Short text is especially weak. A careful human can write uniformly, and an AI system can imitate messy human style. |

The two signals are distinct because one is model-based semantic judgment and
the other is measurable text structure. They can disagree; disagreement is a
reason to return an uncertain label rather than force a binary verdict.

## False Positive Walkthrough

False positive scenario: a human writer submits a polished poem that is wrongly
scored as AI-like because the language is smooth and the sentence structure is
regular.

The system reduces harm in three places. First, the scoring threshold requires
`ai_probability >= 0.85` before showing the high-confidence AI label. Mixed
scores, such as `0.51` or `0.70`, produce `uncertain`, not `likely_ai`. Second,
the uncertain label explicitly says the work should not be treated as
AI-generated. Third, if the work is still labeled `likely_ai`, the label tells
the creator they may appeal.

The creator appeals through `POST /appeals` with the submission ID, creator ID,
and their reasoning. The appeal API verifies ownership, records the reason,
updates the submission status to `under_review`, and writes an audit event that
keeps the appeal attached to the original decision. A human reviewer can then see
the original score, signal details, label, and appeal reason in the log or
dashboard.

## API Surface Sketch

| Endpoint | Accepts | Returns | Purpose |
| --- | --- | --- | --- |
| `POST /submit` | JSON object with `creator_id`, `content`, optional `title` | `submission_id`, `result`, `confidence_score`, `ai_probability`, `transparency_label`, `signals`, `status` | Classify text and return the label a reader would see. |
| `POST /appeals` | JSON object with `submission_id`, `creator_id`, `reason` | Appeal record plus original decision summary | Let creators contest a classification and move the submission to `under_review`. |
| `GET /log` | Optional `limit` query parameter | Structured audit events | Show stored decision and appeal evidence. |
| `GET /dashboard` | No body | HTML page | Review recent submissions, results, statuses, and appeal counts. |
| `GET /` | No body | Service metadata and endpoint list | Small health/discovery endpoint. |

## Components

| Component | Responsibility |
| --- | --- |
| Flask API | JSON endpoints for submissions, appeals, audit log access, and dashboard review. |
| Flask-Limiter | Per-IP rate limits on `POST /submit`: `10 per minute` and `100 per day`. |
| Groq signal | Uses `llama-3.3-70b-versatile` to estimate AI probability from semantic and stylistic context. |
| Stylometric signal | Computes sentence uniformity, type-token ratio, repetition, and punctuation variety in pure Python. |
| Scoring layer | Combines signal scores, applies thresholds, and generates confidence-aware labels. |
| SQLite store | Persists submissions, signal details, appeals, and audit events. |
| Dashboard | Simple HTML view for recent decisions and appeal status. |

## Proposed File Organization

The current implementation can be refactored into smaller files for readability.
This is the intended component ownership if the code is split:

| File | Components that belong there |
| --- | --- |
| `app.py` | Minimal entrypoint that imports `create_app()` and runs the Flask app. |
| `provenance_guard/__init__.py` | Flask app factory, config loading, route registration, database initialization, and Flask-Limiter setup. |
| `provenance_guard/config.py` | Shared constants such as Groq model name, rate limits, database path, thresholds, and signal weights. |
| `provenance_guard/db.py` | SQLite connection handling, schema creation, and low-level database helpers. |
| `provenance_guard/labels.py` | Transparency label templates and label-building logic. |
| `provenance_guard/scoring.py` | Signal weighting, AI probability combination, confidence calculation, and final result thresholds. |
| `provenance_guard/audit.py` | Audit event creation and audit event serialization. |
| `provenance_guard/validation.py` | JSON body validation, required string normalization, optional string normalization, and error helpers. |
| `provenance_guard/routes/submissions.py` | `POST /submit` and the root service metadata endpoint. |
| `provenance_guard/routes/appeals.py` | `POST /appeals`, appeal ownership checks, status update coordination, and appeal responses. |
| `provenance_guard/routes/logs.py` | `GET /log` audit-log response logic. |
| `provenance_guard/routes/dashboard.py` | `GET /dashboard` query and HTML rendering logic. |
| `provenance_guard/signals/groq_signal.py` | Groq LLM classification request, response parsing, and Groq-specific error handling. |
| `provenance_guard/signals/stylometry.py` | Sentence, vocabulary, repetition, and punctuation heuristic scoring. |
| `provenance_guard/signals/fallback_signal.py` | Local development fallback used when Groq is missing or unavailable. |
| `provenance_guard/templates/dashboard.html` | Dashboard HTML currently embedded in Python. |
| `tests/test_routes.py` | Endpoint behavior tests for submit, appeals, log, dashboard, validation, and rate limits. |
| `tests/test_scoring.py` | Threshold, confidence, and label behavior tests. |
| `tests/test_signals.py` | Stylometric signal and Groq fallback tests. |

## Data Model

```text
submissions
- id
- creator_id
- title
- content_hash
- content_excerpt
- result
- confidence_score
- ai_probability
- transparency_label
- status
- created_at
- updated_at

signal_results
- id
- submission_id
- signal_name
- ai_probability
- confidence
- details
- created_at

appeals
- id
- submission_id
- creator_id
- reason
- status
- created_at

audit_events
- id
- event_type
- submission_id
- appeal_id
- payload
- created_at
```

## Success Criteria

- `POST /submit` returns a structured classification response with result,
  confidence, label text, and both signal outputs.
- The pipeline uses at least two distinct signals and documents what each signal
  captures.
- Confidence and label behavior make uncertainty visible instead of forcing every
  case into AI or human.
- All three label variants are implemented in code and written exactly in the
  README.
- Creators can appeal; appeals are logged and set content status to
  `under_review`.
- Submission rate limits are enforced and documented.
- The audit log stores decisions, signal details, confidence scores, labels, and
  appeals in structured form.
