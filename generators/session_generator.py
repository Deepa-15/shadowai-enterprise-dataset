"""
session_generator.py

Stage 2

Generates realistic enterprise network sessions from employees.csv.

Input
-----
employees.csv
departments.json
ai_services.json
network_profiles.json

Output
------
enterprise_sessions.csv
"""

# ============================================================
# IMPORTS
# ============================================================

import json
import uuid
import random
import logging

from pathlib import Path
from datetime import datetime
from datetime import timedelta

import numpy as np
import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

SEED = 42

NUM_DAYS = 30

START_DATE = datetime(2026, 1, 5)

random.seed(SEED)
np.random.seed(SEED)


# ============================================================
# PROJECT PATHS
# ============================================================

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
# LOAD JSON
# ============================================================

def load_json(filename):

    path = CONFIG_DIR / filename

    if not path.exists():

        raise FileNotFoundError(path)

    with open(path, "r", encoding="utf-8") as f:

        return json.load(f)


departments = load_json("departments.json")

ai_services = load_json("ai_services.json")

network_profiles = load_json("network_profiles.json")


# ============================================================
# LOAD EMPLOYEES
# ============================================================

employee_path = OUTPUT_DIR / "employees.csv"

if not employee_path.exists():

    raise FileNotFoundError(
        "employees.csv not found. Run employee_generator.py first."
    )

employees = pd.read_csv(employee_path)


logger.info(
    f"Loaded {len(employees)} employees."
)


# ============================================================
# VALIDATION
# ============================================================

required_columns = [

    "employee_id",

    "department",

    "role",

    "work_start_hour",

    "work_end_hour",

    "preferred_browser",

    "allowed_browsers",

    "behavior_seed",

    "behavior_profile",

    "avg_sessions_per_day",

    "avg_upload_kb",

    "vpn_usage_probability",

]

missing = [

    c

    for c in required_columns

    if c not in employees.columns

]

if missing:

    raise ValueError(

        f"employees.csv missing columns : {missing}"

    )


# ============================================================
# NETWORK PROFILES
# ============================================================

browser_weights = network_profiles["browser_selection_weights"]

sdk_weights = network_profiles["sdk_selection_weights"]

archetypes = network_profiles["archetypes"]


# ============================================================
# CONSTANTS
# ============================================================

NORMAL_DOMAINS = [

    "github.com",

    "stackoverflow.com",

    "docs.python.org",

    "jira.company.internal",

    "confluence.company.internal",

    "slack.com",

    "microsoft.com",

    "office.com",

    "google.com",

    "wikipedia.org",

]

WEEKDAYS = [

    "Monday",

    "Tuesday",

    "Wednesday",

    "Thursday",

    "Friday",

    "Saturday",

    "Sunday",

]

# Timestamp pacing constants (seconds)

AFTER_HOURS_PROBABILITY = 0.08

MIN_SESSION_GAP_SEC = 600      # 10 minutes

MAX_SESSION_GAP_SEC = 5400     # 90 minutes

INITIAL_OFFSET_MAX_SEC = 1800  # up to 30 min after work starts

# ------------------------------------------------------------
# Weekend behavior
# ------------------------------------------------------------
# Most employees don't work weekends. A small fraction do, and
# when they do, they generate noticeably fewer sessions than a
# normal weekday. Roles that are more "on-call" leaning (e.g.
# Power_User behavior profile) get a modest boost.

WEEKEND_WORK_PROBABILITY = {

    "Saturday": 0.20,

    "Sunday": 0.05,

}

WEEKEND_PROFILE_BOOST = {

    "Power_User": 1.5,

    "Heavy_AI": 1.2,

}

WEEKEND_SESSION_REDUCTION = 0.4  # weekend sessions are ~40% of a normal day

# ------------------------------------------------------------
# Preferred AI service
# ------------------------------------------------------------
# Employees tend to stick with one AI tool most of the time
# rather than switching between ChatGPT / Claude / Gemini /
# Copilot session to session.

PREFERRED_AI_SERVICE_BIAS = 0.80

# ------------------------------------------------------------
# Department domain pools
# ------------------------------------------------------------
# Fallback domain pools used when departments.json does not
# define its own "normal_domains" entry for a department.

DEPARTMENT_DOMAIN_MAP = {

    "Engineering": [
        "github.com",
        "stackoverflow.com",
        "docs.python.org",
        "jira.company.internal",
        "confluence.company.internal",
        "npmjs.com",
    ],

    "IT": [
        "github.com",
        "jira.company.internal",
        "confluence.company.internal",
        "microsoft.com",
        "office.com",
        "slack.com",
    ],

    "Data Science": [
        "github.com",
        "stackoverflow.com",
        "docs.python.org",
        "confluence.company.internal",
        "wikipedia.org",
    ],

    "HR": [
        "workday.com",
        "office.com",
        "outlook.com",
        "payroll.company.internal",
        "slack.com",
    ],

    "Finance": [
        "office.com",
        "outlook.com",
        "sap.com",
        "payroll.company.internal",
        "confluence.company.internal",
    ],

    "Marketing": [
        "canva.com",
        "analytics.google.com",
        "hubspot.com",
        "office.com",
        "slack.com",
    ],

    "Sales": [
        "salesforce.com",
        "outlook.com",
        "office.com",
        "hubspot.com",
        "slack.com",
    ],

    "Legal": [
        "office.com",
        "outlook.com",
        "docusign.com",
        "confluence.company.internal",
    ],

    "Operations": [
        "office.com",
        "outlook.com",
        "jira.company.internal",
        "confluence.company.internal",
        "slack.com",
    ],

    "Customer Support": [
        "zendesk.com",
        "slack.com",
        "office.com",
        "outlook.com",
        "confluence.company.internal",
    ],

    "Executive": [
        "office.com",
        "outlook.com",
        "slack.com",
        "wikipedia.org",
    ],

}


# ============================================================
# RANDOM HELPERS
# ============================================================

def weighted_choice(dictionary):

    keys = list(dictionary.keys())

    weights = list(dictionary.values())

    return random.choices(

        keys,

        weights,

        k=1

    )[0]


def uniform(cfg):

    return random.uniform(

        cfg["min"],

        cfg["max"]

    )


def randint(cfg):

    return random.randint(

        cfg["min"],

        cfg["max"]

    )


# ============================================================
# SESSION ID
# ============================================================

def session_id():

    return str(uuid.uuid4())


# ============================================================
# DAY GENERATION
# ============================================================

def generate_day(day_number):

    return START_DATE + timedelta(days=day_number)


# ============================================================
# TIMESTAMPS (DAY-LEVEL, GAP-BASED)
# ============================================================

def _seconds_to_timestamp(day, seconds_of_day):
    """
    Convert an offset in seconds-of-day into a datetime on `day`.
    Clamps to a valid 0-86399 second range.
    """

    seconds_of_day = max(0, min(int(seconds_of_day), 86399))

    hour = seconds_of_day // 3600

    minute = (seconds_of_day % 3600) // 60

    second = seconds_of_day % 60

    return datetime(

        day.year,

        day.month,

        day.day,

        hour,

        minute,

        second

    )


def generate_day_timestamps(employee, day, count):
    """
    Generate `count` timestamps for a single employee-day, in
    strictly increasing order, with randomized but realistic
    gaps between sessions across the workday.

    Most sessions land inside the employee's working hours and
    are spaced using random gaps (instead of independently
    sampling each timestamp at random across the whole day).
    A small fraction of sessions are deliberately placed outside
    working hours to model after-hours activity.
    """

    start_hour = int(employee.work_start_hour)

    end_hour = int(employee.work_end_hour)

    work_start_sec = start_hour * 3600

    work_end_sec = min(end_hour * 3600 + 3599, 86399)

    work_window = max(work_end_sec - work_start_sec, 3600)

    # Decide, per session, whether it falls outside working hours
    after_hours_flags = [
        random.random() < AFTER_HOURS_PROBABILITY
        for _ in range(count)
    ]

    after_hours_count = sum(after_hours_flags)

    in_hours_count = count - after_hours_count

    # ------------------------------------------------------
    # In-hours timestamps: sequential gaps across the workday
    # ------------------------------------------------------

    in_hours_seconds = []

    if in_hours_count > 0:

        avg_gap = work_window / in_hours_count

        low_gap = max(MIN_SESSION_GAP_SEC, int(avg_gap * 0.3))

        high_gap = max(low_gap + 1, min(MAX_SESSION_GAP_SEC, int(avg_gap * 1.7)))

        current_sec = work_start_sec + random.randint(
            0,
            min(INITIAL_OFFSET_MAX_SEC, work_window)
        )

        for i in range(in_hours_count):

            if i > 0:

                gap = random.randint(low_gap, high_gap)

                current_sec += gap

            # Keep sessions within the working window; if we run
            # past the end of the day, wrap the remainder back
            # into the window so ordering stays sane.

            if current_sec > work_end_sec:

                current_sec = work_end_sec

            in_hours_seconds.append(current_sec)

    # ------------------------------------------------------
    # After-hours timestamps: random, outside the work window
    # ------------------------------------------------------

    after_hours_seconds = []

    for _ in range(after_hours_count):

        if random.random() < 0.5 and work_start_sec > 0:

            sec = random.randint(0, work_start_sec - 1)

        else:

            lower = min(work_end_sec + 1, 86399)

            sec = random.randint(lower, 86399)

        after_hours_seconds.append(sec)

    # ------------------------------------------------------
    # Merge, sort, convert to datetimes
    # ------------------------------------------------------

    all_seconds = sorted(in_hours_seconds + after_hours_seconds)

    return [
        _seconds_to_timestamp(day, sec)
        for sec in all_seconds
    ]


# ============================================================
# AFTER HOURS
# ============================================================

def is_after_hours(timestamp, employee):

    return (

        timestamp.hour < employee.work_start_hour

        or

        timestamp.hour > employee.work_end_hour

    )


# ============================================================
# WEEKEND WORK DECISION
# ============================================================

def weekend_work_probability(employee, weekday_name):
    """
    Returns the probability that this employee works on the
    given weekend day, adjusted slightly by behavior profile.
    Returns None if the day is not a weekend day at all.
    """

    base_probability = WEEKEND_WORK_PROBABILITY.get(weekday_name)

    if base_probability is None:

        return None

    boost = WEEKEND_PROFILE_BOOST.get(
        employee.behavior_profile,
        1.0
    )

    return min(base_probability * boost, 1.0)


def works_this_weekend_day(employee, weekday_name):

    probability = weekend_work_probability(employee, weekday_name)

    if probability is None:

        # Not a weekend day at all -- normal weekday, always works
        return True

    return random.random() < probability


# ============================================================
# BROWSER
# ============================================================

def choose_browser(employee):

    allowed = employee.allowed_browsers.split(",")

    preferred = employee.preferred_browser

    if random.random() < 0.80:

        return preferred

    others = [

        b

        for b in allowed

        if b != preferred

    ]

    if not others:

        return preferred

    return random.choice(others)


# ============================================================
# CLIENT TYPE
# ============================================================

def choose_client_type(ai_service):

    if ai_service["supports_sdk"]:

        browser_prob = ai_service["browser_probability"]

        if random.random() < browser_prob:

            return "Browser"

        return "SDK"

    return "Browser"


# ============================================================
# AI SERVICE
# ============================================================

def choose_preferred_ai_service():
    """
    Pick one AI service to be this employee's "default" tool,
    weighted by the same probabilities used for general AI
    service selection. Called once per employee.
    """

    probabilities = {}

    for service in ai_services:

        probabilities[service] = ai_services[service]["probability"]

    return weighted_choice(probabilities)


def choose_ai_service(preferred_service):
    """
    Choose which AI service this session uses. Most of the time
    employees stick to their preferred tool; occasionally they
    use something else.
    """

    if preferred_service and random.random() < PREFERRED_AI_SERVICE_BIAS:

        return preferred_service, ai_services[preferred_service]

    candidates = {

        name: ai_services[name]["probability"]

        for name in ai_services

        if name != preferred_service

    }

    if not candidates:

        candidates = {

            name: ai_services[name]["probability"]

            for name in ai_services

        }

    name = weighted_choice(candidates)

    return name, ai_services[name]


# ============================================================
# DEPARTMENT DOMAINS
# ============================================================

def get_department_domains(department):
    """
    Returns the pool of "normal" (non-AI) domains an employee
    in this department typically visits.

    Resolution order:
      1. departments.json[department]["normal_domains"], if present
      2. DEPARTMENT_DOMAIN_MAP fallback for known departments
      3. Generic NORMAL_DOMAINS fallback
    """

    dept_config = departments.get(department) if isinstance(departments, dict) else None

    if dept_config and isinstance(dept_config, dict):

        configured_domains = dept_config.get("normal_domains")

        if configured_domains:

            return configured_domains

    if department in DEPARTMENT_DOMAIN_MAP:

        return DEPARTMENT_DOMAIN_MAP[department]

    return NORMAL_DOMAINS


# ============================================================
# DESTINATION
# ============================================================

def choose_destination(ai_session, employee, preferred_ai_service):

    if ai_session:

        service_name, service = choose_ai_service(preferred_ai_service)

        return (

            service["domain"],

            service_name,

            service

        )

    domains = get_department_domains(employee.department)

    return (

        random.choice(domains),

        None,

        None

    )


# ============================================================
# JA4 ARCHETYPE
# ============================================================

def choose_archetype(browser, client_type):

    if client_type == "Browser":

        return f"Browser_{browser}"

    return weighted_choice(

        sdk_weights

    )


# ============================================================
# TLS VERSION
# ============================================================

def choose_tls(archetype):

    return weighted_choice(

        archetypes[archetype]["tls_versions"]

    )


# ============================================================
# REQUEST COUNT
# ============================================================

def choose_requests(archetype):

    return randint(

        archetypes[archetype]["requests_per_session"]

    )


# ============================================================
# DNS
# ============================================================

def choose_dns(archetype):

    return randint(

        archetypes[archetype]["dns_queries"]

    )


# ============================================================
# DURATION
# ============================================================

def choose_duration(archetype):

    return randint(

        archetypes[archetype]["session_duration_sec"]

    )


# ============================================================
# UPLOAD
# ============================================================

def generate_upload(employee, ai_session):

    baseline = employee.avg_upload_kb

    if ai_session:

        return round(

            random.uniform(

                baseline * 1.5,

                baseline * 5

            ),

            2

        )

    return round(

        random.uniform(

            baseline * 0.4,

            baseline * 1.4

        ),

        2

    )


# ============================================================
# DOWNLOAD
# ============================================================

def generate_download(upload, archetype):

    ratio_cfg = archetypes[archetype][

        "upload_download_ratio"

    ]

    ratio = uniform(ratio_cfg)

    return round(

        upload / ratio,

        2

    )


logger.info(

    "Session generator initialization complete."

)

# ============================================================
# SESSION CONTAINER
# ============================================================

sessions = []

logger.info("Starting enterprise session generation...")


# ============================================================
# SESSION COUNT
# ============================================================

def sessions_today(employee):
    """
    Generate today's session count for an employee.

    Uses employee baseline with daily variation.
    """

    baseline = int(employee.avg_sessions_per_day)

    behavior = employee.behavior_profile

    if behavior == "Power_User":
        variation = 4

    elif behavior == "Heavy_AI":
        variation = 3

    elif behavior == "Normal":
        variation = 2

    elif behavior == "Minimal_AI":
        variation = 2

    else:
        variation = 1

    count = int(
        np.random.normal(
            baseline,
            variation
        )
    )

    return max(1, count)


# ============================================================
# AI SESSION DECISION
# ============================================================

def is_ai_session(employee):
    """
    Decide whether this session is an AI session.

    Probability is determined by employee AI affinity.
    """

    return random.random() < employee.ai_affinity


# ============================================================
# VPN
# ============================================================

def vpn_used(employee):

    return random.random() < employee.vpn_usage_probability


# ============================================================
# NETWORK PROFILE
# ============================================================

def build_network_metadata(employee, ai_session, preferred_ai_service):

    browser = choose_browser(employee)

    destination_domain, ai_service, service_cfg = choose_destination(
        ai_session,
        employee,
        preferred_ai_service
    )

    if ai_session:

        client_type = choose_client_type(service_cfg)

    else:

        client_type = "Browser"

    archetype = choose_archetype(
        browser,
        client_type
    )

    tls = choose_tls(archetype)

    duration = choose_duration(archetype)

    requests = choose_requests(archetype)

    dns = choose_dns(archetype)

    upload = generate_upload(
        employee,
        ai_session
    )

    download = generate_download(
        upload,
        archetype
    )

    return {

        "browser_used": browser,

        "client_type": client_type,

        "ja4_archetype": archetype,

        "tls_version": tls,

        "destination_domain": destination_domain,

        "ai_service": ai_service,

        "session_duration_sec": duration,

        "requests": requests,

        "dns_queries": dns,

        "upload_kb": upload,

        "download_kb": download

    }


# ============================================================
# BUILD SESSION
# ============================================================

def generate_session(employee, day, timestamp, preferred_ai_service):
    """
    Build a single session record.

    `timestamp` is supplied by the caller (generated up front,
    per-day, in increasing order with realistic gaps) rather
    than being sampled independently here.

    `preferred_ai_service` is this employee's default AI tool,
    used to bias AI-session destination selection.
    """

    ai_session = is_ai_session(employee)

    network = build_network_metadata(
        employee,
        ai_session,
        preferred_ai_service
    )

    session = {

        # -----------------------
        # Session
        # -----------------------

        "session_id": session_id(),

        "employee_id": employee.employee_id,

        "department": employee.department,

        "role": employee.role,

        # -----------------------
        # Time
        # -----------------------

        "timestamp": timestamp,

        "date": timestamp.date(),

        "weekday": WEEKDAYS[
            timestamp.weekday()
        ],

        "hour": timestamp.hour,

        "after_hours": is_after_hours(
            timestamp,
            employee
        ),

        # -----------------------
        # Network
        # -----------------------

        "browser_used":
            network["browser_used"],

        "client_type":
            network["client_type"],

        "ja4_archetype":
            network["ja4_archetype"],

        "tls_version":
            network["tls_version"],

        "destination_domain":
            network["destination_domain"],

        "ai_service":
            network["ai_service"],

        "session_duration_sec":
            network["session_duration_sec"],

        "requests":
            network["requests"],

        "dns_queries":
            network["dns_queries"],

        "upload_kb":
            network["upload_kb"],

        "download_kb":
            network["download_kb"],

        # -----------------------
        # Context
        # -----------------------

        "vpn_used":
            vpn_used(employee),

        "session_type":
            "ai" if ai_session else "normal"

    }

    return session


# ============================================================
# EMPLOYEE SIMULATION
# ============================================================

for _, employee in employees.iterrows():

    logger.info(
        f"Generating sessions for {employee.employee_id}"
    )

    # Use employee-specific RNG for reproducibility
    random.Random(employee.behavior_seed)
    np.random.seed(employee.behavior_seed)

    # Assign this employee's default AI service once, up front,
    # so every AI session for this employee is biased toward it
    # instead of choosing independently each time.

    employee_preferred_ai = choose_preferred_ai_service()

    for day_index in range(NUM_DAYS):

        day = generate_day(day_index)

        weekday_name = WEEKDAYS[day.weekday()]

        # ----------------------------------------------
        # Weekend gating
        # ----------------------------------------------

        if not works_this_weekend_day(employee, weekday_name):

            # Employee does not work this weekend day at all
            continue

        daily_sessions = sessions_today(employee)

        if weekday_name in WEEKEND_WORK_PROBABILITY:

            # Employee is working a weekend day, but at reduced volume
            daily_sessions = max(
                1,
                int(round(daily_sessions * WEEKEND_SESSION_REDUCTION))
            )

        # Generate the full sequence of timestamps for the day
        # up front (increasing order, realistic gaps) instead of
        # sampling each session's timestamp independently.

        day_timestamps = generate_day_timestamps(
            employee,
            day,
            daily_sessions
        )

        for timestamp in day_timestamps:

            session = generate_session(
                employee,
                day,
                timestamp,
                employee_preferred_ai
            )

            sessions.append(session)

logger.info(
    f"Generated {len(sessions)} sessions."
)

# ============================================================
# CREATE DATAFRAME
# ============================================================

logger.info("Creating session DataFrame...")

sessions_df = pd.DataFrame(sessions)

# ============================================================
# SORT CHRONOLOGICALLY
# ============================================================

sessions_df.sort_values(
    by=["timestamp", "employee_id"],
    inplace=True
)

sessions_df.reset_index(
    drop=True,
    inplace=True
)

# ============================================================
# VALIDATION
# ============================================================

logger.info("Running validation checks...")

# ------------------------------------------------------------
# Duplicate Session IDs
# ------------------------------------------------------------

duplicate_sessions = sessions_df["session_id"].duplicated().sum()

if duplicate_sessions > 0:
    raise ValueError(
        f"Duplicate session IDs detected ({duplicate_sessions})"
    )

# ------------------------------------------------------------
# Missing Values
# ------------------------------------------------------------

missing_values = sessions_df.isnull().sum()

# ai_service is expected to be null for normal sessions
# preferred_ai_service can be null only if ai_services config is empty

allowed_nulls = {
    "ai_service",
}

for column, count in missing_values.items():

    if column in allowed_nulls:
        continue

    if count > 0:

        raise ValueError(
            f"{column} contains {count} missing values."
        )

# ------------------------------------------------------------
# Upload / Download
# ------------------------------------------------------------

if (sessions_df["upload_kb"] <= 0).any():

    raise ValueError(
        "Upload contains invalid values."
    )

if (sessions_df["download_kb"] <= 0).any():

    raise ValueError(
        "Download contains invalid values."
    )

# ------------------------------------------------------------
# Duration
# ------------------------------------------------------------

if (sessions_df["session_duration_sec"] <= 0).any():

    raise ValueError(
        "Invalid session duration."
    )

# ------------------------------------------------------------
# TLS Versions
# ------------------------------------------------------------

valid_tls = {

    "TLS1.2",

    "TLS1.3"

}

invalid_tls = sessions_df[
    ~sessions_df["tls_version"].isin(valid_tls)
]

if len(invalid_tls) > 0:

    raise ValueError(
        "Unknown TLS version detected."
    )

logger.info("Validation completed successfully.")

# ============================================================
# EXPORT CSV
# ============================================================

output_file = OUTPUT_DIR / "enterprise_sessions.csv"

sessions_df.to_csv(
    output_file,
    index=False
)

logger.info(
    f"Saved {output_file}"
)

# ============================================================
# DATASET STATISTICS
# ============================================================

statistics = {

    "total_sessions": int(len(sessions_df)),

    "employees": int(
        sessions_df["employee_id"].nunique()
    ),

    "days": NUM_DAYS,

    "average_sessions_per_employee":

        round(

            len(sessions_df)

            /

            sessions_df["employee_id"].nunique(),

            2

        ),

    "ai_sessions":

        int(

            (sessions_df["session_type"] == "ai").sum()

        ),

    "normal_sessions":

        int(

            (sessions_df["session_type"] == "normal").sum()

        ),

    "after_hours_sessions":

        int(

            sessions_df["after_hours"].sum()

        ),

    "weekend_sessions":

        int(

            sessions_df["weekday"].isin(["Saturday", "Sunday"]).sum()

        ),

    "vpn_sessions":

        int(

            sessions_df["vpn_used"].sum()

        ),

    "average_upload_kb":

        round(

            sessions_df["upload_kb"].mean(),

            2

        ),

    "average_download_kb":

        round(

            sessions_df["download_kb"].mean(),

            2

        ),

    "average_duration_sec":

        round(

            sessions_df["session_duration_sec"].mean(),

            2

        ),

    "average_requests":

        round(

            sessions_df["requests"].mean(),

            2

        )

}

stats_file = OUTPUT_DIR / "session_statistics.json"

with open(
    stats_file,
    "w",
    encoding="utf-8"
) as f:

    json.dump(

        statistics,

        f,

        indent=4

    )

logger.info(
    f"Saved {stats_file}"
)

# ============================================================
# SUMMARY
# ============================================================

print()

print("=" * 80)

print("ENTERPRISE SESSION GENERATION COMPLETED")

print("=" * 80)

print()

print(f"Employees                 : {statistics['employees']}")

print(f"Sessions                  : {statistics['total_sessions']}")

print(f"Average Sessions/Employee : {statistics['average_sessions_per_employee']}")

print(f"AI Sessions               : {statistics['ai_sessions']}")

print(f"Normal Sessions           : {statistics['normal_sessions']}")

print(f"After Hours Sessions      : {statistics['after_hours_sessions']}")

print(f"Weekend Sessions          : {statistics['weekend_sessions']}")

print(f"VPN Sessions              : {statistics['vpn_sessions']}")

print(f"Average Upload (KB)       : {statistics['average_upload_kb']}")

print(f"Average Download (KB)     : {statistics['average_download_kb']}")

print(f"Average Duration (sec)    : {statistics['average_duration_sec']}")

print()

print(f"CSV Saved      : {output_file}")

print(f"Statistics     : {stats_file}")

print()

print("=" * 80)

logger.info("Session generation completed successfully.")