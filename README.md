# Vertical Distillation Platform

Lightweight project skeleton for a vertical distillation workflow.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Local AI service

The default service endpoint is configured via `API_BASE_URL` in `.env`.

Example curl:

```bash
curl http://localhost:1234/api/v1/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "model": "qwen/qwen3-coder-30b",
    "system_prompt": "You answer only in rhymes.",
    "input": "What is your favorite color?"
  }'
```

If `python3 -m venv` fails on Ubuntu/Debian, install:

```bash
sudo apt install python3-venv
```

## Layout

- `configs/` configuration files
- `src/` source code
- `scripts/` helper prompts
- `data/` runtime data (ignored)
- `logs/` runtime logs (ignored)

## Data schema

| Data type | Structure | Purpose |
| --- | --- | --- |
| Seed questions | `[{id, question, context, tags, difficulty}]` | User-provided original scenarios |
| Synthetic training data | `[{problem, chain_of_thought, solution, difficulty, metadata, quality_score}]` | Model-generated training triples |
| Negative samples | `[{problem, wrong_answer, error_type, correction}]` | DPO or contrastive learning negatives |
| Evaluation report | `{task_id, capability, metrics: {accuracy, robustness, latency}, radar_scores, timestamp}` | Quantified capability evaluation |

## Modules

| Module | Subfeature | Description |
| --- | --- | --- |
| Capability configuration center | Capability registry | Define name, description, unique id, domain |
|  | Format specification | Input/output JSON Schema and multimodal extension |
|  | Evaluation standards | Automated scoring rules and thresholds |
| Question generalization engine | Difficulty grading | simple/medium/hard/edge data generation |
|  | Parameter mutation | Replace values, entities, time, conditions |
|  | Adversarial injection | Noise, ambiguous instructions, boundary traps |
|  | Multilingual support | zh-en mix and cross-lingual variants |
| Quality filter gateway | Logical validation | Self-reflection for CoT and answer consistency |
|  | Relevance filter | Semantic similarity to target capability |
|  | Rule engine | Custom business rules for cleaning |
|  | De-dup and masking | Semantic dedup + PII mask + sensitive word filter |
| Iterative optimization loop | Weakness analysis | Find error patterns and weak spots |
|  | Reverse generation | Teacher targeted data augmentation |
|  | Version management | Dataset/model/config traceability and rollback |

## Workflow

```mermaid
graph LR
    A[Capability Definition] --> B[Seed Input]
    B --> C[Data Generalization]
    C --> D[Quality Filtering]
    D --> E[Iterative Optimization]
    E --> C
```

## Requirements doc

See `docs/requirements.md` for the full Chinese requirements.

## Milestones

See `docs/milestones.md` for actionable milestones and tasks.
