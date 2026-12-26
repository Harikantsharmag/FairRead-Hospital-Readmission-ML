"""Settings and command-line checks."""
import os
import subprocess
import sys

from src.utils.config import load_config

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_quick_run_does_not_overwrite_full_results():
    path = os.path.join(ROOT, "configs", "config.yaml")
    full, quick = load_config(path), load_config(path, quick=True)
    for key in ("metrics", "figures", "models"):
        assert full["paths"][key] != quick["paths"][key]
        assert "quick" in quick["paths"][key]


def test_unknown_stage_gives_a_clear_message():
    for option in ("--stages", "--from-stage"):
        run = subprocess.run([sys.executable, "run_pipeline.py", option, "typo"], cwd=ROOT,
                             capture_output=True, text=True, check=False)
        assert run.returncode != 0
        assert "Traceback" not in run.stderr
        assert "evaluate" in run.stderr
