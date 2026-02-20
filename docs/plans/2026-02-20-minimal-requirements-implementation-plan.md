# Minimal Requirements & Doc Consistency Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add a module-based requirements doc, a doc-implementation consistency checker, and a minimal capability-config draft agent for ease of use.

**Architecture:** Keep changes additive and small: introduce a structured module requirements document, a Python script that parses declared references and schema fields from that document, and a lightweight agent that produces a deterministic capability configuration draft from user需求文本.

**Tech Stack:** Python 3, PyYAML, jsonschema, pytest.

---

### Task 1: Add module requirements document with machine-readable blocks

**Files:**
- Create: `docs/requirements/module-requirements.md`

**Step 1: Write the failing test**

Create `tests/docs/test_module_requirements_blocks.py`:

```python
from __future__ import annotations

from pathlib import Path


def test_module_requirements_has_machine_readable_blocks() -> None:
    doc_path = Path("docs/requirements/module-requirements.md")
    content = doc_path.read_text(encoding="utf-8")
    assert "```requirements" in content
    assert "capability_configuration_center" in content
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/docs/test_module_requirements_blocks.py -v`
Expected: FAIL with file not found or missing marker.

**Step 3: Write minimal implementation**

Create `docs/requirements/module-requirements.md` containing a structured block per module:

```markdown
# 模块化需求清单

```requirements
module: capability_configuration_center
references:
  - configs/capability_profile.yaml
  - configs/schemas/sql_distillation_input.json
  - configs/schemas/sql_distillation_output.json
config_fields:
  capability_profile:
    - id
    - name
    - description
    - domain
    - enabled
    - input_schema
    - output_schema
    - evaluation_thresholds
schema_fields:
  input_schema:
    - id
    - question
    - context
    - difficulty
  output_schema:
    - problem
    - chain_of_thought
    - solution
    - difficulty
ease_of_use:
  defaults:
    - enabled: true
    - difficulty: simple
```

```requirements
module: question_generalization_engine
references:
  - src/generation/prompt_engine.py
  - scripts/evolution_prompt.txt
ease_of_use:
  defaults:
    - difficulty: simple
```

```requirements
module: quality_filter_gateway
references:
  - src/generation/quality_filter.py
ease_of_use:
  defaults:
    - quality_score_min: 0.8
```

```requirements
module: iterative_optimization_loop
references:
  - src/core/workflow_orchestrator.py
ease_of_use:
  defaults:
    - cycle: 1
```

```requirements
module: capability_config_draft_agent
references:
  - src/capability/requirement_agent.py
io:
  input: user_requirements_text
  output: capability_profile_draft
constraints:
  - no_document_snippets
```
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/docs/test_module_requirements_blocks.py -v`
Expected: PASS.

**Step 5: Commit**

```bash
git add docs/requirements/module-requirements.md tests/docs/test_module_requirements_blocks.py
git commit -m "docs: add module requirements with structured blocks"
```

---

### Task 2: Implement doc-implementation consistency checker

**Files:**
- Create: `scripts/doc_impl_check.py`
- Create: `reports/.gitkeep`
- Create: `tests/scripts/test_doc_impl_check.py`

**Step 1: Write the failing test**

Create `tests/scripts/test_doc_impl_check.py`:

```python
from __future__ import annotations

import json
from pathlib import Path
from subprocess import run


def test_doc_impl_check_creates_report(tmp_path: Path) -> None:
    report_path = tmp_path / "doc-impl-check.json"
    result = run(
        ["python", "scripts/doc_impl_check.py", "--report", str(report_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    assert "errors" in payload
    assert "warnings" in payload
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/scripts/test_doc_impl_check.py -v`
Expected: FAIL with script not found.

**Step 3: Write minimal implementation**

Create `scripts/doc_impl_check.py`:

```python
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml


def load_requirement_blocks(text: str) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    marker = "```requirements"
    for chunk in text.split(marker)[1:]:
        body = chunk.split("```", 1)[0]
        data = yaml.safe_load(body)
        if isinstance(data, dict):
            blocks.append(data)
    return blocks


def check_references(repo_root: Path, refs: list[str]) -> list[str]:
    missing = []
    for ref in refs:
        if not (repo_root / ref).exists():
            missing.append(ref)
    return missing


def check_schema_fields(schema_path: Path, fields: list[str]) -> list[str]:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    properties = set(schema.get("properties", {}).keys())
    return [field for field in fields if field not in properties]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="reports/doc-impl-check.json")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    doc_path = repo_root / "docs" / "requirements" / "module-requirements.md"
    content = doc_path.read_text(encoding="utf-8")
    blocks = load_requirement_blocks(content)

    report: dict[str, Any] = {"errors": [], "warnings": []}

    for block in blocks:
        refs = block.get("references", [])
        missing = check_references(repo_root, refs)
        if missing:
            report["errors"].append({
                "module": block.get("module"),
                "missing_references": missing,
            })

        schema_fields = block.get("schema_fields", {})
        input_fields = schema_fields.get("input_schema", [])
        output_fields = schema_fields.get("output_schema", [])
        if input_fields:
            missing_fields = check_schema_fields(
                repo_root / "configs" / "schemas" / "sql_distillation_input.json",
                input_fields,
            )
            if missing_fields:
                report["warnings"].append({
                    "module": block.get("module"),
                    "missing_input_fields": missing_fields,
                })
        if output_fields:
            missing_fields = check_schema_fields(
                repo_root / "configs" / "schemas" / "sql_distillation_output.json",
                output_fields,
            )
            if missing_fields:
                report["warnings"].append({
                    "module": block.get("module"),
                    "missing_output_fields": missing_fields,
                })

    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

Create `reports/.gitkeep` to keep the folder in git.

**Step 4: Run test to verify it passes**

Run: `pytest tests/scripts/test_doc_impl_check.py -v`
Expected: PASS.

**Step 5: Commit**

```bash
git add scripts/doc_impl_check.py reports/.gitkeep tests/scripts/test_doc_impl_check.py
git commit -m "feat: add doc-implementation consistency checker"
```

---

### Task 3: Add capability config draft agent (minimal)

**Files:**
- Create: `src/capability/requirement_agent.py`
- Modify: `src/capability/__init__.py`
- Create: `tests/capability/test_requirement_agent.py`

**Step 1: Write the failing test**

Create `tests/capability/test_requirement_agent.py`:

```python
from __future__ import annotations

from capability.requirement_agent import build_capability_draft


def test_build_capability_draft_returns_required_fields() -> None:
    draft = build_capability_draft("生成SQL查询能力")
    assert draft["id"]
    assert draft["name"]
    assert draft["description"]
    assert draft["domain"]
    assert draft["enabled"] is True
    assert draft["input_schema"]
    assert draft["output_schema"]
    assert draft["evaluation_thresholds"]
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/capability/test_requirement_agent.py -v`
Expected: FAIL with import error.

**Step 3: Write minimal implementation**

Create `src/capability/requirement_agent.py`:

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CapabilityDraft:
    id: str
    name: str
    description: str
    domain: str
    enabled: bool
    input_schema: str
    output_schema: str
    evaluation_thresholds: dict[str, dict[str, float]]


def build_capability_draft(requirements_text: str) -> dict[str, Any]:
    normalized = "_".join(requirements_text.strip().split()) or "capability"
    capability_id = normalized.lower()
    return CapabilityDraft(
        id=capability_id,
        name=capability_id,
        description=requirements_text.strip() or "capability draft",
        domain="general",
        enabled=True,
        input_schema="schemas/default_input.json",
        output_schema="schemas/default_output.json",
        evaluation_thresholds={
            "accuracy": {"min": 0.8},
            "robustness": {"min": 0.7},
            "latency": {"max": 2.0},
        },
    ).__dict__
```

Modify `src/capability/__init__.py` to export `build_capability_draft`.

**Step 4: Run test to verify it passes**

Run: `pytest tests/capability/test_requirement_agent.py -v`
Expected: PASS.

**Step 5: Commit**

```bash
git add src/capability/requirement_agent.py src/capability/__init__.py tests/capability/test_requirement_agent.py
git commit -m "feat: add minimal capability configuration draft agent"
```

---

### Task 4: Update docs to reference new agent and checks

**Files:**
- Modify: `docs/requirements.md`

**Step 1: Write the failing test**

Create `tests/docs/test_requirements_mentions_agent.py`:

```python
from __future__ import annotations

from pathlib import Path


def test_requirements_mentions_draft_agent() -> None:
    content = Path("docs/requirements.md").read_text(encoding="utf-8")
    assert "配置草案" in content
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/docs/test_requirements_mentions_agent.py -v`
Expected: FAIL.

**Step 3: Write minimal implementation**

Add a short subsection in `docs/requirements.md` under the capability configuration center describing the new agent for config drafts.

**Step 4: Run test to verify it passes**

Run: `pytest tests/docs/test_requirements_mentions_agent.py -v`
Expected: PASS.

**Step 5: Commit**

```bash
git add docs/requirements.md tests/docs/test_requirements_mentions_agent.py
git commit -m "docs: mention capability config draft agent"
```

---

### Task 5: Add a quick run command to docs

**Files:**
- Modify: `docs/requirements/module-requirements.md`

**Step 1: Write the failing test**

Create `tests/docs/test_doc_impl_check_usage.py`:

```python
from __future__ import annotations

from pathlib import Path


def test_doc_impl_check_usage_present() -> None:
    content = Path("docs/requirements/module-requirements.md").read_text(encoding="utf-8")
    assert "doc_impl_check.py" in content
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/docs/test_doc_impl_check_usage.py -v`
Expected: FAIL.

**Step 3: Write minimal implementation**

Add a short usage note in `docs/requirements/module-requirements.md`:

```markdown
运行检查：`python scripts/doc_impl_check.py`
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/docs/test_doc_impl_check_usage.py -v`
Expected: PASS.

**Step 5: Commit**

```bash
git add docs/requirements/module-requirements.md tests/docs/test_doc_impl_check_usage.py
git commit -m "docs: add doc-impl check usage"
```

---

### Task 6: Run full test suite

**Files:**
- None

**Step 1: Run tests**

Run: `pytest -v`
Expected: PASS.

**Step 2: Commit**

```bash
git status
```

---

**Plan complete and saved to** `docs/plans/2026-02-20-minimal-requirements-implementation-plan.md`.

Two execution options:

1. Subagent-Driven (this session) - I dispatch a fresh subagent per task, review between tasks.
2. Parallel Session (separate) - Open a new session with executing-plans, batch execution with checkpoints.

Which approach?
