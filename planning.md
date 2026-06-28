# Provenance Guard Planning

## Architecture

```text
SUBMISSION FLOW

Creative platform
      |
      | POST /submit: creator_id, title, content, content_type, metadata
      v
Flask API validation + Flask-Limiter
      |
      | validated metadata + raw content
      v
Content modality normalizer
text or image_metadata -> normalized detection text + metadata_json
      |
      | normalized text + content_type + metadata_json
      v
Detection pipeline
      |
      | normalized text
      +------------------------------+------------------------------+
      |                              |                              |
      v                              v                              v
Groq LLM signal                 Stylometric signal             Lexical pattern signal
semantic/style judgment         sentence/vocabulary stats      generic/template wording
      |                              |                              |
      | groq ai_probability,         | stylometry ai_probability,   | lexical ai_probability,
      | confidence, rationale        | confidence, metrics          | confidence, matched patterns
      +--------------+---------------+---------------+--------------+
                     |                               
                     V                               
Ensemble confidence scoring
50% Groq + 30% stylometry + 20% lexical patterns
                     |
                     | combined ai_probability, result, confidence_score
                     v
Creator certificate lookup
optional active verified-human certificate
                     |
                     | result + confidence_score + certificate status
                     v
Transparency label builder
                     |
                     | reader-facing label text + optional verified-human badge
                     v
SQLite persistence
submissions, signal_results, certificates, audit_events
                     |
                     | stored decision + structured audit event
                     v
Structured JSON response to platform
submission_id, content_type, result, confidence_score, ai_probability,
label, signals, ensemble, optional creator_certificate, status


APPEAL FLOW

Creator
      |
      | POST /appeal or /appeals: content_id/submission_id, creator_reasoning/reason
      v
Appeal API validation
      |
      | appeal request + original submission lookup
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


ANALYTICS FLOW

Reviewer/admin
      |
      | GET /dashboard
      v
Analytics dashboard route
      |
      | aggregate query
      v
SQLite
submissions, appeals, signal_results, certificates
      |
      | result counts, appeal rate, average confidence
      v
Dashboard HTML response
```

## Architecture Narrative

A single submission starts at the creative platform, which calls `POST /submit`
with the creator ID, optional title, content, optional `content_type`, and
optional metadata. The default `content_type` is `text`. For the multi-modal
stretch feature, `image_metadata` submissions treat `content` as the image
description or caption and store optional structured metadata with the decision.
The Flask API checks that the request is valid JSON, confirms the required
fields are present, and applies the Flask-Limiter rules so one IP cannot flood
the classifier.

After validation, a modality normalizer turns the submission into the text that
the detection signals can inspect. The stretch ensemble runs three components
against the same normalized content. The Groq LLM signal asks
`llama-3.3-70b-versatile` for an AI probability, confidence, rationale, and
evidence. The stylometric signal computes structural metrics such as sentence
length uniformity, vocabulary diversity, repetition, and punctuation variety. The
lexical pattern signal checks for generic AI-like wording, stock transitions,
and repeated template language.

The combined AI probability is converted into a result and confidence score.
High AI labels require `ai_probability >= 0.85`, human labels require
`ai_probability <= 0.25`, and everything else remains uncertain. The label
builder turns that decision into reader-facing plain language. If the creator has
an active provenance certificate, the response also includes the separate
verified-human badge text. The API stores the submission, individual signal
results, certificate context, and structured audit event in SQLite before
returning the classification response.

If a creator appeals, `POST /appeal` or the `POST /appeals` alias looks up the
original submission, records the creator's reason, updates the submission status
to `under_review`, and writes an audit event that includes the appeal and the
original decision. Automated reclassification is intentionally out of scope for
the required version. The stretch analytics dashboard reads the same SQLite data
to show detection counts, appeal rate, and average confidence.

## Detection Signal Decisions

| Signal | What it measures | Why this can differ between human and AI writing | Blind spots |
| --- | --- | --- | --- |
| Groq LLM classifier | Holistic semantic and stylistic cues: coherence, tone, phrasing, genericness, and whether the piece reads like generated text. | LLMs can compare the whole passage against broad patterns from human and AI writing, including clues that are difficult to hand-code. | It can be overconfident, influenced by prompt wording, wrong about unusual human styles, and dependent on Groq availability. It cannot prove authorship. |
| Stylometric heuristics | Sentence length uniformity, type-token ratio, repetition, punctuation density, and punctuation variety. | AI writing often has smoother structure, more uniform sentence patterns, and repeated generic phrasing; human drafts often have more uneven rhythm and idiosyncratic word choice. | It misses meaning, intent, and revision history. Short text is especially weak. A careful human can write uniformly, and an AI system can imitate messy human style. |
| Lexical pattern detector | Generic AI-like phrases, stock transitions, repeated framing language, and template-like wording. | Generated text often leans on reusable connective phrases and polished generic language, especially in explanations, captions, and summaries. | It can penalize legitimate formal writing, miss newer model phrasing, and cannot detect AI text that has been heavily edited or intentionally varied. |

The required baseline uses the Groq and stylometric signals. The ensemble
stretch feature adds lexical pattern detection and uses documented weights:

| Signal | Ensemble weight |
| --- | --- |
| Groq LLM classifier | `0.50` |
| Stylometric heuristics | `0.30` |
| Lexical pattern detector | `0.20` |

The weights sum to `1.0`. The signals remain distinct because one is model-based
semantic judgment, one is measurable text structure, and one is phrase-level
pattern matching. They can disagree; disagreement is a reason to return an
uncertain label rather than force a binary verdict.

Milestone 5 required production work does not depend on the third lexical
signal; the required baseline remains Groq/local fallback plus stylometry. This
repo also implements lexical pattern detection as the stretch ensemble signal,
so production logging and responses include all three signals when the stretch
path is enabled in source.

### Signal Output Shapes

Each signal returns a normalized object so the scoring layer can combine them
without knowing signal-specific internals:

```json
{
  "ai_probability": 0.0,
  "confidence": 0.0,
  "details": {}
}
```

Signal-specific details:

| Signal | Output fields |
| --- | --- |
| Groq LLM classifier | `ai_probability` from `0.0` to `1.0`, `confidence` from `0.0` to `1.0`, and `details` with model name, rationale, and evidence strings. |
| Stylometric heuristics | `ai_probability` from `0.0` to `1.0`, `confidence` from `0.5` to `0.9`, and `details.metrics` for word count, sentence count, sentence uniformity, type-token ratio, repetition ratio, punctuation density, and punctuation variety. |
| Lexical pattern detector | `ai_probability` from `0.0` to `1.0`, `confidence` from `0.5` to `0.85`, and `details.matched_patterns` listing generic phrases or template markers found in the content. |

Required baseline combination:

```text
baseline_ai_probability = (0.65 * groq_llm.ai_probability) + (0.35 * stylometry.ai_probability)
```

Stretch ensemble combination:

```text
ensemble_ai_probability = (0.50 * groq_llm.ai_probability)
                        + (0.30 * stylometry.ai_probability)
                        + (0.20 * lexical_patterns.ai_probability)
```

The final `confidence_score` shown to the user is:

```text
confidence_score = max(ai_probability, 1 - ai_probability)
```

That means confidence is the system's confidence in the selected direction, not
just confidence that something is AI-generated.

## Uncertainty Representation

A score near `0.50` means the signals are mixed or weak. A confidence score of
`0.60` means the system only leans 60/40 toward one side, so the reader should
see an uncertain label instead of a strong AI or human claim. A confidence score
near `0.95` means the combined signals strongly agree in one direction.

Raw signal outputs are mapped into a calibrated `ai_probability` by weighting
the signal `ai_probability` values. The output is then mapped into labels with
asymmetric thresholds:

| Combined AI probability | Result | Label category |
| --- | --- | --- |
| `>= 0.85` | `likely_ai` | High-confidence AI |
| `> 0.25` and `< 0.85` | `uncertain` | Mixed or weak evidence |
| `<= 0.25` | `likely_human` | High-confidence human |

The AI threshold is intentionally high because a false positive against a human
creator is more harmful than leaving a suspicious post uncertain. The system is
validated with test inputs that should produce different scores: generic,
template-like prose should score higher for AI probability; personal,
idiosyncratic writing should score lower; short or mixed examples should remain
uncertain.

## Transparency Label Design

The label variants are written before implementation so the code can match them
exactly:

| Variant | Result | Exact text |
| --- | --- | --- |
| High-confidence AI | `likely_ai` | `"Provenance Guard: This work is likely AI-generated. The detection score is {confidence_percent}% confidence. The creator may appeal this label."` |
| High-confidence human | `likely_human` | `"Provenance Guard: This work is likely human-created. The detection score is {confidence_percent}% confidence."` |
| Uncertain | `uncertain` | `"Provenance Guard: Authorship is uncertain. The detection signals were mixed or not strong enough, with {confidence_percent}% confidence. This should not be treated as an AI-generated label."` |

These labels avoid internal terms like "classifier output" or "logit." The
uncertain label is intentionally different text, not just the high-confidence
label with a lower number.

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

The creator appeals through `POST /appeal` or `POST /appeals` with the content
ID or submission ID and their reasoning. The appeal API looks up the original
submission, records the reason, updates the submission status to `under_review`,
and writes an audit event that keeps the appeal attached to the original
decision. A human reviewer can then see the original score, signal details,
label, and appeal reason in the log or dashboard.

## Appeals Workflow

Who can appeal: the creator who submitted the content can appeal by providing
the original `content_id` or `submission_id` and free-text
`creator_reasoning` or `reason`. The system rejects appeals for unknown
submissions and rejects appeals where the reasoning is missing.

On appeal receipt, the system inserts an appeal record with status
`under_review`, updates the original submission status to `under_review`, and
writes an `appeal_submitted` audit event. The audit event stores the appeal
reason alongside the original attribution result, confidence score, AI
probability, transparency label, and signal details.

A human reviewer opening the appeal queue sees the submission ID, creator ID,
title, content excerpt, original result, confidence score, individual signal
scores, transparency label text, appeal reason, appeal timestamp, and current
status. The reviewer does not need to rerun classification before deciding what
to do next.

## Anticipated Edge Cases

1. A poem with heavy repetition and simple vocabulary may be misclassified as
   AI-generated because stylometry will see low vocabulary diversity and repeated
   structure, even when repetition is an intentional human artistic choice.
2. A polished academic or grant-style paragraph by a human may trigger the
   lexical pattern detector because formal writing often uses transitions like
   "overall," "it is important to note," or "this highlights."
3. Very short submissions, such as a two-line caption or haiku, provide too
   little evidence for sentence variance, type-token ratio, or phrase matching.
   These should usually remain uncertain.
4. AI-generated text that has been heavily edited by a human may look less
   uniform and may avoid generic phrases, causing all signals to produce weaker
   AI evidence.

## API Surface Sketch

| Endpoint | Accepts | Returns | Purpose |
| --- | --- | --- | --- |
| `POST /submit` | JSON object with `creator_id`, `content`, optional `title`, optional `content_type`, optional `metadata` | `submission_id`, `content_type`, `result`, `confidence_score`, `ai_probability`, `transparency_label`, `signals`, `ensemble`, optional `creator_certificate`, optional `verified_human_badge`, `status` | Classify text or image metadata and return the label a reader would see. |
| `POST /appeal` / `POST /appeals` | JSON object with `content_id` or `submission_id`, plus `creator_reasoning` or `reason` | Appeal record plus original decision summary | Let creators contest a classification and move the submission to `under_review`. |
| `GET /log` | Optional `limit` query parameter | Structured audit events | Show stored decision and appeal evidence. |
| `GET /dashboard` | No body | HTML page with result counts, appeal rate, average confidence, recent submissions, and certificate badges | Review detection patterns and appeal trends. |
| `POST /certificates/request` | JSON object with `creator_id`, `verification_method`, optional `evidence` | Verification request with `pending_review` status | Let a creator request a verified-human credential. |
| `POST /certificates/{certificate_id}/approve` | JSON object with reviewer/admin notes | Active certificate record | Approve a manual verification request. |
| `GET /certificates/{creator_id}` | No body | Active certificate status or no active certificate | Let the platform check whether a creator has a verified-human credential. |
| `GET /` | No body | Service metadata and endpoint list | Small health/discovery endpoint. |

## Stretch Feature Plan

### Ensemble Detection

The required version classifies with two signals. The stretch version adds a
third lexical pattern signal and returns an `ensemble` object that records signal
names and weights. Final AI probability is calculated as:

```text
(0.50 * groq_llm) + (0.30 * stylometry) + (0.20 * lexical_patterns)
```

The lexical signal scans normalized content for generic AI-like wording, stock
transitions, and repeated template language. It should not override the other
signals alone; it adds useful evidence when the LLM and stylometric signals are
mixed.

### Provenance Certificate

A creator can request a verified-human credential through
`POST /certificates/request`. A reviewer approves it through
`POST /certificates/{certificate_id}/approve`. Once active, the certificate is
looked up during `POST /submit` and included in the response as
`creator_certificate` plus this separate display text:

```text
"Verified Human: This creator completed an additional Provenance Guard verification step. Certificate ID: {certificate_id}."
```

This badge does not replace the transparency label. It gives readers additional
creator context while the content classification label remains visible.

### Analytics Dashboard

The dashboard stretch feature implements `GET /dashboard` as an analytics page
backed by SQLite. It shows detection counts by result, appeal rate, average
confidence, content-type counts, recent submissions, appeals, and certificate
badges for verified creators.

### Multi-Modal Support

`POST /submit` accepts `content_type`, defaulting to `text`. The stretch version
also supports `image_metadata`. For `image_metadata`, `content` is the image
description or caption, and optional `metadata` stores structured fields such as
tool name, upload source, declared creation method, or alt text. The detection
pipeline still evaluates normalized text, but audit logs preserve the original
content type and metadata.

## AI Tool Plan

### M3: Submission Endpoint + First Signal

Spec sections to provide to the AI tool:

- `## Architecture`
- `## Architecture Narrative`
- `## Detection Signal Decisions`
- `### Signal Output Shapes`
- `## API Surface Sketch`

Request to the AI tool:

Generate a Flask app skeleton with `POST /submit`, JSON validation, SQLite
initialization, and the first detection signal function for the Groq LLM
classifier. The endpoint should accept `creator_id`, `content`, and optional
`title`, then return structured JSON with `submission_id`, first signal output,
and placeholder fields for the later combined result.

Verification before moving on:

- Submit a personal human-style paragraph and confirm the endpoint returns JSON.
- Submit generic AI-style prose and confirm the first signal returns an
  `ai_probability` and `confidence`.
- Confirm validation rejects missing `creator_id` or missing `content`.
- Confirm no transparency label is finalized until scoring rules from M4 are
  implemented.

### M4: Second Signal + Confidence Scoring

Spec sections to provide to the AI tool:

- `## Detection Signal Decisions`
- `### Signal Output Shapes`
- `## Uncertainty Representation`
- `## Architecture`

Request to the AI tool:

Generate the stylometric signal function and scoring logic. The signal should
measure sentence length variance, type-token ratio, repetition, and punctuation
variety. The scoring layer should combine signal outputs with the documented
weights, compute `ai_probability`, compute `confidence_score`, and map scores to
`likely_ai`, `likely_human`, or `uncertain`.

Verification before moving on:

- Use one generic AI-style sample and one personal human-style sample and confirm
  they produce noticeably different confidence scores.
- Confirm an ambiguous or short sample lands in the `uncertain` range.
- Confirm `0.51` and `0.70` do not produce a high-confidence AI label.
- Confirm `>= 0.85` maps to `likely_ai` and `<= 0.25` maps to `likely_human`.

### M5: Production Layer

Spec sections to provide to the AI tool:

- `## Transparency Label Design`
- `## Appeals Workflow`
- `## Anticipated Edge Cases`
- `## Architecture`
- `## API Surface Sketch`

Request to the AI tool:

Generate label-building logic, `POST /appeal` plus a `POST /appeals`
compatibility alias, structured audit logging, submission status updates, and
rate limiting for `POST /submit`. The appeal endpoint should capture creator
reasoning, look up the original submission, update the submission status to
`under_review`, and log the appeal with the original classification decision.

Verification before moving on:

- Confirm all three transparency labels are reachable with controlled scoring
  inputs.
- Submit an appeal and confirm the response includes creator reasoning and
  original decision details.
- Confirm the original submission status changes to `under_review`.
- Confirm `GET /log` shows at least one decision event and one appeal event with
  timestamps, result, confidence score, and label text.
- Trigger the rate limit and confirm the API returns `429`.

## Components

| Component | Responsibility |
| --- | --- |
| Flask API | JSON endpoints for submissions, appeals, audit log access, and dashboard review. |
| Flask-Limiter | Per-IP rate limits on `POST /submit`: `10 per minute` and `100 per day`. |
| Groq signal | Uses `llama-3.3-70b-versatile` to estimate AI probability from semantic and stylistic context. |
| Stylometric signal | Computes sentence uniformity, type-token ratio, repetition, and punctuation variety in pure Python. |
| Lexical pattern signal | Detects generic AI-like wording, stock transitions, and repeated template language. |
| Scoring layer | Combines signal scores, applies thresholds, records ensemble weights, and generates confidence-aware labels. |
| Certificate service | Handles creator verification requests, approval, active certificate lookup, and verified-human badge text. |
| Modality normalizer | Converts `text` and `image_metadata` submissions into normalized detection input while preserving content type and metadata. |
| Analytics service | Aggregates detection counts, appeal rate, and average confidence for the dashboard. |
| SQLite store | Persists submissions, signal details, appeals, and audit events. |
| Dashboard | HTML view for detection patterns, appeal rate, average confidence, recent decisions, certificate badges, and appeal status. |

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
| `provenance_guard/certificates.py` | Verification request creation, manual approval, active certificate lookup, and badge text generation. |
| `provenance_guard/analytics.py` | Dashboard aggregate calculations for detection counts, appeal rate, and average confidence. |
| `provenance_guard/modalities.py` | Content type validation and normalization for `text` and `image_metadata`. |
| `provenance_guard/validation.py` | JSON body validation, required string normalization, optional string normalization, and error helpers. |
| `provenance_guard/routes/submissions.py` | `POST /submit` and the root service metadata endpoint. |
| `provenance_guard/routes/appeals.py` | `POST /appeal`, `POST /appeals`, submission lookup, status update coordination, and appeal responses. |
| `provenance_guard/routes/logs.py` | `GET /log` audit-log response logic. |
| `provenance_guard/routes/dashboard.py` | `GET /dashboard` query and HTML rendering logic. |
| `provenance_guard/routes/certificates.py` | Certificate request, approval, and lookup endpoints. |
| `provenance_guard/signals/groq_signal.py` | Groq LLM classification request, response parsing, and Groq-specific error handling. |
| `provenance_guard/signals/stylometry.py` | Sentence, vocabulary, repetition, and punctuation heuristic scoring. |
| `provenance_guard/signals/lexical_patterns.py` | Phrase-pattern matching for generic AI-like wording and template language. |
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
- content_type
- metadata_json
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

certificates
- id
- creator_id
- status
- verification_method
- reviewer_notes
- issued_at
- expires_at

verification_requests
- id
- creator_id
- verification_method
- evidence_json
- status
- created_at
- reviewed_at
```

Stretch data model notes:

- `submissions.content_type` defaults to `text` and can also be
  `image_metadata`.
- `submissions.metadata_json` stores optional structured metadata for
  multi-modal submissions.
- `certificates` stores approved verified-human credentials.
- `verification_requests` stores pending and reviewed certificate requests.
- `audit_events` records certificate requests, certificate approvals,
  multi-modal submissions, appeals, and classification decisions.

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
- Stretch ensemble responses include three signals and weights that sum to
  `1.0`.
- Text submissions remain backward compatible when `content_type` is omitted.
- Image metadata submissions are accepted and audited with
  `content_type: "image_metadata"`.
- Approved provenance certificates appear in submission responses and dashboard
  rows.
- The analytics dashboard displays detection counts, appeal rate, and average
  confidence.

## Stretch Assumptions

- All four stretch features are implemented: ensemble detection, provenance
  certificates, analytics dashboard, and multi-modal support.
- Multi-modal support means image descriptions or structured metadata, not
  binary image upload.
- Certificate verification uses a manual approval flow suitable for a course
  project.
- The verified-human badge is separate from the three required transparency
  label variants.
