"""Coverage gate test enforcing at least 80% statement coverage for backend/app."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
MIN_BACKEND_COVERAGE_PCT = 80.0
_GATE_ENV_VAR = "YAPPIFY_COVERAGE_GATE_ACTIVE"


def assert_coverage_at_least(
    percent_covered: float,
    minimum: float = MIN_BACKEND_COVERAGE_PCT,
    *,
    details: str = "",
) -> None:
    """Raise AssertionError when measured coverage falls below minimum."""
    if percent_covered < minimum:
        suffix = f"\n{details}" if details else ""
        raise AssertionError(
            f"Backend coverage {percent_covered:.2f}% is below the {minimum:.2f}% minimum.{suffix}"
        )


def test_coverage_threshold_rejects_below_80_percent() -> None:
    """Threshold helper fails below 80% and passes at or above 80%."""
    assert_coverage_at_least(80.0)
    assert_coverage_at_least(100.0)
    with pytest.raises(AssertionError, match=r"79\.90%.*80\.00%"):
        assert_coverage_at_least(79.9, details="app/sample.py: 79.90%")


def test_backend_coverage_meets_80_percent_minimum(tmp_path: Path) -> None:
    """Run backend tests under coverage in an isolated subprocess and enforce >= 80%."""
    if os.environ.get(_GATE_ENV_VAR) == "1":
        return

    cov_data_file = tmp_path / ".coverage"
    cov_json_file = tmp_path / "coverage.json"

    env = os.environ.copy()
    env[_GATE_ENV_VAR] = "1"
    env["COVERAGE_FILE"] = str(cov_data_file)

    run_proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "coverage",
            "run",
            "--source=app",
            "-m",
            "pytest",
            "-q",
            "-k",
            "not test_backend_coverage_meets_80_percent_minimum",
        ],
        cwd=str(BACKEND_DIR),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert run_proc.returncode == 0, (
        "Inner backend test run failed while measuring coverage:\n"
        f"{run_proc.stdout}\n{run_proc.stderr}"
    )

    json_proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "coverage",
            "json",
            "-o",
            str(cov_json_file),
        ],
        cwd=str(BACKEND_DIR),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert json_proc.returncode == 0, (
        f"Failed to export coverage JSON:\n{json_proc.stdout}\n{json_proc.stderr}"
    )

    report = json.loads(cov_json_file.read_text(encoding="utf-8"))
    total_pct = float(report["totals"]["percent_covered"])
    file_lines = [
        f"{rel}: {info['summary']['percent_covered']:.2f}%"
        for rel, info in sorted(report["files"].items())
    ]
    assert_coverage_at_least(
        total_pct,
        MIN_BACKEND_COVERAGE_PCT,
        details="\n".join(file_lines),
    )
