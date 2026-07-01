"""
employee_generator.py

Stage 1 - Employee Generator

Generates synthetic enterprise employees based on department profiles.

Outputs:
    outputs/employees.csv

Author:
Shadow AI Dataset Generator
"""

# ============================================================
# IMPORTS
# ============================================================

import json
import random
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker


# ============================================================
# CONFIGURATION
# ============================================================

SEED = 42
NUM_EMPLOYEES = 500

random.seed(SEED)
np.random.seed(SEED)

fake = Faker()
Faker.seed(SEED)


# ============================================================
# PROJECT PATHS
# ============================================================

# Script is run flat from the project root, with config/ and
# outputs/ as siblings of the script itself

BASE_DIR = Path(__file__).resolve().parent.parent

CONFIG_DIR = BASE_DIR / "config"
OUTPUT_DIR = BASE_DIR / "outputs"
LOG_DIR = BASE_DIR / "logs"

OUTPUT_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)


# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    filename=LOG_DIR / "generation.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


# ============================================================
# LOAD CONFIG
# ============================================================

def load_json(filename):
    """
    Load JSON config file.

    Parameters
    ----------
    filename : str

    Returns
    -------
    dict
    """

    path = CONFIG_DIR / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Config file not found: {path}"
        )

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


departments = load_json("departments.json")


# ============================================================
# VALIDATE CONFIG
# ============================================================


REQUIRED_KEYS = [
    "weight",
    "roles",
    "work_hours",
    "ai_affinity",
    "sessions_per_day",
    "upload_kb",
    "browsers"
]

# ai_affinity / sessions_per_day / upload_kb are {"min": ..., "max": ...}
# dicts. Validate the sub-keys up front rather than failing with a
# raw KeyError deep inside the generator functions.
REQUIRED_RANGE_KEYS = ["min", "max"]
RANGE_FIELDS = ["ai_affinity", "sessions_per_day", "upload_kb"]

# ai_affinity is legitimately allowed to bottom out at 0.00 (a
# department with essentially no AI usage is realistic). sessions_per_day
# and upload_kb represent an *average daily* count/volume, where a
# configured minimum of 0 would mean "this department sometimes does
# nothing all day," which isn't a meaningful baseline to sample
# around -- so those two still require a strictly positive minimum.
FIELDS_ALLOWING_ZERO_MIN = {"ai_affinity"}


def validate_departments_config():

    logger.info("Validating departments.json")

    total_weight = 0

    for department, profile in departments.items():

        for key in REQUIRED_KEYS:

            if key not in profile:
                raise ValueError(
                    f"{department} missing required key '{key}'"
                )

        for field in RANGE_FIELDS:

            for range_key in REQUIRED_RANGE_KEYS:

                if range_key not in profile[field]:
                    raise ValueError(
                        f"{department}.{field} missing required key '{range_key}'"
                    )

            if profile[field]["min"] > profile[field]["max"]:
                raise ValueError(
                    f"{department}.{field} has min > max"
                )

            min_value = profile[field]["min"]

            if field in FIELDS_ALLOWING_ZERO_MIN:
                if min_value < 0:
                    raise ValueError(
                        f"{department}.{field}.min must be >= 0"
                    )
            else:
                if min_value <= 0:
                    raise ValueError(
                        f"{department}.{field}.min must be > 0"
                    )

        total_weight += profile["weight"]

        if len(profile["roles"]) == 0:
            raise ValueError(
                f"{department} has no roles defined."
            )

        if len(profile["browsers"]) == 0:
            raise ValueError(
                f"{department} has no browsers defined."
            )

        if profile["work_hours"]["start"] >= profile["work_hours"]["end"]:
            raise ValueError(
                f"Invalid work hours for {department}"
            )

    if abs(total_weight - 1.0) > 0.01:
        raise ValueError(
            f"Department weights must sum to 1.0. Current sum = {total_weight}"
        )

    logger.info("Department config validated successfully.")


validate_departments_config()


# ============================================================
# STATIC VALUES
# ============================================================
#
# These are global, company-wide distributions (not department-
# specific), so they live here as constants rather than in
# departments.json. Weights are illustrative real-world splits,
# not measured data -- adjust freely.

DEVICE_TYPES = ["Corporate Laptop", "Corporate Desktop"]
DEVICE_TYPE_WEIGHTS = [0.80, 0.20]

OPERATING_SYSTEMS = ["Windows 11", "Windows 10", "Ubuntu 22.04"]
OPERATING_SYSTEM_WEIGHTS = [0.55, 0.35, 0.10]

SENIORITY_LEVELS = ["Junior", "Mid", "Senior"]
SENIORITY_WEIGHTS = [0.45, 0.35, 0.20]

# Most employees start exactly at their department's configured
# hours; a minority shift earlier/later.
WORK_SHIFT_OPTIONS = [0, -1, 1]
WORK_SHIFT_WEIGHTS = [0.70, 0.15, 0.15]

EMPLOYMENT_TYPES = ["Full Time", "Contract", "Intern"]
EMPLOYMENT_TYPE_WEIGHTS = [0.85, 0.10, 0.05]

# Documents the contract with the session generator stage:
# PREFERRED_BROWSER_PROBABILITY of sessions use preferred_browser,
# the rest sample uniformly from allowed_browsers.
PREFERRED_BROWSER_PROBABILITY = 0.8

# Thresholds for bucketing the composite behavior score into a
# categorical label. These bands (20/40/60/80%) are a heuristic,
# not measured data -- worth one sentence in the paper:
# "Behavior profiles are heuristic categories based on each
# employee's relative AI affinity, session volume, and upload
# volume within their department's configured ranges."
BEHAVIOR_PROFILE_BANDS = [
    (0.20, "Quiet_User"),
    (0.40, "Minimal_AI"),
    (0.60, "Normal"),
    (0.80, "Heavy_AI"),
    (1.01, "Power_User"),  # upper bound slightly above 1.0 to include max
]


# ============================================================
# PREPARE WEIGHTED DEPARTMENT LIST
# ============================================================

DEPARTMENT_NAMES = list(departments.keys())

DEPARTMENT_WEIGHTS = [
    departments[d]["weight"]
    for d in DEPARTMENT_NAMES
]


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def choose_department():
    """
    Select department according to weights.
    """

    return random.choices(
        population=DEPARTMENT_NAMES,
        weights=DEPARTMENT_WEIGHTS,
        k=1
    )[0]


def clipped_normal(mean, std, minimum, maximum):
    """
    Sample from normal distribution and clip.
    """

    value = np.random.normal(mean, std)

    value = max(minimum, min(maximum, value))

    return round(value, 2)


def range_std(minimum, maximum, divisor=6.0):
    """
    Scale std to the configured range instead of using a fixed
    constant, so narrow-range departments don't get heavily clipped
    to their min/max boundary. Dividing by 6 follows the standard
    three-sigma convention (mean +/- 3*std covers ~99.7% of an
    unclipped normal distribution).
    """

    return max((maximum - minimum) / divisor, 1e-6)


def random_shift():
    """
    Employee-specific work shift, weighted so most employees start
    exactly at their department's configured hours.

    Returns
    -------
    int
        -1, 0 or +1 hour
    """

    return random.choices(
        population=WORK_SHIFT_OPTIONS,
        weights=WORK_SHIFT_WEIGHTS,
        k=1
    )[0]


def employee_id(index):
    """
    EMP0001
    """

    return f"EMP{index:04d}"


def device_id(index):
    """
    DEV0001
    """

    return f"DEV{index:04d}"


def behavior_seed_for(index):
    """
    Deterministic per-employee seed derived from the global SEED.

    This lets later stages (e.g. session generation) do
    `rng = random.Random(employee["behavior_seed"] + day)` so each
    employee behaves consistently with themselves across runs, while
    still varying day to day -- without touching the global random
    state.
    """

    return SEED + index


def choose_role(profile):
    """
    Choose role from department.
    """

    return random.choice(profile["roles"])


def choose_device():
    """
    Corporate device, weighted toward laptops.
    """

    return random.choices(
        population=DEVICE_TYPES,
        weights=DEVICE_TYPE_WEIGHTS,
        k=1
    )[0]


def choose_os():
    """
    Operating system, weighted toward Windows 11.
    """

    return random.choices(
        population=OPERATING_SYSTEMS,
        weights=OPERATING_SYSTEM_WEIGHTS,
        k=1
    )[0]


def choose_seniority():
    """
    Employee seniority, weighted toward Junior/Mid.
    """

    return random.choices(
        population=SENIORITY_LEVELS,
        weights=SENIORITY_WEIGHTS,
        k=1
    )[0]


def choose_employment_type():
    """
    Employment type, weighted toward Full Time.
    """

    return random.choices(
        population=EMPLOYMENT_TYPES,
        weights=EMPLOYMENT_TYPE_WEIGHTS,
        k=1
    )[0]


def relative_position(value, cfg):
    """
    Where `value` falls within a department's configured [min, max]
    range, as a 0-1 fraction. Used so behavior scoring is relative to
    each department's own scale rather than an absolute number that
    means different things in different departments.
    """

    span = cfg["max"] - cfg["min"]

    if span <= 0:
        return 0.5

    return (value - cfg["min"]) / span


def compute_behavior_profile(ai_affinity, avg_sessions, avg_upload, profile):
    """
    Bucket an employee into a categorical behavior label using a
    composite of three signals, not ai_affinity alone.

    Two employees in the same department with identical ai_affinity
    but very different session/upload volume (e.g. 15 vs 26
    sessions/day) will land in different bands, instead of both being
    labeled identically off a single number.

    Parameters
    ----------
    ai_affinity : float
    avg_sessions : int
    avg_upload : float
    profile : dict
        The full department profile (needs ai_affinity,
        sessions_per_day, upload_kb sub-configs for range bounds).

    Returns
    -------
    str
        One of Quiet_User, Minimal_AI, Normal, Heavy_AI, Power_User
    """

    affinity_position = relative_position(ai_affinity, profile["ai_affinity"])
    sessions_position = relative_position(avg_sessions, profile["sessions_per_day"])
    upload_position = relative_position(avg_upload, profile["upload_kb"])

    composite_score = (
        affinity_position
        + sessions_position
        + upload_position
    ) / 3

    for threshold, label in BEHAVIOR_PROFILE_BANDS:

        if composite_score < threshold:
            return label

    return BEHAVIOR_PROFILE_BANDS[-1][1]


def generate_ai_affinity(profile):

    cfg = profile["ai_affinity"]

    return clipped_normal(
        mean=(cfg["min"] + cfg["max"]) / 2,
        std=range_std(cfg["min"], cfg["max"]),
        minimum=cfg["min"],
        maximum=cfg["max"]
    )


def generate_average_sessions(profile):

    cfg = profile["sessions_per_day"]

    return int(
        round(
            clipped_normal(
                mean=(cfg["min"] + cfg["max"]) / 2,
                std=range_std(cfg["min"], cfg["max"]),
                minimum=cfg["min"],
                maximum=cfg["max"]
            )
        )
    )


def generate_average_upload(profile):

    cfg = profile["upload_kb"]

    return clipped_normal(
        mean=(cfg["min"] + cfg["max"]) / 2,
        std=range_std(cfg["min"], cfg["max"]),
        minimum=cfg["min"],
        maximum=cfg["max"]
    )


def generate_vpn_probability():

    return clipped_normal(
        mean=0.85,
        std=0.08,
        minimum=0.60,
        maximum=0.99
    )


# ============================================================
# EMPLOYEE CONTAINER
# ============================================================

employees = []

logger.info("Starting employee generation...")

# ============================================================
# EMPLOYEE GENERATION LOOP
# ============================================================

for i in range(1, NUM_EMPLOYEES + 1):

    # --------------------------------------------------------
    # Department
    # --------------------------------------------------------

    department = choose_department()
    profile = departments[department]

    # --------------------------------------------------------
    # Work Hours
    # --------------------------------------------------------

    shift = random_shift()

    work_start = profile["work_hours"]["start"] + shift
    work_end = profile["work_hours"]["end"] + shift

    work_start = max(6, work_start)
    work_end = min(23, work_end)

    # --------------------------------------------------------
    # Behaviour Baselines
    # --------------------------------------------------------

    ai_affinity = generate_ai_affinity(profile)

    avg_sessions = generate_average_sessions(profile)

    avg_upload = generate_average_upload(profile)

    vpn_probability = generate_vpn_probability()

    # behavior_profile is computed from all three signals above, so
    # it must come after they're sampled.
    behavior_profile = compute_behavior_profile(
        ai_affinity,
        avg_sessions,
        avg_upload,
        profile
    )

    # --------------------------------------------------------
    # Device Information
    # --------------------------------------------------------

    emp_id = employee_id(i)

    dev_id = device_id(i)

    device_type = choose_device()

    operating_system = choose_os()

    # --------------------------------------------------------
    # Browser Behaviour
    # --------------------------------------------------------

    allowed_browsers = profile["browsers"]

    preferred_browser = random.choice(allowed_browsers)

    # --------------------------------------------------------
    # Role / Employment Information
    # --------------------------------------------------------

    role = choose_role(profile)

    seniority = choose_seniority()

    employment_type = choose_employment_type()

    # --------------------------------------------------------
    # Employee Record
    # --------------------------------------------------------

    employee = {

        # ===============================
        # Identity
        # ===============================

        "employee_id": emp_id,

        "employee_name": fake.name(),

        "department": department,

        "role": role,

        "seniority": seniority,

        "employment_type": employment_type,

        # ===============================
        # Reproducibility
        # ===============================

        # Lets later stages do random.Random(behavior_seed + day) so
        # each employee behaves consistently with themselves across
        # runs while still varying day to day.
        "behavior_seed": behavior_seed_for(i),

        # ===============================
        # Working Hours
        # ===============================

        "work_start_hour": work_start,

        "work_end_hour": work_end,

        # ===============================
        # Device
        # ===============================

        "primary_device_id": dev_id,

        "device_type": device_type,

        "operating_system": operating_system,

        # ===============================
        # Browser Behaviour
        # ===============================

        "preferred_browser": preferred_browser,

        # Store every browser this employee can realistically use.
        # The session generator will use:
        # PREFERRED_BROWSER_PROBABILITY (80%) preferred_browser
        # 1 - PREFERRED_BROWSER_PROBABILITY (20%) random browser from allowed_browsers

        "allowed_browsers": ",".join(allowed_browsers),

        # ===============================
        # Behaviour Profile
        # ===============================

        "ai_affinity": ai_affinity,

        "behavior_profile": behavior_profile,

        "avg_sessions_per_day": avg_sessions,

        "avg_upload_kb": avg_upload,

        "vpn_usage_probability": vpn_probability,
    }

    employees.append(employee)

# ============================================================
# LOG
# ============================================================

logger.info(
    f"Generated {len(employees)} employee profiles successfully."
)

# ============================================================
# CREATE DATAFRAME
# ============================================================

employees_df = pd.DataFrame(employees)

# ------------------------------------------------------------
# Remove Personally Identifiable Information (PII)
# ------------------------------------------------------------
# Employee names are only useful for debugging.
# Remove them before exporting.

if "employee_name" in employees_df.columns:
    employees_df.drop(columns=["employee_name"], inplace=True)

# ============================================================
# VALIDATION
# ============================================================

logger.info("Running validation checks...")

# -----------------------------
# Duplicate Employee IDs
# -----------------------------

duplicates = employees_df["employee_id"].duplicated().sum()

if duplicates > 0:
    raise ValueError(
        f"Duplicate employee IDs found ({duplicates})"
    )

# -----------------------------
# Duplicate Behavior Seeds
# -----------------------------

duplicate_seeds = employees_df["behavior_seed"].duplicated().sum()

if duplicate_seeds > 0:
    raise ValueError(
        f"Duplicate behavior seeds found ({duplicate_seeds})"
    )

# -----------------------------
# Missing Values
# -----------------------------

missing = employees_df.isnull().sum().sum()

if missing > 0:
    raise ValueError(
        f"Dataset contains {missing} missing values."
    )

# -----------------------------
# Working Hours Validation
# -----------------------------

invalid_hours = employees_df[
    employees_df["work_start_hour"] >= employees_df["work_end_hour"]
]

if len(invalid_hours) > 0:
    raise ValueError(
        f"{len(invalid_hours)} employees have invalid work hours."
    )

# -----------------------------
# AI Affinity Validation
# -----------------------------

invalid_affinity = employees_df[
    (employees_df["ai_affinity"] < 0) |
    (employees_df["ai_affinity"] > 1)
]

if len(invalid_affinity) > 0:
    raise ValueError(
        "Invalid AI affinity values detected."
    )

# -----------------------------
# VPN Probability Validation
# -----------------------------

invalid_vpn = employees_df[
    (employees_df["vpn_usage_probability"] < 0) |
    (employees_df["vpn_usage_probability"] > 1)
]

if len(invalid_vpn) > 0:
    raise ValueError(
        "Invalid VPN probability values detected."
    )

# -----------------------------
# Positive Behaviour Values
# -----------------------------

non_positive_sessions = employees_df[
    employees_df["avg_sessions_per_day"] <= 0
]

if len(non_positive_sessions) > 0:
    raise ValueError(
        f"{len(non_positive_sessions)} employees have non-positive avg_sessions_per_day."
    )

non_positive_upload = employees_df[
    employees_df["avg_upload_kb"] <= 0
]

if len(non_positive_upload) > 0:
    raise ValueError(
        f"{len(non_positive_upload)} employees have non-positive avg_upload_kb."
    )

logger.info("Validation completed successfully.")

# ============================================================
# SAVE EMPLOYEES CSV
# ============================================================

employee_csv = OUTPUT_DIR / "employees.csv"

employees_df.to_csv(
    employee_csv,
    index=False
)

logger.info(f"Saved employees.csv -> {employee_csv}")

# ============================================================
# DATASET STATISTICS
# ============================================================

department_distribution = (
    employees_df["department"]
    .value_counts()
    .to_dict()
)

browser_distribution = (
    employees_df["preferred_browser"]
    .value_counts()
    .to_dict()
)

seniority_distribution = (
    employees_df["seniority"]
    .value_counts()
    .to_dict()
)

employment_type_distribution = (
    employees_df["employment_type"]
    .value_counts()
    .to_dict()
)

behavior_profile_distribution = (
    employees_df["behavior_profile"]
    .value_counts()
    .to_dict()
)

operating_system_distribution = (
    employees_df["operating_system"]
    .value_counts()
    .to_dict()
)

device_type_distribution = (
    employees_df["device_type"]
    .value_counts()
    .to_dict()
)

statistics = {

    "seed": SEED,

    "employees_generated": len(employees_df),

    "departments": department_distribution,

    "browser_distribution": browser_distribution,

    "seniority_distribution": seniority_distribution,

    "employment_type_distribution": employment_type_distribution,

    "behavior_profile_distribution": behavior_profile_distribution,

    "operating_system_distribution": operating_system_distribution,

    "device_type_distribution": device_type_distribution,

    "average_ai_affinity": round(
        employees_df["ai_affinity"].mean(),
        3
    ),

    "average_sessions_per_day": round(
        employees_df["avg_sessions_per_day"].mean(),
        2
    ),

    "average_upload_kb": round(
        employees_df["avg_upload_kb"].mean(),
        2
    ),

    "average_vpn_probability": round(
        employees_df["vpn_usage_probability"].mean(),
        3
    )

}

stats_file = OUTPUT_DIR / "employee_statistics.json"

with open(stats_file, "w", encoding="utf-8") as f:
    json.dump(
        statistics,
        f,
        indent=4
    )

logger.info(f"Saved statistics -> {stats_file}")

# Log per-department breakdown explicitly for easier debugging,
# instead of just the total count.
for dept_name, dept_count in department_distribution.items():
    logger.info(f"  {dept_name} : {dept_count}")

# Log dataset-wide averages so they're visible in generation.log
# without having to open employee_statistics.json.
logger.info(f"Average AI affinity      : {statistics['average_ai_affinity']}")
logger.info(f"Average sessions/day     : {statistics['average_sessions_per_day']}")
logger.info(f"Average upload (KB)      : {statistics['average_upload_kb']}")
logger.info(f"Average VPN probability  : {statistics['average_vpn_probability']}")

# ============================================================
# CONSOLE OUTPUT
# ============================================================

print("\n" + "=" * 70)
print("EMPLOYEE GENERATION COMPLETED")
print("=" * 70)

print(f"Employees Generated : {len(employees_df)}")

print(f"CSV Saved           : {employee_csv}")

print(f"Statistics Saved    : {stats_file}")

print("\nDepartment Distribution")

print(
    employees_df["department"]
    .value_counts()
)

print("\nBrowser Distribution")

print(
    employees_df["preferred_browser"]
    .value_counts()
)

print("\nBehavior Profile Distribution")

print(
    employees_df["behavior_profile"]
    .value_counts()
)

print("\nSample Employees")

print(
    employees_df.head(10)
)

print("\nValidation Status : PASSED")

print("=" * 70)

logger.info("Employee generation completed successfully.")