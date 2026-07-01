"""
===========================================================
Violation Generator

Stage 2 - Shadow AI Violation Injection

Reads:
    outputs/employees.csv
    outputs/enterprise_sessions.csv

Configuration:
    config/scenarios.json
    config/resources.json
    config/ai_services.json
    config/network_profiles.json

Outputs:
    outputs/enterprise_sessions_enriched.csv

Purpose
-------
Inject realistic Shadow AI violation scenarios into
synthetic enterprise network sessions while preserving
normal employee behaviour.

Author:
Shadow AI Dataset Generator
===========================================================
"""

# ============================================================
# IMPORTS
# ============================================================

import json
import logging
import random
from pathlib import Path

import numpy as np
import pandas as pd



# ============================================================
# CONFIGURATION
# ============================================================

SEED = 42

random.seed(SEED)
np.random.seed(SEED)
# ============================================================
# GENERATOR CONSTANTS
# ============================================================

# Download size is generated as a multiple of upload size
DOWNLOAD_RATIO_MIN = 2.5
DOWNLOAD_RATIO_MAX = 5.5

# Tool Hopping allows slightly larger download ratios
TOOL_HOPPING_DOWNLOAD_RATIO_MAX = 6.0

# Low-and-Slow upload behaviour
LOW_AND_SLOW_NOISE_STD = 30
LOW_AND_SLOW_BASE_UPLOAD_FRACTION = 0.60

# ============================================================
# RISK SCORE CONFIGURATION
# ============================================================

RISK_SCORE_WEIGHTS = {

    "ai_affinity": 0.45,

    "behavior_profile": 0.25,

    "avg_sessions": 0.20,

    "avg_upload": 0.10

}
# ============================================================
# GENERATOR CONFIGURATION
# ============================================================

GENERATOR_CONFIG = {

    # Percentage of employees eligible for
    # Shadow AI scenario injection

    "candidate_employee_fraction": 0.08,

    # Random seed used throughout generator

    "random_seed": SEED,

    # Maximum sample assignments shown in console

    "preview_assignments": 10

}
EMPLOYEE_ATTRIBUTES = [

    "employee_id",

    "behavior_seed",

    "ai_affinity",

    "behavior_profile",

    "avg_sessions_per_day",

    "avg_upload_kb",

    "vpn_usage_probability"

]
BEHAVIOR_PROFILE_SCORE = {

    "Heavy_AI": 1.0,

    "Normal": 0.6,

    "Minimal_AI": 0.25

}


# ============================================================
# PROJECT PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

CONFIG_DIR = BASE_DIR / "config"
OUTPUT_DIR = BASE_DIR / "outputs"
LOG_DIR = BASE_DIR / "logs"

OUTPUT_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

EMPLOYEE_FILE = OUTPUT_DIR / "employees.csv"

SESSION_FILE = OUTPUT_DIR / "enterprise_sessions.csv"

OUTPUT_FILE = OUTPUT_DIR / "enterprise_sessions_enriched.csv"

GROUND_TRUTH_FILE = OUTPUT_DIR / "ground_truth.csv"

DETECTOR_VIEW_FILE = OUTPUT_DIR / "detector_view.csv"

INVESTIGATOR_VIEW_FILE = OUTPUT_DIR / "investigator_view.csv"

STATISTICS_FILE = OUTPUT_DIR / "statistics.json"
INTEGRITY_REPORT_FILE = OUTPUT_DIR / "integrity_report.json"

# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    filename=LOG_DIR / "violation_generation.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


# ============================================================
# LOAD CONFIGURATION FILES
# ============================================================

def load_json(filename):
    """
    Load a JSON configuration file.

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
            f"Configuration file not found: {path}"
        )

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_all_configs():
    """
    Load every configuration file required by the
    violation generator.

    Returns
    -------
    dict
        Dictionary containing every loaded config.
    """

    logger.info("Loading configuration files...")

    config = {

        "scenarios": load_json("scenarios.json"),

        "resources": load_json("resources.json"),

        "departments": load_json("departments.json"),

        "ai_services": load_json("ai_services.json"),

        "network_profiles": load_json("network_profiles.json")

    }

    logger.info("Configuration files loaded successfully.")

    return config
# ============================================================
# CONFIGURATION VALIDATION
# ============================================================

REQUIRED_SCENARIO_KEYS = [

    "scenario_id",

    "probability",

    "departments",

    "allowed_ai_services",

    "client_type",

    "multi_session",

    "risk"

]


# ============================================================
# CONFIGURATION VALIDATION
# ============================================================

# ============================================================
# CONFIGURATION VALIDATION
# ============================================================

def validate_configs(config):
    """
    Validate all configuration files before dataset generation.

    Checks
    ------
    • Required configuration sections exist
    • Every scenario contains required fields
    • Scenario probabilities are valid
    • Department references exist
    • AI service references exist
    • Resource references exist
    • AI services configuration is valid
    • Network profiles configuration is valid
    """

    logger.info(
        "Validating configuration files..."
    )

    # --------------------------------------------------------
    # Required Configuration Sections
    # --------------------------------------------------------

    required_sections = [

        "scenarios",

        "resources",

        "departments",

        "ai_services",

        "network_profiles"

    ]

    for section in required_sections:

        if section not in config:

            raise ValueError(

                f"Missing configuration section: {section}"

            )

    scenarios = config["scenarios"]
    resources = config["resources"]
    departments = config["departments"]
    ai_services = config["ai_services"]
    network_profiles = config["network_profiles"]

    # --------------------------------------------------------
    # Validate Scenarios
    # --------------------------------------------------------

    for scenario_name, scenario in scenarios.items():

        for field in REQUIRED_SCENARIO_KEYS:

            if field not in scenario:

                raise ValueError(

                    f"{scenario_name} missing '{field}'"

                )

        probability = scenario["probability"]

        if probability <= 0:

            raise ValueError(

                f"{scenario_name} has invalid probability ({probability})"

            )

        if probability > 1:

            raise ValueError(

                f"{scenario_name} probability cannot exceed 1"

            )

    # --------------------------------------------------------
    # Validate Total Probability
    # --------------------------------------------------------

    total_probability = sum(

        scenario["probability"]

        for scenario in scenarios.values()

    )

    if total_probability <= 0:

        raise ValueError(

            "Scenario probabilities sum to zero."

        )

    # --------------------------------------------------------
    # Validate Department References
    # --------------------------------------------------------

    for scenario_name, scenario in scenarios.items():

        for department in scenario["departments"]:

            if department not in departments:

                raise ValueError(

                    f"{scenario_name} references unknown department "

                    f"'{department}'"

                )

    # --------------------------------------------------------
    # Validate AI Service References
    # --------------------------------------------------------

    for scenario_name, scenario in scenarios.items():

        for service in scenario["allowed_ai_services"]:

            if service not in ai_services:

                raise ValueError(

                    f"{scenario_name} references unknown AI service "

                    f"'{service}'"

                )

    # --------------------------------------------------------
    # Validate Resource References
    # --------------------------------------------------------

    for scenario_name, scenario in scenarios.items():

        required_resources = scenario.get(

            "required_resource",

            []

        )

        for resource in required_resources:

            if resource not in resources:

                raise ValueError(

                    f"{scenario_name} references unknown resource "

                    f"'{resource}'"

                )

    # --------------------------------------------------------
    # Validate AI Services Configuration
    # --------------------------------------------------------

    if len(ai_services) == 0:

        raise ValueError(

            "ai_services.json is empty."

        )

    # --------------------------------------------------------
    # Validate Network Profiles Configuration
    # --------------------------------------------------------

    if "archetypes" not in network_profiles:

        raise ValueError(

            "network_profiles.json missing 'archetypes'."

        )

    logger.info(
        "Configuration validation passed."
    )

    return True

    # ============================================================
# LOAD DATASETS
# ============================================================

def load_datasets():
    """
    Load employee and enterprise session datasets.

    Returns
    -------
    tuple
        employees_df, sessions_df
    """

    logger.info("Loading datasets...")

    # --------------------------------------------------------
    # Employees
    # --------------------------------------------------------

    if not EMPLOYEE_FILE.exists():

        raise FileNotFoundError(
            f"employees.csv not found -> {EMPLOYEE_FILE}"
        )

    employees_df = pd.read_csv(EMPLOYEE_FILE)

    logger.info(
        f"Loaded employees.csv ({len(employees_df):,} rows)"
    )

    # --------------------------------------------------------
    # Enterprise Sessions
    # --------------------------------------------------------

    if not SESSION_FILE.exists():

        raise FileNotFoundError(
            f"enterprise_sessions.csv not found -> {SESSION_FILE}"
        )

    sessions_df = pd.read_csv(SESSION_FILE)

    logger.info(
        f"Loaded enterprise_sessions.csv ({len(sessions_df):,} rows)"
    )

    return employees_df, sessions_df

# ============================================================
# DATASET VALIDATION
# ============================================================

REQUIRED_EMPLOYEE_COLUMNS = [

    "employee_id",

    "department",

    "behavior_seed",

    "ai_affinity",

    "behavior_profile",

    "avg_sessions_per_day",

    "avg_upload_kb",

    "vpn_usage_probability"

]

REQUIRED_SESSION_COLUMNS = [

    "session_id",

    "employee_id",

    "department",

    "timestamp",

    "session_type",

    "client_type",

    "ja4_archetype",

    "tls_version",

    "destination_domain",

    "ai_service",

    "upload_kb",

    "download_kb"

]


def validate_datasets(employees_df, sessions_df):
    """
    Validate loaded datasets before modification.
    """

    logger.info("Validating datasets...")

    # --------------------------------------------------------
    # Employee Columns
    # --------------------------------------------------------

    for column in REQUIRED_EMPLOYEE_COLUMNS:

        if column not in employees_df.columns:

            raise ValueError(
                f"employees.csv missing column '{column}'"
            )

    # --------------------------------------------------------
    # Session Columns
    # --------------------------------------------------------

    for column in REQUIRED_SESSION_COLUMNS:

        if column not in sessions_df.columns:

            raise ValueError(
                f"enterprise_sessions.csv missing column '{column}'"
            )

    # --------------------------------------------------------
    # Duplicate Session IDs
    # --------------------------------------------------------

    duplicate_sessions = (
        sessions_df["session_id"]
        .duplicated()
        .sum()
    )

    if duplicate_sessions > 0:

        raise ValueError(
            f"{duplicate_sessions} duplicate session IDs found."
        )

    # --------------------------------------------------------
    # Duplicate Employee IDs
    # --------------------------------------------------------

    duplicate_employees = (
        employees_df["employee_id"]
        .duplicated()
        .sum()
    )

    if duplicate_employees > 0:

        raise ValueError(
            f"{duplicate_employees} duplicate employee IDs found."
        )

    # --------------------------------------------------------
    # Missing Employee References
    # --------------------------------------------------------

    unknown_employees = (
        ~sessions_df["employee_id"]
        .isin(employees_df["employee_id"])
    ).sum()

    if unknown_employees > 0:

        raise ValueError(
            f"{unknown_employees} sessions reference unknown employees."
        )

    logger.info("Dataset validation passed.")

    # ============================================================
# INITIALIZE VIOLATION COLUMNS
# ============================================================

VIOLATION_COLUMNS = {

    "resource_accessed": None,

    "resource_sensitivity": None,

    "minutes_since_resource": -1,

    "scenario_id": None,

    "scenario_name": None,

    "risk": None,

    "trigger_reason": None,

    "is_violation": False

}


def initialize_columns(sessions_df):
    """
    Add violation-related columns if they do not already exist.
    """

    logger.info("Initializing violation columns...")

    for column, default in VIOLATION_COLUMNS.items():

        if column not in sessions_df.columns:

            sessions_df[column] = default

    logger.info("Violation columns initialized.")

    return sessions_df

# ============================================================
# NORMALIZE SESSION TYPES
# ============================================================

def normalize_session_types(sessions_df):
    """
    Existing dataset contains

        normal
        ai

    Convert

        ai

    into

        ai_normal

    Shadow AI violations will later become

        shadow_ai_violation
    """

    logger.info("Normalizing session types...")

    sessions_df["session_type"] = (

        sessions_df["session_type"]

        .replace(
            {
                "ai": "ai_normal"
            }
        )

    )
    VALID_SESSION_TYPES = {

        "normal",

        "ai_normal"

    }

    invalid = (
            set(sessions_df["session_type"])
            - VALID_SESSION_TYPES
    )

    if invalid:
        raise ValueError(
            f"Invalid session types found: {invalid}"
        )

    logger.info("Session types normalized.")

    return sessions_df





# ============================================================
# MERGE EMPLOYEE ATTRIBUTES
# ============================================================




def merge_employee_attributes(
        employees_df,
        sessions_df
):
    """
    Merge employee behavioural attributes into every
    enterprise session.

    This allows the violation engine to make decisions
    based on employee behaviour instead of random chance.
    """

    logger.info("Merging employee attributes...")

    merged_df = sessions_df.merge(

        employees_df[EMPLOYEE_ATTRIBUTES],

        on="employee_id",

        how="left"

    )

    missing = merged_df["behavior_seed"].isna().sum()

    if missing > 0:

        raise ValueError(

            f"{missing} merged rows missing employee behaviour."

        )

    logger.info("Employee merge completed.")

    return merged_df

# ============================================================
# EMPLOYEE RISK SCORE
# ============================================================




def compute_employee_risk_score(df):
    """
    Compute behavioural likelihood of Shadow AI usage.

    Higher score

        →

    Higher probability of becoming a violation candidate.
    """

    logger.info("Computing employee risk scores...")


    upload_score = (
            df["avg_upload_kb"]
            /
            df["avg_upload_kb"].max()
    )

    session_score = (
            df["avg_sessions_per_day"]
            /
            df["avg_sessions_per_day"].max()
    )

    unknown_profiles = (
            set(df["behavior_profile"])
            - set(BEHAVIOR_PROFILE_SCORE)
    )

    if unknown_profiles:
        raise ValueError(
            f"Unknown behavior profiles found: {unknown_profiles}"
        )

    behaviour_score = df["behavior_profile"].map(
        BEHAVIOR_PROFILE_SCORE
    )

    df["shadow_ai_propensity_score"] = (
            RISK_SCORE_WEIGHTS["ai_affinity"] * df["ai_affinity"]
            +
            RISK_SCORE_WEIGHTS["behavior_profile"] * behaviour_score
            +
            RISK_SCORE_WEIGHTS["avg_sessions"] * session_score
            +
            RISK_SCORE_WEIGHTS["avg_upload"] * upload_score
    )

    logger.info("Employee risk scores computed.")
    return df
# ============================================================
# CANDIDATE EMPLOYEE SELECTION
# ============================================================

def select_candidate_employees(
        master_df,
        employee_fraction=None
):
    """
    Select employees likely to participate in Shadow AI
    scenarios using weighted sampling.

    Employees with a higher Shadow AI propensity score
    have a greater probability of being selected.
    """

    if employee_fraction is None:
        employee_fraction = GENERATOR_CONFIG[
            "candidate_employee_fraction"
        ]

    logger.info("Selecting candidate employees...")

    # --------------------------------------------------------
    # Unique Employee Table
    # --------------------------------------------------------

    # --------------------------------------------------------
    # Unique Employee Table
    # --------------------------------------------------------

    employee_table = (

        master_df[
            [
                "employee_id",
                "shadow_ai_propensity_score"
            ]
        ]

        .drop_duplicates()

        .reset_index(drop=True)

    )

    # --------------------------------------------------------
    # Normalize Weights
    # --------------------------------------------------------

    weights = (

            employee_table["shadow_ai_propensity_score"]

            /

            employee_table["shadow_ai_propensity_score"].sum()

    )

    number_to_select = max(

        1,

        int(

            len(employee_table)

            *

            employee_fraction

        )

    )

    rng = np.random.default_rng(
        GENERATOR_CONFIG["random_seed"]
    )

    selected = rng.choice(
        employee_table["employee_id"],
        size=number_to_select,
        replace=False,
        p=weights
    )

    logger.info(

        f"{number_to_select} employees selected."

    )

    return list(selected)

# ============================================================
# CANDIDATE SESSION POOL
# ============================================================

def build_candidate_pool(
        master_df,
        selected_employees
):
    """
    Return AI sessions belonging to selected employees.

    These sessions are eligible for violation injection.
    """

    logger.info("Building candidate session pool...")

    candidate_df = master_df[

        (

            master_df["employee_id"]

            .isin(selected_employees)

        )

        &

        (

                master_df["session_type"]

                ==

                "ai_normal"

        )

        ].copy()

    logger.info(

        f"{len(candidate_df):,} candidate AI sessions identified."

    )
    candidate_df = candidate_df.sort_values(

        "timestamp"

    ).reset_index(drop=True)
    return candidate_df

# ============================================================
# SCENARIO ASSIGNMENT ENGINE
# ============================================================

def assign_scenarios_to_employees(
        selected_employees,
        config,
        master_df
):
    """
    Assign exactly one Shadow AI scenario to each selected employee.

    Employees are only assigned scenarios that are compatible
    with their department.

    Scenario probabilities are taken directly from scenarios.json.

    Returns
    -------
    dict

        {
            employee_id : scenario_name
        }
    """

    logger.info("Assigning scenarios to employees...")

    scenarios = config["scenarios"]

    employee_scenario_map = {}

    # --------------------------------------------------------
    # Build Employee Department Lookup
    # --------------------------------------------------------

    employee_department = (

        master_df

        [["employee_id", "department"]]

        .drop_duplicates()

        .set_index("employee_id")

        ["department"]

        .to_dict()

    )

    # --------------------------------------------------------
    # Assign One Scenario Per Employee
    # --------------------------------------------------------

    for employee in selected_employees:

        department = employee_department[employee]

        valid_scenarios = []

        probabilities = []

        # --------------------------------------------

        # Find department-compatible scenarios

        # --------------------------------------------

        for scenario_name, scenario in scenarios.items():

            if department in scenario["departments"]:

                valid_scenarios.append(

                    scenario_name

                )

                probabilities.append(

                    scenario["probability"]

                )

        if len(valid_scenarios) == 0:

            logger.warning(

                f"No scenario available for {employee}"

            )

            continue

        # --------------------------------------------

        # Normalize probabilities

        # --------------------------------------------

        probabilities = np.array(

            probabilities,

            dtype=float

        )

        probabilities = (

                probabilities

                /

                probabilities.sum()

        )

        # --------------------------------------------

        # Deterministic Randomness

        # --------------------------------------------

        employee_seed = (

            master_df.loc[

                master_df["employee_id"]

                == employee,

                "behavior_seed"

            ]

            .iloc[0]

        )

        rng = np.random.default_rng(

            employee_seed

        )

        selected_scenario = rng.choice(

            valid_scenarios,

            p=probabilities

        )

        scenario_config = scenarios[selected_scenario]

        employee_scenario_map[employee] = {
            "scenario_id": scenario_config["scenario_id"],
            "scenario_name": selected_scenario,
            "risk": scenario_config["risk"],
            "config": scenario_config,
            "department": department,
            "behavior_seed": employee_seed
        }

    logger.info(

        f"Assigned scenarios to {len(employee_scenario_map)} employees."

    )

    return employee_scenario_map

# ============================================================
# MODULE 3B
# SESSION SELECTION CONTROLLER
# ============================================================

def select_violation_sessions(
        candidate_sessions_df,
        employee_scenario_map
):
    """
    Module 3B

    Select which enterprise AI sessions will later become
    Shadow AI violations.

    This function DOES NOT modify any data.

    It only returns the session IDs selected for each employee.

    Returns
    -------
    dict

        {

            employee_id:

                [

                    session_id1,
                    session_id2,
                    ...

                ]

        }

    """

    logger.info(
        "Starting Module 3B - Session Selection..."
    )

    violation_plan = {}

    # --------------------------------------------------------
    # Iterate over every selected employee
    # --------------------------------------------------------

    for employee_id, scenario_info in employee_scenario_map.items():

        employee_sessions = candidate_sessions_df[

            candidate_sessions_df["employee_id"]

            == employee_id

            ].copy()

        if employee_sessions.empty:

            logger.warning(

                f"{employee_id} has no candidate AI sessions."

            )

            continue



        multi_session = scenario_info["config"]["multi_session"]

        # ----------------------------------------------------
        # Dispatch
        # ----------------------------------------------------

        if multi_session:

            session_ids = select_multi_sessions(

                employee_sessions,

                scenario_info

            )

        else:

            session_ids = select_single_session(

                employee_sessions,

                scenario_info

            )

        # ----------------------------------------------------
        # ----------------------------------------------------
        # Build Violation Plan
        # ----------------------------------------------------

        scenario_config = scenario_info["config"]

        violation_plan[employee_id] = {

            "employee_id": employee_id,

            "department": scenario_info["department"],

            "scenario_id": scenario_info["config"]["scenario_id"],

            "scenario_name": scenario_info["scenario_name"],

            "risk": scenario_info["config"]["risk"],

            "behavior_seed": scenario_info["behavior_seed"],

            "config": scenario_info["config"],

            "session_ids": session_ids,

            "resource_accessed": None,

            "resource_sensitivity": None,

            "trigger_reason": None

        }

    logger.info(
        "Module 3B Part A completed."
    )

    return violation_plan
# ================================================
# FILTER ELIGIBLE SESSIONS
# ============================================================

# ============================================================
# FILTER ELIGIBLE SESSIONS
# ============================================================

def filter_candidate_sessions(
        employee_sessions,
        scenario_info
):
    """
    Return only sessions that satisfy the scenario
    constraints.

    If no sessions satisfy the constraints, return the
    employee's original AI sessions.
    """

    sessions = employee_sessions.copy()

    # --------------------------------------------------------
    # Allowed Client Types
    # --------------------------------------------------------

    allowed_clients = scenario_info["config"]["client_type"]

    sessions = sessions[
        sessions["client_type"].isin(allowed_clients)
    ]

    # --------------------------------------------------------
    # Allowed AI Services
    # --------------------------------------------------------

    allowed_services = scenario_info["config"]["allowed_ai_services"]

    sessions = sessions[
        sessions["ai_service"].isin(allowed_services)
    ]

    # --------------------------------------------------------
    # Fallback
    # --------------------------------------------------------

    if sessions.empty:

        logger.warning(

            "No eligible sessions after filtering. "
            "Using original candidate sessions."

        )

        sessions = employee_sessions.copy()

    return sessions.reset_index(drop=True)
# ============================================================
# SINGLE SESSION SELECTION
# ============================================================

def select_single_session(
        employee_sessions,
        scenario_info
):
    """
    Select one eligible session using deterministic
    randomness.

    Since the dataset is synthetic, all candidate sessions
    are initially benign.

    This function simply chooses which session will later
    be transformed into a violation.
    """

    eligible = filter_candidate_sessions(
        employee_sessions,
        scenario_info
    )

    if eligible.empty:

        logger.warning(

            "No eligible sessions found. Falling back to all AI sessions."

        )

        eligible = employee_sessions.copy()

    rng = np.random.default_rng(

        scenario_info["behavior_seed"]

    )

    selected = eligible.sample(

        n=1,

        random_state=int(

            rng.integers(0, 1_000_000)

        )

    )

    return selected["session_id"].tolist()

# ============================================================
# MULTI SESSION SELECTION
# ============================================================

def select_multi_sessions(
        employee_sessions,
        scenario_info
):
    """
    Dispatch multi-session scenarios.
    """

    scenario = scenario_info["config"]["scenario_id"]

    if scenario == "SCN006":

        return select_low_and_slow_sessions(
            employee_sessions,
            scenario_info
        )

    elif scenario == "SCN008":

        return select_tool_hopping_sessions(
            employee_sessions,
            scenario_info
        )

    raise ValueError(
        f"{scenario} is not a multi-session scenario."
    )

# ============================================================
# LOW-AND-SLOW SESSION SELECTION
# ============================================================

def select_low_and_slow_sessions(
        employee_sessions,
        scenario_info
):
    """
    Select multiple sessions for the Low-and-Slow
    Exfiltration scenario.
    """

    config = scenario_info["config"]

    sessions = filter_candidate_sessions(
        employee_sessions,
        scenario_info
    )

    if sessions.empty:

        logger.warning(
            "No eligible sessions after filtering. "
            "Falling back to employee sessions."
        )

        sessions = employee_sessions.copy()

    sessions["timestamp"] = pd.to_datetime(
        sessions["timestamp"]
    )

    sessions = sessions.sort_values(
        "timestamp"
    ).reset_index(drop=True)

    if sessions.empty:
        return []

    # --------------------------------------------------------
    # Scenario Parameters
    # --------------------------------------------------------

    session_cfg = config["session_count"]

    minimum = session_cfg["min"]
    maximum = session_cfg["max"]

    rng = np.random.default_rng(
        scenario_info["behavior_seed"]
    )

    required_sessions = int(
        rng.integers(
            minimum,
            maximum + 1
        )
    )

    required_sessions = min(
        required_sessions,
        len(sessions)
    )

    spacing_cfg = config["session_spacing_minutes"]

    min_spacing = spacing_cfg["min"]
    max_spacing = spacing_cfg["max"]
    # --------------------------------------------------------
    # Pick starting session
    # --------------------------------------------------------

    start_index = int(
        rng.integers(
            0,
            len(sessions)
        )
    )

    selected_indices = [start_index]

    current_time = sessions.loc[
        start_index,
        "timestamp"
    ]

    # --------------------------------------------------------
    # Walk forward through timeline
    # --------------------------------------------------------

    while len(selected_indices) < required_sessions:

        candidates = []

        for idx in range(start_index + 1, len(sessions)):

            delta = (
                            sessions.loc[idx, "timestamp"]
                            - current_time
                    ).total_seconds() / 60

            if min_spacing <= delta <= max_spacing:

                candidates.append(idx)

        if not candidates:
            break

        next_index = int(
            rng.choice(candidates)
        )

        selected_indices.append(next_index)

        current_time = sessions.loc[
            next_index,
            "timestamp"
        ]

        start_index = next_index

    # --------------------------------------------------------
    # Fallback
    # --------------------------------------------------------

    if len(selected_indices) < required_sessions:

        remaining = [

            i

            for i in range(len(sessions))

            if i not in selected_indices

        ]

        remaining.sort()

        needed = required_sessions - len(selected_indices)

        selected_indices.extend(
            remaining[:needed]
        )

    # --------------------------------------------------------
    # Remove duplicates
    # --------------------------------------------------------

    selected_indices = sorted(
        list(
            set(selected_indices)
        )
    )

    return sessions.iloc[
        selected_indices
    ]["session_id"].tolist()
# ============================================================
# SHADOW TOOL HOPPING SESSION SELECTION
# ============================================================

def select_tool_hopping_sessions(
        employee_sessions,
        scenario_info
):
    """
    Select sessions for the Shadow Tool Hopping scenario.

    Requirements
    ------------
    • Different AI services whenever possible.
    • Chronological order.
    • Deterministic randomness.
    """

    config = scenario_info["config"]

    sessions = filter_candidate_sessions(
        employee_sessions,
        scenario_info
    )

    sessions["timestamp"] = pd.to_datetime(
        sessions["timestamp"]
    )

    sessions = sessions.sort_values(
        "timestamp"
    ).reset_index(drop=True)

    if sessions.empty:
        return []

    rng = np.random.default_rng(
        scenario_info["behavior_seed"]
    )

    session_cfg = config["session_count"]

    required = int(
        rng.integers(
            session_cfg["min"],
            session_cfg["max"] + 1
        )
    )

    required = min(
        required,
        len(sessions)
    )

    distinct_required = config.get(
        "distinct_services_required",
        False
    )

    selected = []
    used_services = set()

    # --------------------------------------------------------
    # Deterministic Shuffle
    # --------------------------------------------------------

    shuffled_indices = rng.permutation(len(sessions))

    for idx in shuffled_indices:

        row = sessions.iloc[idx]

        service = row["ai_service"]

        if distinct_required:

            if service in used_services:
                continue

            used_services.add(service)

        selected.append(
            row["session_id"]
        )

        if len(selected) >= required:
            break

    # --------------------------------------------------------
    # Fallback
    # --------------------------------------------------------

    if len(selected) < required:

        remaining = sessions[
            ~sessions["session_id"].isin(selected)
        ]

        needed = required - len(selected)

        selected.extend(
            remaining.head(needed)["session_id"].tolist()
        )

    return selected

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def get_scenario_config(plan):
    """
    Return the scenario configuration associated with a
    violation plan.
    """

    return plan["config"]


def get_rng(plan):
    """
    Return a deterministic random generator for the employee.
    """

    return np.random.default_rng(
        plan["behavior_seed"]
    )


def choose_resource(
        plan,
        resources,
        rng
):
    """
    Choose one resource defined by the scenario.
    """

    config = get_scenario_config(plan)

    resource_list = config["required_resource"]

    if not resource_list:
        return None, None

    resource_name = rng.choice(resource_list)

    sensitivity = resources[
        resource_name
    ]["sensitivity"]

    return resource_name, sensitivity


def choose_ai_service(
        plan,
        ai_services,
        rng
):
    """
    Choose one AI service allowed by the scenario.
    """

    config = get_scenario_config(plan)

    service = rng.choice(
        config["allowed_ai_services"]
    )

    return (
        service,
        ai_services[service]["domain"]
    )

# ============================================================
# DOWNLOAD SIZE HELPER
# ============================================================

def generate_download_size(
        upload_kb,
        rng,
        ratio_min=DOWNLOAD_RATIO_MIN,
        ratio_max=DOWNLOAD_RATIO_MAX
):
    """
    Generate a realistic download size based on the
    uploaded data volume.
    """

    ratio = rng.uniform(
        ratio_min,
        ratio_max
    )

    return round(
        upload_kb * ratio,
        2
    )

# ============================================================
# GENERIC SINGLE-SESSION INJECTION
# ============================================================

# ============================================================
# GENERIC SINGLE-SESSION UPDATES
# ============================================================

def apply_common_updates(
        session,
        plan,
        resources,
        ai_services,
        network_profiles,
        rng=None
):
    """
    Apply updates shared by every Shadow AI violation.

    This includes:

    • Resource selection
    • AI service selection
    • Upload/download generation
    • Traffic shaping
    • VPN behaviour
    • Network consistency
    • Investigator metadata
    """

    session = session.copy()

    config = plan["config"]

    if rng is None:

        rng = get_rng(plan)

    # --------------------------------------------------------
    # Resource
    # --------------------------------------------------------

    resource, sensitivity = choose_resource(
        plan,
        resources,
        rng
    )

    session["resource_accessed"] = resource
    session["resource_sensitivity"] = sensitivity

    plan["resource_accessed"] = resource
    plan["resource_sensitivity"] = sensitivity

    # --------------------------------------------------------
    # AI Service
    # --------------------------------------------------------

    service, domain = choose_ai_service(
        plan,
        ai_services,
        rng
    )

    session["ai_service"] = service
    session["destination_domain"] = domain

    # --------------------------------------------------------
    # Upload Size
    # --------------------------------------------------------

    upload_cfg = config.get(
        "upload_kb"
    )

    if upload_cfg:

        session["upload_kb"] = round(

            rng.uniform(

                upload_cfg["min"],

                upload_cfg["max"]

            ),

            2

        )

    # --------------------------------------------------------
    # Download Size
    # --------------------------------------------------------

    upload = session["upload_kb"]

    session["download_kb"] = generate_download_size(
        upload,
        rng
    )

    # --------------------------------------------------------
    # Traffic Shape
    # --------------------------------------------------------

    session = update_traffic_characteristics(
        session,
        rng
    )

    # --------------------------------------------------------
    # VPN
    # --------------------------------------------------------

    if config.get(
            "force_vpn",
            False
    ):

        session["vpn_used"] = True

    # --------------------------------------------------------
    # Network Consistency
    # --------------------------------------------------------

    session = enforce_network_consistency(

        session,

        network_profiles,

        rng

    )

    # --------------------------------------------------------
    # Investigator Metadata
    # --------------------------------------------------------

    session = apply_metadata(

        session,

        plan

    )

    return session



# ============================================================
# APPLY METADATA
# ============================================================

def apply_metadata(
        session,
        plan
):
    """
    Apply metadata used by investigators and
    ground-truth generation.
    """

    config = plan["config"]

    trigger_map = {

        "SCN001": "Large source code uploaded to an external AI service.",

        "SCN002": "Sensitive PII uploaded to an external AI service.",

        "SCN003": "Financial documents shared with an external AI service.",

        "SCN004": "Credentials or API keys exposed to an external AI service.",

        "SCN005": "Large internal content pasted into an AI assistant.",

        "SCN006": "Repeated small uploads distributed across multiple AI sessions.",

        "SCN007": "High-volume sensitive resource harvesting before resignation.",

        "SCN008": "Same resource uploaded across multiple AI services.",

        "SCN009": "Unsanctioned personal or anonymized AI access detected."

    }

    session["session_type"] = "shadow_ai_violation"

    session["scenario_id"] = config["scenario_id"]

    session["scenario_name"] = plan["scenario_name"]

    session["risk"] = config["risk"]

    session["is_violation"] = True

    session["trigger_reason"] = trigger_map.get(

        config["scenario_id"],

        "Shadow AI activity."

    )

    return session

# ============================================================
# NETWORK CONSISTENCY
# ============================================================

def enforce_network_consistency(
        session,
        network_profiles,
        rng
):
    """
    Ensure browser, client type, JA4 archetype and TLS
    version remain internally consistent.
    """

    client_type = session["client_type"]

    archetypes = network_profiles["archetypes"]

    # --------------------------------------------------------
    # Browser Client
    # --------------------------------------------------------

    if client_type == "Browser":

        browser = session.get("browser_used")

        if browser is None:
            return session
        archetype = f"Browser_{browser}"

        if archetype in archetypes:

            session["ja4_archetype"] = archetype

            tls_versions = archetypes[
                archetype
            ]["tls_versions"]

            tls = rng.choice(
                list(tls_versions.keys()),
                p=list(tls_versions.values())
            )

            session["tls_version"] = tls

    # --------------------------------------------------------
    # SDK Client
    # --------------------------------------------------------

    elif client_type == "SDK":

        sdk_choices = [

            key

            for key in archetypes

            if key.startswith("SDK_")

        ]

        archetype = rng.choice(
            sdk_choices
        )

        session["ja4_archetype"] = archetype

        tls_versions = archetypes[
            archetype
        ]["tls_versions"]

        tls = rng.choice(

            list(tls_versions.keys()),

            p=list(tls_versions.values())

        )

        session["tls_version"] = tls

    return session

# ============================================================
# TRAFFIC SHAPE HELPER
# ============================================================

def update_traffic_characteristics(
        session,
        rng
):
    """
    Adjust traffic characteristics to remain
    consistent with the injected upload volume.
    """

    upload = session["upload_kb"]

    # ------------------------------------------
    # Session Duration
    # ------------------------------------------

    duration = max(
        30,
        int(
            upload / 40
            +
            rng.normal(0, 20)
        )
    )

    session["session_duration_sec"] = duration

    # ------------------------------------------
    # HTTP Requests
    # ------------------------------------------

    requests = max(
        5,
        int(
            upload / 300
            +
            rng.normal(0, 4)
        )
    )

    session["requests"] = requests

    # ------------------------------------------
    # DNS Queries
    # ------------------------------------------

    dns = max(
        1,
        int(
            requests / 8
            +
            rng.normal(0, 1)
        )
    )

    session["dns_queries"] = dns

    return session
# ============================================================
# SINGLE SESSION INJECTOR
# ============================================================

def inject_single_session(
        sessions_df,
        employee_id,
        plan,
        resources,
        ai_services,
        network_profiles
):
    """
    Inject a violation into one selected session.

    Parameters
    ----------
    sessions_df : DataFrame
    employee_id : str
    plan : dict
    resources : dict
    ai_services : dict
    network_profiles : dict

    Returns
    -------
    DataFrame
    """

    sessions = sessions_df.copy()

    session_ids = plan["session_ids"]

    if len(session_ids) != 1:

        raise ValueError(
            f"{employee_id} expected exactly one session "
            f"but received {len(session_ids)}."
        )

    session_id = session_ids[0]

    mask = sessions["session_id"] == session_id

    if mask.sum() != 1:

        raise ValueError(
            f"Session {session_id} not found."
        )

    row = sessions.loc[
        mask
    ].iloc[0]

    # --------------------------------------------------------
    # Apply common modifications
    # --------------------------------------------------------
    rng = get_rng(plan)
    modified = apply_common_updates(
        row,
        plan,
        resources,
        ai_services,
        network_profiles,
        rng
    )


    # --------------------------------------------------------
    # Write back to dataframe
    # --------------------------------------------------------

    sessions.loc[
        mask,
        modified.index
    ] = modified.values

    logger.debug(
        f"{employee_id} -> "
        f"{plan['scenario_name']} injected "
        f"into {session_id}"
    )

    return sessions
# ============================================================
# MULTI SESSION INJECTOR
# ============================================================

def inject_multi_session(
        sessions_df,
        employee_id,
        plan,
        resources,
        ai_services,
        network_profiles
):
    """
    Inject violations into multi-session scenarios.

    Currently supported:
        SCN006 - Low-and-Slow Exfiltration
        SCN008 - Shadow Tool Hopping
    """

    scenario_id = plan["config"]["scenario_id"]

    if scenario_id == "SCN006":

        return inject_low_and_slow(
            sessions_df,
            employee_id,
            plan,
            resources,
            ai_services,
            network_profiles
        )

    elif scenario_id == "SCN008":

        return inject_tool_hopping(
            sessions_df,
            employee_id,
            plan,
            resources,
            ai_services,
            network_profiles
        )

    raise ValueError(
        f"Unsupported multi-session scenario: {scenario_id}"
    )

# ============================================================
# LOW-AND-SLOW INJECTOR
# ============================================================

def inject_low_and_slow(
        sessions_df,
        employee_id,
        plan,
        resources,
        ai_services,
        network_profiles
):
    """
    Inject a Low-and-Slow exfiltration attack.

    Characteristics
    ----------------
    • Multiple sessions
    • Small uploads per session
    • Total upload becomes significant
    • Gradually increasing upload trend
    """

    sessions = sessions_df.copy()

    rng = get_rng(plan)

    config = plan["config"]

    upload_cfg = config["upload_kb_per_session"]

    session_ids = plan["session_ids"]

    total_sessions = len(session_ids)

    # --------------------------------------------------------
    # Create gradual upload trend
    # --------------------------------------------------------

    base_upload = rng.uniform(
        upload_cfg["min"],
        upload_cfg["max"] * LOW_AND_SLOW_BASE_UPLOAD_FRACTION
    )

    increment = (
                        upload_cfg["max"] - base_upload
                ) / max(total_sessions, 1)

    # --------------------------------------------------------
    # Modify each selected session
    # --------------------------------------------------------

    for index, session_id in enumerate(session_ids):

        mask = sessions["session_id"] == session_id

        if mask.sum() != 1:
            raise ValueError(
                f"Session {session_id} not found."
            )

        row = sessions.loc[mask].iloc[0]

        modified = apply_common_updates(
            row,
            plan,
            resources,
            ai_services,
            network_profiles,
            rng
        )




        # ----------------------------------------------------
        # Upload Behaviour
        # ----------------------------------------------------

        upload = (
                base_upload
                + increment * index
                + rng.normal(
                      0,
                     LOW_AND_SLOW_NOISE_STD
            )
        )

        upload = max(
            upload_cfg["min"],
            min(
                upload,
                upload_cfg["max"]
            )
        )

        modified["upload_kb"] = round(
            upload,
            2
        )

        # ----------------------------------------------------
        # Download
        # ----------------------------------------------------

        modified["download_kb"] = generate_download_size(
            upload,
            rng
        )
        modified = update_traffic_characteristics(
            modified,
            rng
        )
        # ----------------------------------------------------
        # Save back
        # ----------------------------------------------------

        sessions.loc[
            mask,
            modified.index
        ] = modified.values

    return sessions

# ============================================================
# SHADOW TOOL HOPPING INJECTOR
# ============================================================

def inject_tool_hopping(
        sessions_df,
        employee_id,
        plan,
        resources,
        ai_services,
        network_profiles
):
    """
    Inject the Shadow Tool Hopping scenario.

    Characteristics
    ----------------
    • Same resource uploaded repeatedly
    • Different AI service for each session
    • Consistent metadata
    """

    sessions = sessions_df.copy()

    rng = get_rng(plan)

    config = plan["config"]

    upload_cfg = config["upload_kb_per_session"]

    session_ids = plan["session_ids"]

    # --------------------------------------------------------
    # Choose ONE resource for every session
    # --------------------------------------------------------

    resource, sensitivity = choose_resource(
        plan,
        resources,
        rng
    )

    allowed_services = config["allowed_ai_services"].copy()

    rng.shuffle(allowed_services)

    for i, session_id in enumerate(session_ids):

        mask = sessions["session_id"] == session_id

        if mask.sum() != 1:
            raise ValueError(
                f"Session {session_id} not found."
            )

        row = sessions.loc[mask].iloc[0]

        modified = apply_common_updates(
            row,
            plan,
            resources,
            ai_services,
            network_profiles,
            rng
        )

        # --------------------------------------------
        # Override resource
        # --------------------------------------------

        modified["resource_accessed"] = resource
        modified["resource_sensitivity"] = sensitivity

        # --------------------------------------------
        # Force different AI services
        # --------------------------------------------

        if i < len(allowed_services):
            service = allowed_services[i]
        else:
            service = rng.choice(allowed_services)

        modified["ai_service"] = service
        modified["destination_domain"] = (
            ai_services[service]["domain"]
        )

        # --------------------------------------------
        # Upload
        # --------------------------------------------

        upload = rng.uniform(
            upload_cfg["min"],
            upload_cfg["max"]
        )

        modified["upload_kb"] = round(upload, 2)

        modified["download_kb"] = generate_download_size(
            upload,
            rng,
            ratio_max=TOOL_HOPPING_DOWNLOAD_RATIO_MAX
        )
        modified = update_traffic_characteristics(
            modified,
            rng
        )



        sessions.loc[
            mask,
            modified.index
        ] = modified.values

    return sessions

# ============================================================
# MODULE 3C CONTROLLER
# ============================================================

def inject_violations(
        sessions_df,
        violation_plan,
        resources,
        ai_services,
        network_profiles
):
    """
    Apply all planned violations.
    """

    logger.info(
        "Starting Module 3C - Violation Injection..."
    )

    sessions = sessions_df.copy()

    total_modified = 0

    for employee_id, plan in violation_plan.items():

        if plan["config"]["multi_session"]:

            sessions = inject_multi_session(
                sessions,
                employee_id,
                plan,
                resources,
                ai_services,
                network_profiles
            )

        else:

            sessions = inject_single_session(
                sessions,
                employee_id,
                plan,
                resources,
                ai_services,
                network_profiles
            )

        total_modified += len(
            plan["session_ids"]
        )

    logger.info(
        f"Injected {total_modified} violation sessions."
    )
    # --------------------------------------------------------
# Injection Summary
# --------------------------------------------------------

    logger.info(
    "Module 3C Completed."
    )

    logger.info(
    f"Employees Modified : {len(violation_plan)}"
    )

    logger.info(
    f"Violation Sessions : {total_modified}"
    )

    return sessions

# ============================================================
# MODULE 4A
# METADATA VALIDATION
# ============================================================

def validate_metadata(
        sessions_df
):
    """
    Validate all violation metadata generated during
    Module 3C.

    Every violation session must contain complete
    investigator metadata.

    Raises
    ------
    ValueError
        If any required metadata is missing.
    """

    logger.info(
        "Validating violation metadata..."
    )

    # --------------------------------------------------------
    # Extract only violation sessions
    # --------------------------------------------------------

    violations = sessions_df[
        sessions_df["is_violation"]
    ].copy()

    if violations.empty:

        raise ValueError(
            "No violation sessions found."
        )

    # --------------------------------------------------------
    # Required Metadata
    # --------------------------------------------------------

    metadata_columns = [

        "scenario_id",

        "scenario_name",

        "risk",

        "trigger_reason"

    ]

    for column in metadata_columns:

        missing = violations[column].isna().sum()

        if missing > 0:

            raise ValueError(

                f"{missing} violation sessions "

                f"have missing '{column}'."

            )

    # --------------------------------------------------------
    # Resource Metadata
    # Only scenarios requiring enterprise resources
    # should contain these fields.
    # --------------------------------------------------------

    resource_sessions = violations[

        violations["scenario_id"]

        !=

        "SCN009"

        ]

    for column in [

        "resource_accessed",

        "resource_sensitivity"

    ]:

        missing = resource_sessions[column].isna().sum()

        if missing > 0:

            raise ValueError(

                f"{missing} violation sessions "

                f"have missing '{column}'."

            )

    # --------------------------------------------------------
    # Session Type
    # --------------------------------------------------------

    invalid = violations[

        violations["session_type"]

        !=

        "shadow_ai_violation"

        ]

    if not invalid.empty:

        raise ValueError(

            f"{len(invalid)} violation sessions "

            "have an incorrect session_type."

        )

    # --------------------------------------------------------
    # is_violation Flag
    # --------------------------------------------------------

    invalid = violations[

        violations["is_violation"]

        !=

        True

        ]

    if not invalid.empty:

        raise ValueError(

            f"{len(invalid)} rows "

            "have an incorrect is_violation flag."

        )

    logger.info(

        f"Validated {len(violations)} "

        "violation sessions."

    )
    invalid = violations[

        violations["download_kb"]

        <

        violations["upload_kb"]

        ]

    if not invalid.empty:

        raise ValueError(

            f"{len(invalid)} violation sessions "

            "have download_kb smaller than upload_kb."

        )
    logger.info(
        "Metadata validation passed."
    )

    return True


# ============================================================
# MODULE 4B
# SCENARIO CONSTRAINT VALIDATION
# ============================================================

def validate_scenario_constraints(
        sessions_df,
        scenarios
):
    """
    Validate that every injected violation satisfies
    the constraints defined in scenarios.json.

    Checks
    ------
    • Department compatibility
    • Allowed AI services
    • Allowed client types
    • Upload range
    • VPN requirement
    """

    logger.info(
        "Validating scenario constraints..."
    )

    violations = sessions_df[
        sessions_df["is_violation"]
    ].copy()

    # --------------------------------------------------------
    # Build Scenario Lookup
    # --------------------------------------------------------

    scenario_lookup = {

        scenario["scenario_id"]: scenario

        for scenario in scenarios.values()

    }

    # --------------------------------------------------------
    # Validate Every Violation Session
    # --------------------------------------------------------

    for _, session in violations.iterrows():

        scenario_id = session["scenario_id"]

        scenario_config = scenario_lookup.get(
            scenario_id
        )

        if scenario_config is None:

            raise ValueError(

                f"Unknown scenario '{scenario_id}'."

            )

        # ----------------------------------------------------
        # Department
        # ----------------------------------------------------

        if session["department"] not in scenario_config["departments"]:

            raise ValueError(

                f"Session '{session['session_id']}' "

                f"uses invalid department "

                f"'{session['department']}' "

                f"for {scenario_id}."

            )

        # ----------------------------------------------------
        # AI Service
        # ----------------------------------------------------

        if session["ai_service"] not in scenario_config["allowed_ai_services"]:

            raise ValueError(

                f"Session '{session['session_id']}' "

                f"uses disallowed AI service "

                f"'{session['ai_service']}'."

            )

        # ----------------------------------------------------
        # Client Type
        # ----------------------------------------------------

        if session["client_type"] not in scenario_config["client_type"]:

            raise ValueError(

                f"Session '{session['session_id']}' "

                f"uses invalid client type "

                f"'{session['client_type']}'."

            )

        # ----------------------------------------------------
        # VPN Requirement
        # ----------------------------------------------------

        if scenario_config.get("force_vpn", False):

            if not session["vpn_used"]:

                raise ValueError(

                    f"Session '{session['session_id']}' "

                    "should be using VPN."

                )

        # ----------------------------------------------------
        # Upload Size
        # ----------------------------------------------------

        if "upload_kb" in scenario_config:

            upload_cfg = scenario_config["upload_kb"]

            upload = session["upload_kb"]

            if not (

                    upload_cfg["min"]

                    <=

                    upload

                    <=

                    upload_cfg["max"]

            ):

                raise ValueError(

                    f"Session '{session['session_id']}' "

                    f"has upload size "

                    f"{upload:.2f} KB "

                    "outside configured limits."

                )

    logger.info(

        f"Validated {len(violations)} "

        "violation sessions against "

        "scenario constraints."

    )

    logger.info(
        "Scenario constraint validation passed."
    )

    return True

# ============================================================
# MODULE 4C
# NETWORK CONSISTENCY VALIDATION
# ============================================================

def validate_network_consistency(
        sessions_df,
        network_profiles
):
    """
    Validate JA4 archetypes, TLS versions and
    browser/client consistency.

    Checks
    ------
    • Browser -> Browser archetype
    • SDK -> SDK archetype
    • TLS version valid for archetype
    """

    logger.info(
        "Validating network consistency..."
    )

    violations = sessions_df[
        sessions_df["is_violation"]
    ]

    archetypes = network_profiles["archetypes"]

    for _, session in violations.iterrows():

        client_type = session["client_type"]

        archetype = session["ja4_archetype"]

        tls = session["tls_version"]

        # ----------------------------------------------------
        # Archetype exists
        # ----------------------------------------------------

        if archetype not in archetypes:

            raise ValueError(

                f"{session['session_id']} "

                f"uses unknown JA4 archetype "

                f"'{archetype}'."

            )

        # ----------------------------------------------------
        # Browser
        # ----------------------------------------------------

        if client_type == "Browser":

            browser = session.get("browser_used")

            if browser is None:
                continue

            expected = f"Browser_{browser}"

            if archetype != expected:

                raise ValueError(

                    f"{session['session_id']} "

                    "browser/archetype mismatch."

                )

        # ----------------------------------------------------
        # SDK
        # ----------------------------------------------------

        elif client_type == "SDK":

            if not archetype.startswith("SDK_"):

                raise ValueError(

                    f"{session['session_id']} "

                    "SDK client has invalid archetype."

                )

        # ----------------------------------------------------
        # TLS
        # ----------------------------------------------------

        valid_tls = archetypes[
            archetype
        ]["tls_versions"]

        if tls not in valid_tls:

            raise ValueError(

                f"{session['session_id']} "

                f"uses invalid TLS version "

                f"{tls}"

            )

    logger.info(

        f"Validated {len(violations)} "

        "network profiles."

    )

    logger.info(

        "Network consistency validation passed."

    )

    return True


# ============================================================
# MODULE 4D
# MULTI-SESSION VALIDATION
# ============================================================

def validate_multi_session(
        sessions_df,
        violation_plan,
        scenarios
):
    """
    Validate multi-session Shadow AI scenarios.

    Checks
    ------
    SCN006
        • Session count
        • Chronological order

    SCN008
        • Session count
        • Distinct AI services
        • Same uploaded resource
    """

    logger.info(
        "Validating multi-session scenarios..."
    )

    scenario_lookup = {

        scenario["scenario_id"]: scenario

        for scenario in scenarios.values()

    }

    for employee_id, plan in violation_plan.items():

        scenario_id = plan["scenario_id"]

        if scenario_id not in {"SCN006", "SCN008"}:
            continue

        session_ids = plan["session_ids"]

        scenario = scenario_lookup.get(scenario_id)

        if scenario is None:

            raise ValueError(
                f"Unknown scenario '{scenario_id}'."
            )

        sessions = (

            sessions_df[

                sessions_df["session_id"]

                .isin(session_ids)

            ]

                .copy()

        )

        if sessions.empty:

            raise ValueError(

                f"{employee_id} has no injected sessions."

            )

        sessions["timestamp"] = pd.to_datetime(

            sessions["timestamp"]

        )

        sessions = sessions.sort_values(

            "timestamp"

        ).reset_index(drop=True)

        # ----------------------------------------------------
        # Session Count
        # ----------------------------------------------------

        minimum = scenario["session_count"]["min"]

        maximum = scenario["session_count"]["max"]

        if not (

                minimum

                <=

                len(sessions)

                <=

                maximum

        ):

            raise ValueError(

                f"{employee_id} has "

                f"{len(sessions)} sessions "

                f"for {scenario_id}."

            )

        # ----------------------------------------------------
        # Chronological Order
        # ----------------------------------------------------

        timestamps = sessions["timestamp"]

        if not timestamps.is_monotonic_increasing:

            raise ValueError(

                f"{employee_id} "

                "sessions are not in chronological order."

            )

        # ----------------------------------------------------
        # SCN008
        # ----------------------------------------------------

        if scenario_id == "SCN008":

            services = sessions[
                "ai_service"
            ]

            if services.nunique() != len(services):

                raise ValueError(

                    f"{employee_id} "

                    "Tool Hopping reused "

                    "an AI service."

                )

            resources = sessions[
                "resource_accessed"
            ]

            if resources.nunique() != 1:

                raise ValueError(

                    f"{employee_id} "

                    "Tool Hopping changed "

                    "the uploaded resource."

                )

    logger.info(
        "Multi-session validation passed."
    )

    return True
# ============================================================
# MODULE 4E
# RESOURCE VALIDATION
# ============================================================

def validate_resources(
        sessions_df,
        resources
):
    """
    Validate resource metadata for every violation
    session.

    Checks
    ------
    • Resource exists in resources.json
    • Resource sensitivity matches configuration
    """

    logger.info(
        "Validating resource consistency..."
    )

    violations = sessions_df[
        sessions_df["is_violation"]
    ].copy()

    for _, session in violations.iterrows():

        resource = session["resource_accessed"]

        # ----------------------------------------------------
        # Some scenarios may not require a resource
        # ----------------------------------------------------

        if pd.isna(resource):

            continue

        sensitivity = session["resource_sensitivity"]

        # ----------------------------------------------------
        # Resource Exists
        # ----------------------------------------------------

        if resource not in resources:

            raise ValueError(

                f"Session '{session['session_id']}' "

                f"references unknown resource "

                f"'{resource}'."

            )

        # ----------------------------------------------------
        # Sensitivity Matches Configuration
        # ----------------------------------------------------

        expected = resources[
            resource
        ]["sensitivity"]

        if sensitivity != expected:

            raise ValueError(

                f"Session '{session['session_id']}' "

                f"has incorrect sensitivity "

                f"'{sensitivity}' "

                f"(expected '{expected}')."

            )

    logger.info(

        f"Validated {len(violations)} "

        "violation resources."

    )

    logger.info(
        "Resource validation passed."
    )

    return True

def validate_ai_services(
        sessions_df,
        ai_services
):
    """
    Validate AI service metadata.

    Checks
    ------
    • Service exists
    • Domain matches
    • SDK support
    """

    logger.info(
        "Validating AI services..."
    )

    violations = sessions_df[
        sessions_df["is_violation"]
    ]

    for _, session in violations.iterrows():

        service = session["ai_service"]

        if service not in ai_services:

            raise ValueError(

                f"{session['session_id']} "

                f"uses unknown AI service "

                f"'{service}'."

            )

        expected_domain = ai_services[
            service
        ]["domain"]

        if session["destination_domain"] != expected_domain:

            raise ValueError(

                f"{session['session_id']} "

                "destination domain mismatch."

            )

        if (

                session["client_type"] == "SDK"

                and

                not ai_services[service]["supports_sdk"]

        ):

            raise ValueError(

                f"{service} "

                "does not support SDK access."

            )

    logger.info(
        "AI service validation passed."
    )

    return True
# ============================================================
# MODULE 4 SUMMARY
# ============================================================

def validation_summary(
        sessions_df
):
    """
    Print a summary of all validated Shadow AI
    violations.

    This summary provides a quick overview of the
    generated dataset after Module 4 validation.
    """

    logger.info(
        "Generating validation summary..."
    )

    violations = sessions_df[
        sessions_df["is_violation"]
    ]

    print()

    print("=" * 70)
    print("MODULE 4 VALIDATION SUMMARY")
    print("=" * 70)

    print(
        f"Total Sessions        : {len(sessions_df):,}"
    )

    print(
        f"Violation Sessions    : {len(violations):,}"
    )

    print(
        f"Violation Employees   : "
        f"{violations['employee_id'].nunique()}"
    )

    # --------------------------------------------------------
    # Scenario Distribution
    # --------------------------------------------------------

    print("\nScenario Distribution")

    scenario_counts = (
        violations["scenario_id"]
        .value_counts()
        .sort_index()
    )

    for scenario, count in scenario_counts.items():

        print(
            f"{scenario:10} : {count}"
        )

    # --------------------------------------------------------
    # Risk Distribution
    # --------------------------------------------------------

    print("\nRisk Distribution")

    risk_counts = (
        violations["risk"]
        .value_counts()
        .sort_index()
    )

    for risk, count in risk_counts.items():

        print(
            f"{risk:10} : {count}"
        )

    # --------------------------------------------------------
    # Department Distribution
    # --------------------------------------------------------

    print("\nDepartment Distribution")

    department_counts = (
        violations["department"]
        .value_counts()
        .sort_index()
    )

    for department, count in department_counts.items():

        print(
            f"{department:15} : {count}"
        )

    print()

    print("Validation Status : PASSED")

    print("=" * 70)

    logger.info(
        "Module 4 validation passed."
    )

    return True

# ============================================================
# MODULE 4 CONTROLLER
# ============================================================

def run_validations(
        sessions_df,
        violation_plan,
        config
):
    """
    Execute every validation module.
    """

    validate_metadata(
        sessions_df
    )

    validate_scenario_constraints(
        sessions_df,
        config["scenarios"]
    )

    validate_network_consistency(
        sessions_df,
        config["network_profiles"]
    )

    validate_multi_session(
        sessions_df,
        violation_plan,
        config["scenarios"]
    )

    validate_resources(
        sessions_df,
        config["resources"]
    )

    validate_ai_services(
        sessions_df,
        config["ai_services"]
    )

    validation_summary(
        sessions_df
    )

# ============================================================
# MODULE 5
# GROUND TRUTH EXPORT
# ============================================================

def export_ground_truth(
        sessions_df
):
    """
    Export the labelled ground-truth dataset.

    The ground-truth dataset contains every enterprise
    session together with the labels generated during
    Module 3C.

    This dataset is intended for evaluation of anomaly
    detection models.
    """

    logger.info(
        "Exporting ground truth dataset..."
    )

    ground_truth = sessions_df.copy()

    # --------------------------------------------------------
    # Sort for reproducibility
    # --------------------------------------------------------

    ground_truth = ground_truth.sort_values(

        "session_id"

    ).reset_index(drop=True)

    # --------------------------------------------------------
    # Export
    # --------------------------------------------------------

    ground_truth.to_csv(

        GROUND_TRUTH_FILE,

        index=False

    )
    if not GROUND_TRUTH_FILE.exists():

     raise FileNotFoundError(

        "Ground truth export failed."

    )

    logger.info(

        f"Ground truth exported to "

        f"{GROUND_TRUTH_FILE}"

    )

    print(

        f"Ground Truth Dataset : "

        f"{GROUND_TRUTH_FILE}"

    )

    return ground_truth

# ============================================================
# MODULE 5
# DETECTOR VIEW EXPORT
# ============================================================

# ============================================================
# EXPORT DETECTOR VIEW
# ============================================================

def export_detector_view(
        sessions_df
):
    """
    Export the detector-view dataset.

    This dataset represents what a real anomaly
    detection engine would observe.

    Ground-truth labels, investigator metadata,
    and synthetic employee attributes are removed.
    """

    logger.info(
        "Exporting detector view..."
    )

    detector_view = sessions_df.copy()

    # --------------------------------------------------------
    # Derived Network Feature
    # --------------------------------------------------------

    detector_view["upload_download_ratio"] = (

            detector_view["upload_kb"]

            /

            detector_view["download_kb"].clip(lower=1)

    ).round(4)

    # --------------------------------------------------------
    # Remove Ground Truth Labels
    # --------------------------------------------------------

    columns_to_remove = [

        # Ground Truth

        "is_violation",

        "scenario_id",

        "scenario_name",
        "department",

        "role",

        "risk",

        "trigger_reason",

        # Investigator Metadata

        "resource_accessed",

        "resource_sensitivity",

        # Semantic Label (not visible to detector)

        "ai_service",

        # Synthetic Employee Attributes

        "behavior_seed",

        "ai_affinity",

        "behavior_profile",

        "avg_sessions_per_day",

        "avg_upload_kb",

        "vpn_usage_probability",

        "shadow_ai_propensity_score"

    ]

    detector_view = detector_view.drop(

        columns=[

            column

            for column in columns_to_remove

            if column in detector_view.columns

        ]

    )

    # --------------------------------------------------------
    # Export
    # --------------------------------------------------------

    detector_view.to_csv(

        DETECTOR_VIEW_FILE,

        index=False

    )

    if not DETECTOR_VIEW_FILE.exists():

        raise FileNotFoundError(

            "Detector View export failed."

        )

    logger.info(

        f"Detector View exported ({len(detector_view):,} rows)."

    )

    return detector_view

# ============================================================
# MODULE 5
# INVESTIGATOR VIEW EXPORT
# ============================================================

def export_investigator_view(
        sessions_df
):
    """
    Export the investigator view.

    This dataset contains only the injected Shadow AI
    violation sessions together with all investigation
    metadata.

    It represents the information available to an analyst
    after suspicious activity has been detected.
    """

    logger.info(
        "Exporting investigator view..."
    )

    investigator_df = sessions_df[

        sessions_df["is_violation"]

    ].copy()

    # --------------------------------------------------------
    # Sort
    # --------------------------------------------------------

    investigator_df = investigator_df.sort_values(

        "session_id"

    ).reset_index(drop=True)

    # --------------------------------------------------------
    # Export
    # --------------------------------------------------------

    investigator_df.to_csv(

        INVESTIGATOR_VIEW_FILE,

        index=False

    )
    if not INVESTIGATOR_VIEW_FILE.exists():

        raise FileNotFoundError(

        "Investigator view file export failed."

    )

    logger.info(

        f"Investigator view exported to "

        f"{INVESTIGATOR_VIEW_FILE}"

    )

    print(

        f"Investigator View Dataset : "

        f"{INVESTIGATOR_VIEW_FILE}"

    )

    return investigator_df

# ============================================================
# MODULE 5
# EXPORT DATASET STATISTICS
# ============================================================

def export_statistics(
        sessions_df,
        violation_plan
):
    """
    Export dataset statistics for reporting and
    reproducibility.

    The generated JSON file summarizes the dataset
    composition and violation distribution.
    """

    logger.info(
        "Exporting dataset statistics..."
    )

    violations = sessions_df[
        sessions_df["is_violation"]
    ].copy()

    statistics = {

        # ----------------------------------------------------
        # Overall Dataset
        # ----------------------------------------------------

        "total_sessions": int(
            len(sessions_df)
        ),

        "violation_sessions": int(
            len(violations)
        ),

        "normal_sessions": int(
            len(sessions_df) - len(violations)
        ),

        "violation_percentage": round(

            (
                    len(violations)
                    /
                    len(sessions_df)
            ) * 100,

            4

        ),

        "violation_employees": int(

            violations["employee_id"]

            .nunique()

        ),

        # ----------------------------------------------------
        # Scenario Distribution
        # ----------------------------------------------------

        "scenario_distribution": {

            str(key): int(value)

            for key, value in

            violations[
                "scenario_id"
            ].value_counts().sort_index().items()

        },

        # ----------------------------------------------------
        # Risk Distribution
        # ----------------------------------------------------

        "risk_distribution": {

            str(key): int(value)

            for key, value in

            violations[
                "risk"
            ].value_counts().sort_index().items()

        },

        # ----------------------------------------------------
        # Department Distribution
        # ----------------------------------------------------

        "department_distribution": {

            str(key): int(value)

            for key, value in

            violations[
                "department"
            ].value_counts().sort_index().items()

        },

        # ----------------------------------------------------
        # Multi-session Summary
        # ----------------------------------------------------

        "multi_session_scenarios": int(

            sum(

                1

                for plan in violation_plan.values()

                if plan["config"]["multi_session"]

            )

        ),

        "single_session_scenarios": int(

            sum(

                1

                for plan in violation_plan.values()

                if not plan["config"]["multi_session"]

            )

        ),

        # ----------------------------------------------------
        # Upload Statistics
        # ----------------------------------------------------

        "average_upload_kb": round(

            float(

                violations[
                    "upload_kb"
                ].mean()

            ),

            2

        ),

        "average_download_kb": round(

            float(

                violations[
                    "download_kb"
                ].mean()

            ),

            2

        )

    }

    # --------------------------------------------------------
    # Write JSON
    # --------------------------------------------------------

    with open(

            STATISTICS_FILE,

            "w",

            encoding="utf-8"

    ) as file:

        json.dump(

            statistics,

            file,

            indent=4

        )
        if not STATISTICS_FILE.exists():

         raise FileNotFoundError(

        "Statistics export failed."

    )

    logger.info(

        f"Statistics exported to "

        f"{STATISTICS_FILE}"

    )

    print(

        f"Statistics File : "

        f"{STATISTICS_FILE}"

    )

    return statistics

# ============================================================
# MODULE 5
# EXPORT CONTROLLER
# ============================================================

def run_exports(
        sessions_df,
        violation_plan
):
    """
    Execute every Module 5 export.

    Outputs
    -------
    • enterprise_sessions_enriched.csv
    • ground_truth.csv
    • detector_view.csv
    • investigator_view.csv
    • statistics.json
    """

    logger.info(
        "Starting Module 5 exports..."
    )

    # --------------------------------------------------------
    # Save complete enriched dataset
    # --------------------------------------------------------

    sessions_df.to_csv(

        OUTPUT_FILE,

        index=False

    )
    if not OUTPUT_FILE.exists():

        raise FileNotFoundError(

        "Enriched dataset export failed."

    )

    logger.info(

        f"Enriched dataset exported to "

        f"{OUTPUT_FILE}"

    )

    # --------------------------------------------------------
    # Ground Truth
    # --------------------------------------------------------

    export_ground_truth(
        sessions_df
    )

    # --------------------------------------------------------
    # Detector View
    # --------------------------------------------------------

    export_detector_view(
        sessions_df
    )

    # --------------------------------------------------------
    # Investigator View
    # --------------------------------------------------------

    export_investigator_view(
        sessions_df
    )

    # --------------------------------------------------------
    # Statistics
    # --------------------------------------------------------

    export_statistics(
        sessions_df,
        violation_plan
    )

    logger.info(
        "Module 5 exports completed."
    )

    print()
    print("=" * 70)
    print("MODULE 5 COMPLETED SUCCESSFULLY")
    print("=" * 70)

    print(
        f"Enriched Dataset     : {OUTPUT_FILE}"
    )

    print(
        f"Ground Truth Dataset : {GROUND_TRUTH_FILE}"
    )

    print(
        f"Detector View        : {DETECTOR_VIEW_FILE}"
    )

    print(
        f"Investigator View    : {INVESTIGATOR_VIEW_FILE}"
    )

    print(
        f"Statistics           : {STATISTICS_FILE}"
    )

    print("=" * 70)

    return True

# ============================================================
# MODULE 6
# VERIFY EXPORTED FILES
# ============================================================

def verify_export_files():
    """
    Verify that every expected export generated during
    Module 5 exists.

    Raises
    ------
    FileNotFoundError
        If any required export is missing.
    """

    logger.info(
        "Verifying exported dataset files..."
    )

    expected_files = {

        "Enriched Dataset":
            OUTPUT_FILE,

        "Ground Truth":
            GROUND_TRUTH_FILE,

        "Detector View":
            DETECTOR_VIEW_FILE,

        "Investigator View":
            INVESTIGATOR_VIEW_FILE,

        "Statistics":
            STATISTICS_FILE

    }

    missing_files = []

    for name, path in expected_files.items():

        if not path.exists():

            missing_files.append(

                f"{name} ({path.name})"

            )

    if missing_files:

        raise FileNotFoundError(

            "Missing exported files:\n"

            +

            "\n".join(missing_files)

        )

    logger.info(
        "All exported files verified."
    )

    return True

# ============================================================
# MODULE 6
# VERIFY EXPORT ROW COUNTS
# ============================================================

def verify_export_counts(
        sessions_df,
        ground_truth,
        detector_view,
        investigator_view
):
    """
    Verify exported datasets contain the expected
    number of records.
    """

    logger.info(
        "Verifying export row counts..."
    )

    expected_sessions = len(
        sessions_df
    )

    expected_violations = int(

        sessions_df[
            "is_violation"
        ].sum()

    )

    # --------------------------------------------------------
    # Ground Truth
    # --------------------------------------------------------

    if len(ground_truth) != expected_sessions:

        raise ValueError(

            "Ground Truth row count mismatch."

        )

    # --------------------------------------------------------
    # Detector View
    # --------------------------------------------------------

    if len(detector_view) != expected_sessions:

        raise ValueError(

            "Detector View row count mismatch."

        )

    # --------------------------------------------------------
    # Investigator View
    # --------------------------------------------------------

    if len(investigator_view) != expected_violations:

        raise ValueError(

            "Investigator View row count mismatch."

        )

    logger.info(
        "Export row counts verified."
    )

    return True

# ============================================================
# MODULE 6
# VERIFY GROUND TRUTH DATASET
# ============================================================

def verify_ground_truth(
        ground_truth
):
    """
    Verify the exported ground-truth dataset.

    Checks
    ------
    • Required columns exist
    • Ground-truth labels are present
    • At least one violation exists
    """

    logger.info(
        "Verifying ground truth dataset..."
    )



    required_columns = [

        "is_violation",

        "scenario_id",

        "scenario_name",

        "risk",

        "trigger_reason"

    ]

    missing = [

        column

        for column in required_columns

        if column not in ground_truth.columns

    ]

    if missing:

        raise ValueError(

            "Ground Truth missing columns: "

            +

            ", ".join(missing)

        )

    violations = ground_truth[
        ground_truth["is_violation"]
    ]

    if violations.empty:

        raise ValueError(

            "Ground Truth contains no violation sessions."

        )

    logger.info(
        "Ground Truth dataset verified."
    )

    return True

# ============================================================
# MODULE 6
# VERIFY DETECTOR VIEW
# ============================================================

def verify_detector_view(
        detector_view
):
    """
    Verify detector view contains only observable
    network telemetry.

    Ground-truth labels and investigator metadata
    must not exist.
    """

    logger.info(
        "Verifying detector view..."
    )
    if "upload_download_ratio" not in detector_view.columns:

        raise ValueError(
        "Detector View missing upload_download_ratio."
    )



    forbidden_columns = [

        "department",

        "role",

        "is_violation",

        "scenario_id",

        "scenario_name",

        "risk",

        "trigger_reason",

        "resource_accessed",

        "ai_service",

        "resource_sensitivity",

        "behavior_seed",

        "ai_affinity",

        "behavior_profile",

        "avg_sessions_per_day",

        "avg_upload_kb",

        "vpn_usage_probability",

        "shadow_ai_propensity_score"

    ]

    present = [

        column

        for column in forbidden_columns

        if column in detector_view.columns

    ]

    if present:

        raise ValueError(

            "Detector View contains "

            "restricted columns: "

            +

            ", ".join(present)

        )

    logger.info(
        "Detector View verified."
    )

    return True

# ============================================================
# MODULE 6
# VERIFY INVESTIGATOR VIEW
# ============================================================

def verify_investigator_view(
        sessions_df,
        investigator_view
):
    """
    Verify the investigator dataset.

    Checks
    ------
    • Every row is a violation
    • Row count matches the enriched dataset
    • Required investigator metadata exists
    """

    logger.info(
        "Verifying investigator view..."
    )


    # --------------------------------------------------------
    # Required Columns
    # --------------------------------------------------------

    required_columns = [

        "is_violation",

        "scenario_id",

        "scenario_name",

        "risk",

        "trigger_reason"

    ]

    missing = [

        column

        for column in required_columns

        if column not in investigator_view.columns

    ]

    if missing:

        raise ValueError(

            "Investigator View missing columns: "

            +

            ", ".join(missing)

        )

    # --------------------------------------------------------
    # Every Row Must Be A Violation
    # --------------------------------------------------------

    if not investigator_view["is_violation"].all():

        raise ValueError(

            "Investigator View contains "

            "non-violation sessions."

        )

    # --------------------------------------------------------
    # Row Count
    # --------------------------------------------------------

    expected = int(

        sessions_df[
            "is_violation"
        ].sum()

    )

    if len(investigator_view) != expected:

        raise ValueError(

            "Investigator View row count mismatch."

        )

    logger.info(
        "Investigator View verified."
    )

    return True

# ============================================================
# MODULE 6
# GENERATE INTEGRITY REPORT
# ============================================================

def generate_integrity_report(
        sessions_df,
        ground_truth,
        detector_view,
        investigator_view
):
    """
    Generate a final integrity report describing
    the exported dataset.
    """

    logger.info(
        "Generating integrity report..."
    )

    report = {

        "generation_success": True,

        "all_checks_passed": True,

        "total_sessions": int(
            len(sessions_df)
        ),

        "violation_sessions": int(

            sessions_df[
                "is_violation"
            ].sum()

        ),

        "ground_truth_rows": int(
            len(ground_truth)
        ),

        "detector_view_rows": int(
            len(detector_view)
        ),

        "investigator_view_rows": int(
            len(investigator_view)
        )

    }

    with open(

            INTEGRITY_REPORT_FILE,

            "w",

            encoding="utf-8"

    ) as file:

        json.dump(

            report,

            file,

            indent=4

        )
        if not INTEGRITY_REPORT_FILE.exists():

             raise FileNotFoundError(

        "Integrity report export failed."

    )

    logger.info(
        "Integrity report generated."
    )

    return report

# ============================================================
# MODULE 6
# CONTROLLER
# ============================================================

def run_integrity_checks(
        sessions_df
):
    """
    Execute every Module 6 integrity check.
    """

    logger.info(
        "Starting Module 6..."
    )

    verify_export_files()

    # --------------------------------------------------------
    # Load exported datasets once
    # --------------------------------------------------------

    ground_truth = pd.read_csv(
        GROUND_TRUTH_FILE
    )

    detector_view = pd.read_csv(
        DETECTOR_VIEW_FILE
    )

    investigator_view = pd.read_csv(
        INVESTIGATOR_VIEW_FILE
    )

    verify_export_counts(
        sessions_df,
        ground_truth,
        detector_view,
        investigator_view
    )

    verify_ground_truth(
        ground_truth
    )

    verify_detector_view(
        detector_view
    )

    verify_investigator_view(
        sessions_df,
        investigator_view
    )

    generate_integrity_report(
        sessions_df,
        ground_truth,
        detector_view,
        investigator_view
    )

    logger.info(
        "Module 6 completed successfully."
    )

    print()
    print("=" * 70)
    print("MODULE 6 COMPLETED SUCCESSFULLY")
    print("=" * 70)
    print(
        f"Integrity Report : {INTEGRITY_REPORT_FILE}"
    )
    print("=" * 70)

    return True
# ============================================================
# MAIN
# ============================================================

def main():

    print("\n" + "=" * 70)
    print("SHADOW AI VIOLATION GENERATOR")
    print("=" * 70)

    logger.info("Starting violation generator.")

    # --------------------------------------------------------
    # Load configuration
    # --------------------------------------------------------

    config = load_all_configs()
    validate_configs(config)

    # --------------------------------------------------------
    # Load datasets
    # --------------------------------------------------------

    employees_df, sessions_df = load_datasets()
    validate_datasets(employees_df, sessions_df)

    # --------------------------------------------------------
    # Prepare session dataset
    # --------------------------------------------------------

    sessions_df = initialize_columns(sessions_df)
    sessions_df = normalize_session_types(sessions_df)

    # --------------------------------------------------------
    # Merge employee attributes
    # --------------------------------------------------------

    master_df = merge_employee_attributes(
        employees_df,
        sessions_df
    )

    master_df = compute_employee_risk_score(master_df)

    # --------------------------------------------------------
    # Candidate selection
    # --------------------------------------------------------

    selected_employees = select_candidate_employees(
        master_df
    )

    candidate_sessions_df = build_candidate_pool(
        master_df,
        selected_employees
    )

    # --------------------------------------------------------
    # Scenario Assignment
    # --------------------------------------------------------

    employee_scenario_map = assign_scenarios_to_employees(
        selected_employees,
        config,
        master_df
    )

    print("\nSample Scenario Assignments")
    print("-" * 60)

    for employee, info in list(
            employee_scenario_map.items()
    )[:GENERATOR_CONFIG["preview_assignments"]]:

        print(
            f"{employee:8} | "
            f"{info['department']:12} | "
            f"{info['config']['scenario_id']} | "
            f"{info['scenario_name']} | "
            f"{info['config']['risk']}"
        )

    print(f"Assigned Scenarios  : {len(employee_scenario_map)}")
    print(f"Candidate Employees : {len(selected_employees)}")
    print(f"Candidate Sessions  : {len(candidate_sessions_df):,}")

    candidate_percentage = (
                                   len(candidate_sessions_df)
                                   / len(master_df)
                           ) * 100

    print(
        f"Candidate AI Session Coverage : "
        f"{candidate_percentage:.2f}%"
    )

    print("\nConfiguration Status : PASSED")
    print("Dataset Status       : PASSED")
    print(f"Employees Loaded     : {len(employees_df):,}")
    print(f"Sessions Loaded      : {len(sessions_df):,}")

    print("\nCandidate Pool Generated Successfully.")
    print("\nReady for Session Selection (Module 3B)...")
    print("=" * 70)

    logger.info(
        "Candidate pool and scenario assignment completed."
    )

    # --------------------------------------------------------
    # Module 3B
    # --------------------------------------------------------

    violation_plan = select_violation_sessions(
        candidate_sessions_df,
        employee_scenario_map
    )

    # --------------------------------------------------------
    # Module 3C
    # --------------------------------------------------------

    sessions_df = inject_violations(
        sessions_df,
        violation_plan,
        config["resources"],
        config["ai_services"],
        config["network_profiles"]
    )
    # --------------------------------------------------------
# Module 4A
# --------------------------------------------------------

    run_validations(
        sessions_df,
        violation_plan,
        config
    )

    print()
    print("=" * 70)
    print("Module 3C Completed Successfully.")
    print(f"Violation Employees : {len(violation_plan)}")
    print(
        f"Violation Sessions  : "
        f"{sum(len(v['session_ids']) for v in violation_plan.values())}"
    )
    print("=" * 70)

    logger.info("Module 3C completed successfully.")


# Module 5
# Export Datasets
# --------------------------------------------------------

    run_exports(
            sessions_df,
            violation_plan
    )
    run_integrity_checks(
        sessions_df
    )


if __name__ == "__main__":
    main()