"""
main.py

ShadowAI-Enterprise Dataset Generator
======================================
Single entry point that runs all three generation stages in order.

Usage
-----
    python main.py                  # full pipeline
    python main.py --stage 1        # employees only
    python main.py --stage 2        # sessions only  (requires employees.csv)
    python main.py --stage 3        # violations only (requires enterprise_sessions.csv)

Output
------
After a full run the following files will exist in outputs/ :

    employees.csv               500 employee behavioral profiles
    enterprise_sessions.csv     191,370 raw network sessions (master table)
    detector_view.csv           Content-free subset  -- fed to Isolation Forest ONLY
    investigator_view.csv       Enriched subset      -- opened post-flag only
    ground_truth.csv            Labels               -- used for evaluation only
    employee_statistics.json    Generation summary
    session_statistics.json     Session-level summary
    statistics.json             Violation-level summary
    integrity_report.json       Cross-file row-count verification

All runs are deterministic at SEED = 42.
Re-running the full pipeline with unchanged config/ files produces
identical output.

Pipeline stages
---------------
Stage 1  employee_generator.py    Reads  : config/departments.json
                                  Writes : outputs/employees.csv

Stage 2  session_generator.py     Reads  : outputs/employees.csv
                                           config/departments.json
                                           config/ai_services.json
                                           config/network_profiles.json
                                  Writes : outputs/enterprise_sessions.csv

Stage 3  violation_generator.py   Reads  : outputs/employees.csv
                                           outputs/enterprise_sessions.csv
                                           config/scenarios.json
                                           config/resources.json
                                           config/ai_services.json
                                           config/network_profiles.json
                                  Writes : outputs/detector_view.csv
                                           outputs/investigator_view.csv
                                           outputs/ground_truth.csv
                                           outputs/statistics.json
                                           outputs/integrity_report.json
"""

import argparse
import sys
import time
import runpy
from pathlib import Path


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
GENERATORS_DIR = BASE_DIR / "generators"
OUTPUTS_DIR = BASE_DIR / "outputs"

OUTPUTS_DIR.mkdir(exist_ok=True)

# ============================================================
# STAGE DEFINITIONS
# ============================================================

STAGES = {
    1: {
        "name": "Employee Generation",
        "script": GENERATORS_DIR / "employee_generator.py",
        "requires": [],
        "produces": [OUTPUTS_DIR / "employees.csv"],
    },
    2: {
        "name": "Session Generation",
        "script": GENERATORS_DIR / "session_generator.py",
        "requires": [OUTPUTS_DIR / "employees.csv"],
        "produces": [OUTPUTS_DIR / "enterprise_sessions.csv"],
    },
    3: {
        "name": "Violation Injection",
        "script": GENERATORS_DIR / "violation_generator.py",
        "requires": [
            OUTPUTS_DIR / "employees.csv",
            OUTPUTS_DIR / "enterprise_sessions.csv",
        ],
        "produces": [
            OUTPUTS_DIR / "detector_view.csv",
            OUTPUTS_DIR / "investigator_view.csv",
            OUTPUTS_DIR / "ground_truth.csv",
        ],
    },
}


# ============================================================
# HELPERS
# ============================================================

def banner(text):
    width = 70
    print("\n" + "=" * width)
    print(f"  {text}")
    print("=" * width)


def check_requirements(stage_num):
    """Raise a clear error if required input files are missing."""
    stage = STAGES[stage_num]
    missing = [str(p) for p in stage["requires"] if not p.exists()]
    if missing:
        print(f"\n[ERROR] Stage {stage_num} requires the following files which don't exist:")
        for f in missing:
            print(f"  ✗  {f}")
        required_stage = stage_num - 1
        print(f"\n  Run Stage {required_stage} first:  python main.py --stage {required_stage}\n")
        sys.exit(1)


def run_stage(stage_num):
    """Execute a generator script in the current process via runpy."""
    stage = STAGES[stage_num]

    banner(f"STAGE {stage_num} — {stage['name']}")
    check_requirements(stage_num)

    script = stage["script"]
    if not script.exists():
        print(f"[ERROR] Generator script not found: {script}")
        sys.exit(1)

    t0 = time.time()

    # runpy executes the script in a fresh namespace, same as running it
    # directly with `python script.py`, but from within this process.
    # __file__ inside the generator will resolve correctly via runpy.
    runpy.run_path(str(script), run_name="__main__")

    elapsed = time.time() - t0

    print(f"\n  Stage {stage_num} completed in {elapsed:.1f}s")

    # Confirm expected output files were produced
    produced = stage["produces"]
    for f in produced:
        status = "✓" if f.exists() else "✗  MISSING"
        print(f"  {status}  {f.name}")


# ============================================================
# MAIN
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="ShadowAI-Enterprise Dataset Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py              # full pipeline (stages 1 → 2 → 3)\n"
            "  python main.py --stage 1    # employees only\n"
            "  python main.py --stage 2    # sessions only\n"
            "  python main.py --stage 3    # violations only\n"
        ),
    )

    parser.add_argument(
        "--stage",
        type=int,
        choices=[1, 2, 3],
        default=None,
        help="Run a single stage (1, 2, or 3). Omit to run all three.",
    )

    args = parser.parse_args()

    banner("ShadowAI-Enterprise Dataset Generator")
    print(f"  Base directory : {BASE_DIR}")
    print(f"  Outputs        : {OUTPUTS_DIR}")

    if args.stage is not None:
        run_stage(args.stage)
    else:
        # Full pipeline
        t_total = time.time()
        for stage_num in [1, 2, 3]:
            run_stage(stage_num)
        total = time.time() - t_total

        banner("ALL STAGES COMPLETED")
        print(f"  Total time : {total:.1f}s")
        print()
        print("  Output files")
        all_outputs = [f for s in STAGES.values() for f in s["produces"]]
        for f in all_outputs:
            size_mb = f.stat().st_size / (1024 * 1024) if f.exists() else 0
            status = "✓" if f.exists() else "✗  MISSING"
            print(f"  {status}  {f.name:<45} {size_mb:6.1f} MB")
        print()


if __name__ == "__main__":
    main()