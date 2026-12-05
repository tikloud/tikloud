#!/usr/bin/env python3
"""Enforce per-package line-coverage floors from a coverage.py JSON report.

The report is produced by pytest-cov (``--cov-report=json:reports/coverage.json``)
or by ``coverage json``. Floors are expressed per top-level application package
so a well-tested small app cannot hide an undertested one.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

FLOORS: dict[str, float] = {
    "accounts": 90.0,
    "ops": 95.0,
    "pages": 95.0,
}
DEFAULT_REPORT = Path("reports/coverage.json")


class CoverageReportError(Exception):
    """The coverage report is missing, malformed, or missing a package."""


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise CoverageReportError(f"{label} must be a JSON object.")
    return cast(Mapping[str, Any], value)


def _integer(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise CoverageReportError(f"{label} must be a non-negative integer.")
    return value


def _file_lines(entry: Mapping[str, Any], filename: str) -> tuple[int, int]:
    summary = _mapping(entry.get("summary"), f"{filename} summary")
    covered = _integer(summary.get("covered_lines"), f"{filename} covered_lines")
    statements = _integer(summary.get("num_statements"), f"{filename} num_statements")
    return covered, statements


def package_totals(report: Mapping[str, Any]) -> dict[str, tuple[int, int]]:
    """Return covered/statement line counts for each configured package."""
    files = _mapping(report.get("files"), "coverage report files")
    totals: dict[str, list[int]] = {package: [0, 0] for package in FLOORS}

    for filename, entry in files.items():
        if not isinstance(filename, str):
            raise CoverageReportError("Coverage report file names must be strings.")
        package = filename.replace("\\", "/").split("/", 1)[0]
        if package not in totals:
            continue
        covered, statements = _file_lines(_mapping(entry, f"{filename} entry"), filename)
        totals[package][0] += covered
        totals[package][1] += statements

    return {package: (lines[0], lines[1]) for package, lines in totals.items()}


def _percent(covered: int, statements: int) -> float:
    return 100.0 * covered / statements if statements else 100.0


def check_report(report: Mapping[str, Any]) -> int:
    """Print a package summary and return a process exit code."""
    totals = package_totals(report)
    failures: list[str] = []

    print("Per-package line coverage floors:")
    for package, floor in FLOORS.items():
        covered, statements = totals[package]
        actual = _percent(covered, statements)
        status = "OK" if statements and actual >= floor else "FAIL"
        print(
            f"  {package:<10} {actual:6.2f}% (floor {floor:.2f}%) "
            f"[{covered}/{statements} lines] {status}"
        )
        if not statements:
            failures.append(f"{package}: no coverage data in the report")
        elif actual < floor:
            failures.append(
                f"{package}: {actual:.2f}% is below the {floor:.2f}% floor "
                f"({covered}/{statements} lines covered)"
            )

    if failures:
        sys.stdout.flush()
        print("\nCoverage floors failed:", file=sys.stderr)
        for failure in failures:
            print(f"  ERROR: {failure}", file=sys.stderr)
        return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json",
        default=str(DEFAULT_REPORT),
        help="coverage.py JSON report path (default: reports/coverage.json)",
    )
    args = parser.parse_args(argv)
    report_path = Path(args.json)

    try:
        payload = json.loads(report_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(
            f"ERROR: coverage report not found: {report_path}. "
            "Run 'make coverage' or pytest with --cov-report=json.",
            file=sys.stderr,
        )
        return 2
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read coverage report {report_path}: {exc}", file=sys.stderr)
        return 2

    try:
        report = _mapping(payload, "coverage report")
        return check_report(report)
    except CoverageReportError as exc:
        print(f"ERROR: invalid coverage report {report_path}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
