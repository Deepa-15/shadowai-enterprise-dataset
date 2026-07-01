# ShadowAI-Enterprise Dataset

### A Privacy-Preserving Synthetic Enterprise Dataset for Shadow AI Detection and Digital Forensics

## Overview

Employees at virtually every organisation routinely paste source code, customer data, financial documents, and internal strategies into public large language models (LLMs) — without IT visibility. When an incident is eventually traced back to an AI service, investigators have no established forensic methodology for reconstructing *who* sent *what* to *which* service, *when*, and with what *intent*.

This dataset is designed to support research into forensic attribution of Shadow AI usage using enterprise network metadata. It simulates a realistic 500-employee enterprise over 30 days and includes:


- **191,370** network sessions generated from behaviorally-varied employee profiles
- **43** injected Shadow AI violation events across **7 distinct attack scenarios**
- A **privacy-preserving three-view schema** — the anomaly detector never sees content-level fields, mirroring what a real non-intercepting enterprise proxy log exposes
- Ground-truth labels held in a **physically separate file**, inaccessible to any detection stage

This dataset is the foundation of a larger forensic pipeline targeting **post-hoc attribution** of unauthorised LLM usage from network metadata alone — without payload inspection or TLS decryption.

---

## Dataset Statistics

| Metric | Value |
|---|---|
| Employees | 500 |
| Departments | 6 (Engineering, Marketing, Sales, Finance, HR, Legal) |
| Simulation period | 30 days (Jan 2026) |
| Total sessions | 191,370 |
| Normal sessions | 191,327 |
| Shadow AI violation sessions | 43 (0.02%) |
| Violation employees | 40 |
| Active scenarios | 7 of 9 |

**Violation risk distribution**

| Risk Tier | Count |
|---|---|
| Critical | 16 |
| High | 5 |
| Medium | 22 |

**Violation scenario distribution**

| Scenario | ID | Count |
|---|---|---|
| Source Code Exfiltration | SCN001 | 3 |
| PII Leakage | SCN002 | 5 |
| Credential Leakage | SCN004 | 2 |
| Negligent Bulk Paste | SCN005 | 13 |
| Pre-Resignation Bulk Harvesting | SCN007 | 6 |
| Shadow Tool Hopping | SCN008 | 5 |
| Unsanctioned Anonymised Access | SCN009 | 9 |

---

## Project Structure

```
shadow_ai_dataset/
│
├── config/                         # All generation parameters — no hardcoded magic numbers
│   ├── departments.json            # 6 departments, roles, behavioral baselines, risk weights
│   ├── ai_services.json            # 5 LLM services with domain, provider, SDK/browser split
│   ├── resources.json              # 11 enterprise resource types with sensitivity levels
│   ├── scenarios.json              # 9 Shadow AI violation scenarios (SCN001–SCN009)
│   └── network_profiles.json       # JA4 archetypes, TLS distributions, request/DNS ranges
│
├── generators/
│   ├── employee_generator.py       # Stage 1: generates employees.csv (500 profiles)
│   ├── session_generator.py        # Stage 2: generates enterprise_sessions.csv (191,370 rows)
│   └── violation_generator.py      # Stage 3: injects violations, produces all five output files
│
├── utils/
│   └── validation.py               # Shared validation utilities
│
├── outputs/                        # Generated at runtime — not committed to git
│   ├── employees.csv               # Static employee profiles
│   ├── enterprise_sessions.csv     # Master session table (all 191,370 rows, all columns)
│   ├── detector_view.csv           # Content-free subset — fed to Isolation Forest ONLY
│   ├── investigator_view.csv       # Enriched subset — opened ONLY after a flag is raised
│   └── ground_truth.csv            # Labels and violation types — used for evaluation ONLY
│
├── logs/                           # Generation logs (auto-created, not committed)
├── main.py                         # Orchestration entry point
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Dataset Schema

### Five-file architecture

The dataset enforces a strict **content-free detection boundary** through physical file separation. No single file contains both the data visible to the detector and the ground-truth labels.

```
employees.csv
      │
      │ employee_id
      ▼
enterprise_sessions.csv  (master — all columns)
      │
      ├──────────► detector_view.csv       (Isolation Forest sees this ONLY)
      │
      ├──────────► investigator_view.csv   (opened post-flag for evidence chain)
      │
      └──────────► ground_truth.csv        (evaluation ONLY — never reaches the detector)
```

---

### `employees.csv`
Permanent behavioral profiles. Generated once. Used as input to session generation.

| Column | Description |
|---|---|
| `employee_id` | Unique identifier (EMP0001 – EMP0500) |
| `department` | Engineering / HR / Finance / Legal / Marketing / Sales |
| `role` | Job title within department |
| `seniority` | Junior / Mid / Senior |
| `work_start_hour` | Typical shift start (with ±1h personal offset) |
| `work_end_hour` | Typical shift end |
| `primary_device` | Device identifier |
| `device_type` | Corporate Laptop / Corporate Desktop |
| `operating_system` | Windows 11 / Windows 10 / Ubuntu 22.04 |
| `preferred_browser` | Chrome / Edge / Firefox |
| `allowed_browsers` | All browsers this employee may realistically use |
| `ai_affinity` | Probability of AI service usage per session |
| `avg_sessions_per_day` | Personal session-count baseline |
| `avg_upload_kb` | Personal upload-size baseline |
| `vpn_usage_probability` | Likelihood of VPN being active |
| `department_risk` | Static risk weight for this department |

---

### `enterprise_sessions.csv`
The master session table. One row per network session. All columns present.

**Identity** — `session_id`, `employee_id`, `department`, `timestamp`

**Network metadata** — `destination_domain`, `destination_url`, `ai_service`, `protocol`, `tls_version`, `ja4_archetype`, `client_type`

**Traffic statistics** — `bytes_sent`, `bytes_received`, `session_duration_sec`, `request_count`, `dns_query_count`

**Behavioural context** — `working_hours`, `vpn_enabled`, `hour_of_day`, `day_of_week`, `weekend_flag`

**Resource context** — `resource_accessed`, `resource_sensitivity`, `minutes_since_resource`

**Scenario metadata** — `session_type`, `scenario_id`, `scenario_name`

> `session_type` is one of `normal`, `ai_normal`, or `shadow_ai_violation`.
> For normal sessions: `resource_accessed = NULL`, `resource_sensitivity = NULL`, `minutes_since_resource = -1`, `scenario_id = NULL`.

---

### `detector_view.csv`
Derived from `enterprise_sessions.csv`. **The only file visible to the anomaly detector.**

Contains: `session_id`, `employee_id`, `department`, `timestamp`, `hour_of_day`, `day_of_week`, `weekend_flag`, `working_hours`, `vpn_enabled`, `destination_domain`, `ja4_archetype`, `client_type`, `bytes_sent`, `bytes_received`, `session_duration_sec`, `request_count`, `dns_query_count`, `upload_download_ratio`

**Intentionally excluded:** `destination_url`, `ai_service`, `resource_accessed`, `resource_sensitivity`, `scenario_id`, `scenario_name`, labels, risk scores.

> `destination_domain` is included because it is observable via DNS resolution and TLS SNI — raw network metadata, not content inspection. `ai_service` (human-readable service label) is excluded because it represents semantic interpretation, not raw network data.

---

### `investigator_view.csv`
Opened **only after** a session is flagged by the detector. Used for timeline reconstruction, evidence chain construction, and LLM report generation.

Contains: `session_id`, `destination_url`, `ai_service`, `resource_accessed`, `resource_sensitivity`, `minutes_since_resource`, `scenario_name`

---

### `ground_truth.csv`
Used exclusively for Stage 9 evaluation. **Never reaches any detection or scoring stage.**

Contains: `session_id`, `label`, `violation_type`, `expected_risk`, `trigger_reason`

---

## Violation Scenario Library

Nine scenarios are defined in `config/scenarios.json`. Each specifies applicable departments, upload-size ranges, after-hours probability, allowed AI services, client type, and expected risk tier.

| ID | Name | Signal tested |
|---|---|---|
| SCN001 | Source Code Exfiltration | Large upload from Engineering after repo access |
| SCN002 | PII Leakage | Sensitive HR/Sales resource → AI upload |
| SCN003 | Financial Data Leakage | Finance report → AI upload |
| SCN004 | Credential Leakage | Small upload (API keys/config), high severity |
| SCN005 | Negligent Bulk Paste | Large paste, no clear resource trigger |
| SCN006 | Low-and-Slow Exfiltration | Same volume split across 3–6 sub-threshold sessions |
| SCN007 | Pre-Resignation Bulk Harvesting | Broad resource diversity in short time window |
| SCN008 | Shadow Tool Hopping | Same data sent to 2+ distinct AI services |
| SCN009 | Unsanctioned Anonymised Access | Off-hours + VPN, no resource trigger at all |

SCN006 and SCN008 are **multi-session scenarios** — a single incident spans multiple rows in `enterprise_sessions.csv`, all sharing one `scenario_id`.

---

## Behavioral Modeling

Employee behavior is generated using **three hierarchical variance layers** to ensure Isolation Forest learns deviation from *individual* baselines, not just department-level averages:

1. **Department baseline** — each department has characteristic session counts, upload sizes, AI affinity, and working-hour ranges defined in `config/departments.json`.
2. **Personal offset** — each employee receives a permanent individual offset sampled from a scaled normal distribution (`std = range_width / 6`) at generation time. Two Software Engineering employees behave similarly, but not identically.
3. **Session jitter** — each session adds independent random variation in timing, duration, bytes, and request count.

---

## JA4 Archetypes

Rather than storing fabricated hash strings, this dataset uses **named TLS client archetypes** that reflect genuine behavioral differences between client types:

| Archetype | Meaning |
|---|---|
| `Browser_Chrome` | Chrome TLS stack (cipher suite, extension set, ALPN) |
| `Browser_Edge` | Edge TLS stack |
| `Browser_Firefox` | Firefox TLS stack |
| `SDK_OpenAI` | OpenAI Python SDK TLS behavior |
| `SDK_Python` | Generic `requests`/`httpx` client |
| `SDK_Curl` | curl command-line client |

Browser and SDK archetypes differ in cipher-suite count, extension presence (GREASE, ALPN h2), session duration distribution, and upload/download ratio — making JA4 a genuine discriminating feature rather than arbitrary metadata.

---

## Setup and Usage

### Requirements

- Python 3.10 or higher
- See `requirements.txt`

### Install

```bash
git clone https://github.com/YOUR_USERNAME/shadow_ai_dataset.git
cd shadow_ai_dataset
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

### Generate the dataset

`main.py` is the single entry point that runs all three stages in order.

```bash
# Full pipeline — runs all three stages (recommended)
python main.py
```

You can also run individual stages if you need to re-run only part of the pipeline:

```bash
python main.py --stage 1    # employees only
python main.py --stage 2    # sessions only  (requires employees.csv)
python main.py --stage 3    # violations only (requires enterprise_sessions.csv)
```

Stages 2 and 3 will exit with a clear error message if their required input files are missing, rather than failing silently.

All runs are deterministic at `SEED = 42`. Re-running with unchanged `config/` files produces identical output.

**Expected outputs after a full run:**

```
outputs/
├── employees.csv                   (~71 KB)    500 employee profiles
├── enterprise_sessions.csv         (~38 MB)    191,370 sessions, all columns
├── detector_view.csv               (~35 MB)    content-free — Isolation Forest input
├── investigator_view.csv           (~16 KB)    43 rows — flagged sessions only
├── ground_truth.csv                (~41 MB)    labels — evaluation only
├── employee_statistics.json                    generation summary
├── session_statistics.json                     session-level summary
├── statistics.json                             violation-level summary
└── integrity_report.json                       cross-file row-count verification
```

**Console output (full pipeline)**

```
======================================================================
  ShadowAI-Enterprise Dataset Generator
======================================================================
  Base directory : D:\shadow_ai_dataset
  Outputs        : D:\shadow_ai_dataset\outputs

======================================================================
  STAGE 1 — Employee Generation
======================================================================
  ...
  Stage 1 completed in 3.2s
  ✓  employees.csv

======================================================================
  STAGE 2 — Session Generation
======================================================================
  ...
  Stage 2 completed in 47.8s
  ✓  enterprise_sessions.csv

======================================================================
  STAGE 3 — Violation Injection
======================================================================
  ...
  Stage 3 completed in 112.4s
  ✓  detector_view.csv
  ✓  investigator_view.csv
  ✓  ground_truth.csv

======================================================================
  ALL STAGES COMPLETED
======================================================================
  Total time : 163.4s

  Output files
  ✓  employees.csv                                  0.1 MB
  ✓  enterprise_sessions.csv                       38.0 MB
  ✓  detector_view.csv                             34.8 MB
  ✓  investigator_view.csv                          0.0 MB
  ✓  ground_truth.csv                             41.2 MB
```

### Downstream pipeline

The dataset is designed as Stage 1 input to a full Shadow AI forensic pipeline:

```
Stage 1  Synthetic Dataset Generation   ← this repo
Stage 2  Feature Engineering            detector_view.csv → ML features
Stage 3  Data Preprocessing             StandardScaler, encoding
Stage 4  Anomaly Detection              Isolation Forest (contamination = 0.03–0.05)
Stage 5  User Attribution & Timeline    flag → merge employee + temporal context
Stage 6  Intent Classification          routine / negligent / deliberate
Stage 7  Risk Scoring                   weighted formula (anomaly + volume + intent + timing)
Stage 8  Evidence Chain + LLM Report    investigator_view → Claude API → PDF
Stage 9  Evaluation                     ground_truth.csv → precision / recall / F1 / ROC-AUC
```

Stages 2–9 consume only `detector_view.csv` until a session is flagged, at which point `investigator_view.csv` is opened for that session only. `ground_truth.csv` is read exclusively by Stage 9.

---

## Reproducibility

| Parameter | Value |
|---|---|
| Random seed | 42 |
| Employees | 500 |
| Simulation days | 30 |
| Start date | 2026-01-05 |
| Violation rate | ~0.02% |
| Python version tested | 3.12 |

All three generators are deterministic given the same seed and config files. The config files are fully version-controlled; changing any parameter in `config/` produces a different but reproducible dataset.

---

## Authors

**Deepa Gadamsetty** — Research Intern, Shadow AI Forensics Project, 
**Gurleen Kaur** — Research Intern, Shadow AI Forensics Project

Information Security and Forensics and Cyber Resilience (ISFCR) Lab
Department of Computer Science and Engineering
PES University, Bengaluru

*Internship Guide:* Dr. Sapna VM

---

## License

This project is currently intended for academic and educational purposes.
The dataset is entirely synthetic. No real employee data, network traffic, or enterprise systems were used in its generation.
