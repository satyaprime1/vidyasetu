"""QA Runbook script: execute all local validators and unit test suites."""

import subprocess
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

CHECKS = [
    (
        "Lesson Data Validator",
        [sys.executable, str(ROOT_DIR / "scripts" / "validate_lessons.py")],
    ),
    (
        "Quiz Bank Validator",
        [sys.executable, str(ROOT_DIR / "scripts" / "validate_quizzes.py")],
    ),
    (
        "Unit Test Suite (tests/)",
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(ROOT_DIR / "tests"), "-v"],
    ),
]


def run_check(name, command):
    """Run a single QA check command and return result metadata."""
    start = time.perf_counter()
    proc = subprocess.run(
        command,
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    elapsed = time.perf_counter() - start
    return {
        "name": name,
        "returncode": proc.returncode,
        "elapsed": elapsed,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def main():
    results = [run_check(name, cmd) for name, cmd in CHECKS]

    print("=" * 72)
    print("VIDYASETU QA RUNBOOK SUMMARY")
    print("=" * 72)
    print(f"{'Check Name':<32} {'Status':<10} {'Exit':<6} {'Time (s)':<8}")
    print("-" * 72)

    failures = []
    for res in results:
        status = "PASS" if res["returncode"] == 0 else "FAIL"
        print(
            f"{res['name']:<32} {status:<10} {res['returncode']:<6} {res['elapsed']:<8.3f}"
        )
        if res["returncode"] != 0:
            failures.append(res)

    print("-" * 72)
    print(
        f"Total Checks: {len(results)} | Passed: {len(results) - len(failures)} | Failed: {len(failures)}"
    )

    for res in results:
        print(f"\n--- {res['name']} ---")
        if res["stdout"]:
            print(res["stdout"])
        if res["stderr"]:
            print(res["stderr"])

    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
