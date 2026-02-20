from __future__ import annotations

import sys
from pathlib import Path

from capability import CapabilityRegistry


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    config_path = repo_root / "configs" / "capability_profile.yaml"

    registry = CapabilityRegistry()
    registry.load_from_yaml(config_path)

    capability_id = "sql_distillation"
    input_sample = {
        "id": "sample-001",
        "question": "List all active users.",
        "context": "Table: users(id, status)",
        "difficulty": "simple",
        "tags": ["sql", "select"],
    }
    output_sample = {
        "problem": "Query active users.",
        "chain_of_thought": "Select rows where status is active.",
        "solution": "SELECT * FROM users WHERE status = 'active';",
        "difficulty": "simple",
        "metadata": {"source": "demo"},
        "quality_score": 0.92,
    }
    metrics = {
        "accuracy": 0.85,
        "robustness": 0.72,
        "latency": 1.5,
    }

    try:
        registry.validate_sample(capability_id, input_sample, "input")
        print("Input sample: OK")
        registry.validate_sample(capability_id, output_sample, "output")
        print("Output sample: OK")
        registry.validate_thresholds(capability_id, metrics)
        print("Threshold metrics: OK")
    except Exception as exc:
        print(f"Validation failed: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
