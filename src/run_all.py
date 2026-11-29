"""Run the full immunization coverage pipeline end-to-end.

Usage
-----
    python -m src.run_all             # reuse verified cache
    python -m src.run_all --force     # re-download raw files first

Each stage is a separate process so a failure in one stage does not leave a
partially updated in-memory pipeline. Raw files are cached, so re-running is
fast and idempotent.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time

from . import config as C

STAGES = [
    ("acquire", "Download and cache raw API responses"),
    ("clean", "Harmonise data and run quality checks"),
    ("analysis", "Build analytical tables and headline metrics"),
    ("viz", "Render the 11 figures"),
    ("report", "Write the Markdown and HTML reports"),
]


def main(force: bool = False) -> None:
    print(f"Project root: {C.ROOT}")
    started = time.monotonic()
    for i, (module, description) in enumerate(STAGES, 1):
        print(f"\n[{i}/{len(STAGES)}] {module} — {description}")
        cmd = [sys.executable, "-m", f"src.{module}"]
        if force and module == "acquire":
            cmd.append("--force")
        result = subprocess.run(cmd, cwd=C.ROOT, check=False)
        if result.returncode != 0:
            raise SystemExit(f"Pipeline stopped: src.{module} failed "
                             f"(exit code {result.returncode})")

    elapsed = time.monotonic() - started
    print(f"\nPipeline complete in {elapsed:.1f}s.")
    print(f"  Report: {C.REPORTS / 'immunization_report.html'}")
    print(f"  Figures: {C.FIGURES}")
    print(f"  Tables:  {C.TABLES}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the full analysis pipeline")
    parser.add_argument("--force", action="store_true",
                        help="re-download raw files before analysis")
    args = parser.parse_args()
    main(force=args.force)
