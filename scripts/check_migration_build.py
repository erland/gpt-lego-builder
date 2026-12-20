"""DEV-017E pre-build gate; the historical full local-engine gate is in pre-cutover Git history."""
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
for script, args in (
    ("verify_engine_pin.py", []),
    ("validate_runtime_distribution_registry.py", []),
    ("test_ci_release_workflows.py", []),
    ("lint_gpt_project.py", []),
    ("test_dev017b_construction_contract.py", []),
    ("test_dev017c_use_cases.py", []),
    ("test_dev017d_state_renderer.py", []),
    ("project_hygiene.py", ["--project-root", ".", "--mode", "final"]),
):
    subprocess.run([sys.executable, "-B", str(root / "scripts" / script), *args],
                   cwd=root, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"), check=True)
