# ShadowAI-Enterprise Dataset

> **A Privacy-Preserving Synthetic Enterprise Dataset for Shadow AI Detection and Digital Forensics**

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Dataset](https://img.shields.io/badge/Dataset-Synthetic-success.svg)
![License](https://img.shields.io/badge/License-Academic-lightgrey.svg)
![Status](https://img.shields.io/badge/Status-Completed-brightgreen.svg)

---

# Overview

Shadow AI refers to the unauthorized use of public Large Language Models (LLMs) such as ChatGPT, Claude, Gemini, and Copilot for enterprise work without organizational approval or visibility.

Employees frequently upload:

- Source code
- Personally Identifiable Information (PII)
- Financial reports
- API keys
- Internal business documents
- Customer information

to public AI services.

Because modern enterprise traffic is encrypted, traditional security tools often observe only network metadata rather than payload contents. This makes detecting and investigating Shadow AI usage a challenging cybersecurity and digital forensics problem.

This project presents a **privacy-preserving synthetic enterprise dataset** that enables researchers to study Shadow AI detection using **network metadata only**, without requiring TLS decryption or payload inspection.

The repository simulates realistic enterprise behavior, injects behaviorally consistent Shadow AI violations, and produces multiple datasets for anomaly detection, forensic investigation, and evaluation.

---

# Project Goals

The project was designed around four primary objectives:

- Generate realistic enterprise network traffic for AI and non-AI usage.
- Simulate multiple Shadow AI violation scenarios without exposing sensitive content.
- Separate detector-visible features from investigator-only evidence.
- Provide complete ground truth for evaluating anomaly detection algorithms.

---

# Key Features

## Enterprise Simulation

- Simulates a 500-employee enterprise environment
- Generates approximately 191,000 network sessions over 30 simulated days
- Six organizational departments
- Realistic employee behavior variation
- Individual behavioral profiles

---

## Shadow AI Violation Generation

- Nine configurable Shadow AI scenarios
- Single-session and coordinated multi-session attacks
- Behavior-driven employee selection
- Risk-aware scenario assignment
- Traffic-shape modification
- Network consistency enforcement

---

## Privacy-Preserving Architecture

Unlike traditional datasets, the detector never receives violation labels or semantic information.

The project automatically produces three separate datasets:

- **Detector View** — observable network metadata only
- **Investigator View** — forensic metadata for analyst investigation
- **Ground Truth** — labels reserved exclusively for evaluation

This separation closely reflects how enterprise Security Operations Centers (SOCs) operate in practice.

---

## Digital Forensics Support

Every injected violation contains investigator metadata including:

- Scenario ID
- Scenario Name
- Risk Level
- Trigger Reason
- Resource Accessed
- Resource Sensitivity

This allows complete reconstruction of Shadow AI incidents after anomaly detection.

---

## Reproducibility

The complete generation pipeline is deterministic.

Using identical configuration files and random seeds produces identical datasets, enabling reproducible cybersecurity experiments.

---

# Dataset Statistics

| Metric | Value |
|----------|------:|
| Employees | 500 |
| Departments | 6 |
| Simulation Period | 30 Days |
| Total Sessions | 191,370 |
| Violation Sessions | 43 |
| Violation Employees | 40 |
| Active Shadow AI Scenarios | 7 |
| Violation Rate | ~0.02% |

---

# Why this Dataset?

Existing public cybersecurity datasets primarily focus on:

- Malware
- Phishing
- Intrusion Detection
- Network Attacks
- Insider Threats

Very few datasets model **Shadow AI usage**, and almost none preserve the separation between:

- observable network metadata,
- investigator evidence,
- and evaluation labels.

This project attempts to bridge that gap by providing a modular dataset specifically designed for Shadow AI detection and digital forensic research.
---

# Project Architecture

The project follows a modular three-stage data generation pipeline. Each stage produces an independent dataset that becomes the input for the next stage.

Rather than generating Shadow AI traffic directly, the project first creates a realistic enterprise environment and then injects carefully designed Shadow AI violations into existing AI sessions.

This approach preserves employee behavior, network realism, and enterprise context while producing labeled cybersecurity data for research.

---

# High-Level Architecture

```
                         ┌────────────────────────────┐
                         │     Configuration Files    │
                         │────────────────────────────│
                         │ departments.json           │
                         │ ai_services.json           │
                         │ resources.json            │
                         │ scenarios.json            │
                         │ network_profiles.json     │
                         └──────────────┬─────────────┘
                                        │
                                        ▼

                     ┌───────────────────────────────┐
                     │ Stage 1 — Employee Generator  │
                     └──────────────┬────────────────┘
                                    │
                                    ▼
                          employees.csv
                                    │
                                    ▼

                     ┌───────────────────────────────┐
                     │ Stage 2 — Session Generator   │
                     └──────────────┬────────────────┘
                                    │
                                    ▼
                     enterprise_sessions.csv
                                    │
                                    ▼

                   ┌──────────────────────────────────┐
                   │ Stage 3 — Violation Generator    │
                   └──────────────┬───────────────────┘
                                  │
                                  ▼
                 enterprise_sessions_enriched.csv
                                  │
        ┌───────────────┬──────────┴──────────┬───────────────┐
        ▼               ▼                     ▼               ▼
 detector_view.csv  investigator_view.csv  ground_truth.csv  statistics.json
                                              │
                                              ▼
                                     integrity_report.json
```

---

# Generation Pipeline

The dataset is generated in three sequential stages.

---

## Stage 1 — Employee Generation

The employee generator creates realistic enterprise employee profiles.

Each employee receives:

- Department
- Role
- Seniority
- Device profile
- Browser preferences
- Working hours
- AI affinity
- Upload baseline
- Session baseline
- VPN probability
- Behavioral seed

The output of this stage is:

```

employees.csv

```

This dataset remains static and serves as the behavioral foundation for all subsequent stages.

---

## Stage 2 — Enterprise Session Generation

The session generator simulates approximately one month of enterprise network activity.

Sessions include:

- Web browsing
- Internal enterprise traffic
- Cloud services
- Legitimate AI usage
- VPN activity
- DNS queries
- TLS metadata
- JA4 archetypes

Every generated session belongs to one employee and reflects that employee's behavioral profile.

The output of this stage is:

```

enterprise_sessions.csv

```

At this point, **all sessions are legitimate**.

No Shadow AI violations have been injected yet.

---

## Stage 3 — Shadow AI Violation Generation

The violation generator transforms a small subset of legitimate AI sessions into realistic Shadow AI incidents.

Unlike random data modification, violations are injected while maintaining:

- Employee behavior
- Network consistency
- Session chronology
- Enterprise resource context
- TLS characteristics
- Browser / SDK consistency

The generator produces a fully labeled enterprise dataset suitable for cybersecurity research.

---

# Privacy-Preserving Data Flow

One of the key design principles of this project is strict separation between detection data and evaluation data.

```
enterprise_sessions_enriched.csv
                 │
                 │
      ┌──────────┼──────────────┐
      │          │              │
      ▼          ▼              ▼

detector_view  investigator_view  ground_truth

```

Each dataset serves a different purpose.

### Detector View

Visible to the anomaly detection algorithm.

Contains only network-observable metadata.

Examples:

- destination_domain
- upload_kb
- download_kb
- JA4 archetype
- TLS version
- DNS queries
- upload_download_ratio

No labels or investigator metadata are exposed.

---

### Investigator View

Opened only **after** the detector flags suspicious activity.

Contains:

- AI service
- Resource accessed
- Resource sensitivity
- Trigger reason
- Risk
- Scenario information

This represents the information available to a digital forensic analyst during incident response.

---

### Ground Truth

Reserved exclusively for evaluation.

Contains:

- Violation labels
- Scenario IDs
- Risk levels

This dataset is never visible to the anomaly detector.

---

# Modular Design

Each stage is independent.

```
Employee Generator
        │
        ▼
employees.csv

Session Generator
        │
        ▼
enterprise_sessions.csv

Violation Generator
        │
        ▼
enterprise_sessions_enriched.csv

Export Pipeline
        │
        ▼
Detector View
Investigator View
Ground Truth
Statistics

Integrity Checker
        │
        ▼
integrity_report.json
```

This modular design allows future work to replace any stage independently.

For example:

- Real enterprise network traffic can replace the synthetic session generator.
- Additional Shadow AI scenarios can be added without changing earlier stages.
- Different anomaly detection models can consume the detector view without modifying the dataset generation pipeline.

---

# Design Principles

The project follows five core design principles.

### Behavioral Realism

Employees exhibit consistent but non-identical behavior based on department, personal offsets, and session-level randomness.

---

### Privacy Preservation

The detector never receives semantic information or violation labels.

---

### Modularity

Each generation stage can be modified independently.

---

### Reproducibility

All outputs are deterministic using fixed random seeds.

---

### Research Focus

The generated datasets are specifically designed for:

- Shadow AI Detection
- Insider Threat Research
- Digital Forensics
- Explainable Anomaly Detection
- Security Operations (SOC) Research
---

# Shadow AI Violation Generator

The Shadow AI Violation Generator is the core component of this project.

Rather than generating malicious traffic from scratch, it transforms a small subset of legitimate enterprise AI sessions into realistic Shadow AI incidents while preserving employee behavior, network characteristics, and enterprise context.

The generator is entirely configuration-driven and operates using deterministic random seeds, making every generated dataset fully reproducible.

The complete violation generation pipeline consists of eight logical modules.

---

# Module 1 — Configuration & Dataset Preparation

The generator begins by loading all configuration files required for dataset generation.

These include:

- `departments.json`
- `resources.json`
- `ai_services.json`
- `network_profiles.json`
- `scenarios.json`

These configuration files define:

- enterprise departments
- employee behavior
- AI service mappings
- enterprise resources
- TLS / JA4 profiles
- Shadow AI scenarios

The generator then loads:

- employees.csv
- enterprise_sessions.csv

Before any modifications are made, comprehensive validation is performed to verify:

- required configuration fields
- valid probability distributions
- department consistency
- AI service mappings
- dataset schema
- duplicate IDs
- missing values

Generation stops immediately if any inconsistency is detected.

---

# Module 2 — Behaviour-Based Employee Selection

Unlike random anomaly injection, employees are selected according to behavioral risk.

Each employee receives a Shadow AI Propensity Score based on:

- AI affinity
- average upload volume
- average sessions per day
- behavioral profile
- department characteristics

Higher propensity scores increase the probability that an employee will be selected for a Shadow AI scenario.

This produces realistic distributions instead of uniformly random violations.

---

# Module 3 — Scenario Assignment

Each selected employee is assigned exactly one Shadow AI scenario.

The assignment process respects:

- department restrictions
- scenario probabilities
- deterministic randomness

Examples include:

| Department | Possible Scenarios |
|------------|-------------------|
| Engineering | Source Code Exfiltration, Tool Hopping |
| Finance | Financial Data Leakage |
| HR | PII Leakage |
| Marketing | Negligent Bulk Paste |
| Any Department | Unsanctioned Personal Access |

Scenario configuration is completely externalized into `scenarios.json`.

Adding or modifying scenarios requires changing configuration rather than application logic.

---

# Module 4 — Session Selection

After assigning a scenario, the generator identifies which existing AI sessions should become violations.

Two categories of violations are supported.

## Single-Session Violations

Only one enterprise AI session is modified.

Examples include:

- Source Code Exfiltration
- Financial Data Leakage
- Credential Leakage
- PII Leakage
- Negligent Bulk Paste
- Unsanctioned Personal Access

---

## Multi-Session Violations

Several coordinated sessions together represent one Shadow AI incident.

### Low-and-Slow Exfiltration

A sensitive resource is gradually uploaded across multiple sessions while remaining below obvious upload thresholds.

Characteristics:

- multiple sessions
- chronological spacing
- gradual uploads
- same resource context

---

### Shadow Tool Hopping

Employees repeatedly use multiple AI platforms during a single incident.

Characteristics:

- multiple AI services
- coordinated timing
- different destination domains
- consistent resource context

---

# Module 5 — Violation Injection

Once sessions are selected, they are transformed into realistic Shadow AI violations.

The generator modifies:

### AI Service

Normal AI sessions are redirected to scenario-appropriate AI services.

---

### Destination Domain

The destination domain is updated to match the selected AI platform.

---

### Enterprise Resource

Relevant enterprise resources are attached to the violation.

Examples include:

- Source Code
- Financial Reports
- HR Records
- Credentials
- Customer Data

Each resource includes a predefined sensitivity level.

---

### Upload Behaviour

Upload size is generated using scenario-specific ranges.

Examples:

- Credential Leakage → very small uploads
- Source Code Exfiltration → large uploads
- Negligent Bulk Paste → moderate uploads

---

### Download Behaviour

Download size is generated proportionally to upload volume using configurable ratios.

---

### Traffic Shape Realism

Rather than modifying upload size alone, the generator automatically adjusts:

- session duration
- HTTP request count
- DNS query count

This maintains statistical consistency between traffic volume and session characteristics.

---

### Network Consistency

TLS metadata remains internally consistent.

The generator preserves:

- JA4 archetypes
- TLS versions
- Browser / SDK relationships
- VPN behavior

This prevents unrealistic combinations of network metadata.

---

### Investigator Metadata

Each violation receives additional forensic metadata.

Generated fields include:

- scenario_id
- scenario_name
- risk
- trigger_reason
- resource_accessed
- resource_sensitivity
- is_violation

This information is intentionally excluded from the detector dataset.

---

# Module 6 — Validation

After injection, every generated violation is validated.

Validation includes:

### Dataset Validation

- required columns
- duplicate IDs
- employee references

---

### Scenario Validation

- department constraints
- AI service constraints
- client type consistency

---

### Metadata Validation

Checks that every violation contains:

- scenario ID
- scenario name
- risk
- trigger reason

Resource metadata is validated according to scenario requirements.

---

### Multi-Session Validation

Special validation is performed for coordinated attacks.

Examples:

- unique AI services for Tool Hopping
- chronological ordering
- resource consistency
- session count verification

---

### Resource Validation

Enterprise resources referenced by violations are verified against the configuration files.

---

# Module 7 — Export Pipeline

Once validation completes successfully, the generator automatically produces multiple derived datasets.

## enterprise_sessions_enriched.csv

The complete master dataset containing all enterprise sessions together with injected Shadow AI violations.

---

## detector_view.csv

Contains only observable network metadata.

This is the only dataset consumed by anomaly detection algorithms.

Semantic information such as:

- AI service
- resources
- scenario IDs
- risk levels

is intentionally removed.

---

## investigator_view.csv

Contains only violation sessions together with investigator metadata.

Used for digital forensic analysis after suspicious sessions have been detected.

---

## ground_truth.csv

Contains complete labels for evaluating anomaly detection performance.

Used only during model evaluation.

---

## statistics.json

Automatically generated summary statistics including:

- scenario distribution
- department distribution
- violation count
- risk distribution

---

# Module 8 — Integrity Verification

The final stage verifies that all exported datasets are internally consistent.

Checks include:

- successful exports
- row-count consistency
- detector privacy compliance
- ground truth completeness
- investigator dataset consistency
- statistics verification

A final `integrity_report.json` summarizes the verification results.

---

# Design Philosophy

The violation generator was designed around five guiding principles.

### Behaviour-Driven

Violations emerge from realistic employee behavior rather than random insertion.

---

### Configuration-Driven

Enterprise policies, scenarios, AI services, and resources are defined entirely through configuration files.

---

### Privacy-Preserving

The detector never receives semantic or investigator-only information.

---

### Reproducible

Identical configuration files and seeds always generate identical datasets.

---

### Modular

Each module can be extended independently without affecting the overall generation pipeline.

config/

generators/

outputs/
---

# Generated Datasets

The complete pipeline automatically generates multiple datasets, each designed for a specific stage of the Shadow AI detection workflow.

Rather than storing every piece of information in a single file, the project separates data according to its intended purpose.

This mirrors real enterprise security operations, where detection systems, investigators, and evaluation frameworks have access to different information.

---

# Dataset Overview

| Dataset | Purpose | Used By |
|----------|---------|---------|
| employees.csv | Enterprise employee profiles | Session Generator |
| enterprise_sessions.csv | Legitimate enterprise traffic | Violation Generator |
| enterprise_sessions_enriched.csv | Complete enterprise dataset with injected Shadow AI violations | Master Dataset |
| detector_view.csv | Privacy-preserving network metadata | Anomaly Detector |
| investigator_view.csv | Forensic evidence for confirmed violations | Security Analysts |
| ground_truth.csv | Labels for model evaluation | Research & Evaluation |
| statistics.json | Dataset summary statistics | Reporting |
| integrity_report.json | Dataset integrity verification | Validation Pipeline |

---

# 1. employees.csv

This dataset represents the simulated enterprise workforce.

Each employee is assigned realistic behavioural characteristics that remain consistent throughout the simulation.

Information includes:

- Employee ID
- Department
- Role
- Behaviour profile
- AI affinity
- VPN usage probability
- Upload baseline
- Session baseline
- Behaviour seed

This dataset serves as the behavioural foundation for enterprise traffic generation.

---

# 2. enterprise_sessions.csv

This dataset contains legitimate enterprise network traffic before any Shadow AI violations are introduced.

Sessions include:

- Internal enterprise traffic
- Normal web browsing
- Cloud services
- Legitimate AI usage
- DNS activity
- TLS metadata
- JA4 fingerprints
- Upload and download statistics

Every session is linked to an employee profile, allowing realistic behavioural variation across the organization.

At this stage, **all sessions represent normal enterprise behaviour**.

---

# 3. enterprise_sessions_enriched.csv

This is the master dataset generated after Shadow AI violation injection.

It contains:

- All legitimate enterprise sessions
- Injected Shadow AI violations
- Network metadata
- Behavioural information
- Investigator metadata
- Ground truth labels

This dataset represents the complete simulated enterprise environment and serves as the source for all exported datasets.

---

# 4. detector_view.csv

This dataset is designed for anomaly detection algorithms.

It intentionally contains **only network-observable information**.

Included examples:

- Destination domain
- Upload size
- Download size
- Upload/download ratio
- Session duration
- TLS version
- JA4 archetype
- DNS queries
- Browser and VPN behaviour

The following information is intentionally removed:

- Violation labels
- Scenario IDs
- Risk levels
- Trigger reasons
- Enterprise resources
- Resource sensitivity
- AI service names

This prevents information leakage during model training and evaluation.

---

# 5. investigator_view.csv

This dataset represents the information available to a digital forensic analyst **after** suspicious activity has been detected.

Unlike the detector view, investigator view contains rich contextual information.

Examples include:

- Scenario ID
- Scenario Name
- Risk Level
- Trigger Reason
- Resource Accessed
- Resource Sensitivity
- AI Service

Only violation sessions appear in this dataset.

Its purpose is incident investigation rather than anomaly detection.

---

# 6. ground_truth.csv

This dataset contains the complete labels for every enterprise session.

It includes:

- Violation status
- Scenario ID
- Scenario Name
- Risk level

Ground truth is reserved exclusively for evaluation.

It should **never** be used during anomaly detection training or inference.

Instead, it is used to calculate:

- Precision
- Recall
- F1 Score
- ROC-AUC
- Confusion Matrix
- Per-scenario detection performance

---

# 7. statistics.json

Automatically generated summary statistics describing the generated dataset.

Examples include:

- Total sessions
- Violation sessions
- Violation employees
- Scenario distribution
- Department distribution
- Risk distribution

These statistics help verify that the generated dataset matches the intended enterprise behaviour.

---

# 8. integrity_report.json

The final output of the generation pipeline.

This report verifies:

- Successful dataset export
- Detector view privacy compliance
- Ground truth completeness
- Investigator dataset consistency
- Statistics consistency
- Row-count validation

Generation is considered successful only when every integrity check passes.

---

# Privacy-Preserving Dataset Design

One of the primary design goals of this project is separating the information available to different stages of the detection pipeline.

```
                   enterprise_sessions_enriched.csv
                                  │
        ┌─────────────────────────┼─────────────────────────┐
        │                         │                         │
        ▼                         ▼                         ▼

 detector_view.csv      investigator_view.csv      ground_truth.csv

 Network Metadata       Investigation Data         Evaluation Labels

      ↓                        ↓                        ↓

 Isolation Forest       Security Analyst        Performance Metrics
 Autoencoder            Incident Response       Precision / Recall
 One-Class SVM          Timeline Analysis       ROC-AUC
```

This separation prevents information leakage while supporting realistic anomaly detection and digital forensic workflows.

---

# Dataset Design Philosophy

The generated datasets follow four fundamental principles.

### Behavioural Consistency

Employee behaviour remains consistent throughout the simulation.

---

### Privacy Preservation

Only observable network metadata is exposed to anomaly detection algorithms.

---

### Explainability

Every injected violation contains sufficient metadata to reconstruct the complete incident.

---

### Reproducibility

All datasets are generated deterministically using fixed configuration files and random seeds.

---

# Installation

## Prerequisites

The project was developed using:

- Python 3.10+
- pandas
- numpy
- pathlib
- json
- logging

---

## Clone the Repository

```bash
git clone https://github.com/<your-username>/shadow-ai-enterprise-dataset.git

cd shadow-ai-enterprise-dataset
```

---

## Install Dependencies

```bash
pip install -r requirements.txt
```

If a `requirements.txt` file is not available, install the required libraries manually.

```bash
pip install pandas numpy
```

---

# Running the Project

The entire dataset generation pipeline can be executed using a single command.

```bash
python main.py
```

This automatically performs every stage of the pipeline.

```
Employee Generation

↓

Enterprise Session Generation

↓

Shadow AI Violation Injection

↓

Validation

↓

Dataset Export

↓

Integrity Verification
```

No additional manual steps are required.

---

# Expected Console Output

A successful execution produces output similar to:

```
SHADOW AI VIOLATION GENERATOR

Employees Loaded      : 500
Sessions Loaded       : 191,370

Candidate Employees   : 40
Violation Sessions    : 43

Validation Status     : PASSED

MODULE 5 COMPLETED SUCCESSFULLY

Detector View Generated
Ground Truth Generated
Investigator View Generated

MODULE 6 COMPLETED SUCCESSFULLY

Integrity Report Generated
```

All generated datasets are written automatically to the **outputs/** directory.

---

# Configuration

The generator is entirely configuration-driven.

The following files control enterprise behaviour:

| Configuration | Purpose |
|---------------|----------|
| departments.json | Enterprise departments and employee roles |
| scenarios.json | Shadow AI violation definitions |
| ai_services.json | Supported AI platforms |
| resources.json | Enterprise resources and sensitivity |
| network_profiles.json | JA4 archetypes, TLS versions and browser behaviour |

Most modifications to the generated dataset can be achieved by editing these configuration files rather than changing the application logic.

---

# Reproducibility

The project uses deterministic random seeds throughout the generation pipeline.

This guarantees that:

- identical configuration files
- identical seeds
- identical inputs

always produce identical datasets.

This ensures that experiments remain fully reproducible across multiple executions.

---

# Applications

The generated datasets can be used for:

- Shadow AI Detection
- Insider Threat Detection
- Enterprise Security Research
- Network Traffic Analysis
- Privacy-Preserving Machine Learning
- Digital Forensics
- SOC (Security Operations Center) Research
- Academic Benchmarking

---

# Future Work

Although the current implementation focuses on synthetic enterprise traffic generation, the architecture was designed for future extensions.

Possible directions include:

### Real Enterprise Network Logs

Replace the synthetic session generator with enterprise network telemetry collected from:

- Zeek
- Suricata
- NetFlow
- Firewall Logs

The violation generator can then operate on real enterprise traffic with minimal architectural changes.

---

### Machine Learning Detection

Use the generated **detector_view.csv** dataset to evaluate anomaly detection algorithms such as:

- Isolation Forest
- Local Outlier Factor (LOF)
- One-Class SVM
- Autoencoders

using the generated **ground_truth.csv** labels.

---

### Digital Forensics

Extend the investigator pipeline with:

- Timeline reconstruction
- User behaviour analysis
- Risk scoring
- Alert prioritization
- Incident reporting

---

### Additional Shadow AI Scenarios

Future versions can incorporate emerging enterprise threats such as:

- Prompt Injection
- Agentic AI Misuse
- AI-Assisted Data Poisoning
- Retrieval-Augmented Generation (RAG) Leakage
- Unauthorized AI Browser Extensions
- Model Jailbreak Attempts

---

# Project Highlights

✔ Synthetic enterprise network simulation

✔ Behaviour-driven employee modelling

✔ Configurable Shadow AI violation generation

✔ Nine enterprise Shadow AI scenarios

✔ Multi-session insider threat simulation

✔ Network-consistent traffic generation

✔ Privacy-preserving detector dataset

✔ Digital forensics investigation dataset

✔ Complete ground truth labels

✔ Automatic validation and integrity verification

✔ Fully reproducible dataset generation

---

# Research Contribution

This project addresses the lack of publicly available datasets for studying Shadow AI usage within enterprise environments.

Unlike conventional intrusion detection datasets, it focuses on:

- unauthorized enterprise AI usage,
- privacy-preserving detection,
- behaviourally realistic violations,
- investigator-ready forensic metadata,
- reproducible synthetic data generation.

The resulting datasets provide a benchmark for developing and evaluating future Shadow AI detection systems.

---

# Author

**Gurleen Kaur**

Computer Science Engineering

Shadow AI Research Project

---

# Acknowledgements

This project was developed as part of a cybersecurity research initiative exploring privacy-preserving detection of unauthorized enterprise AI usage.

Special thanks to mentors, faculty members, and the open-source cybersecurity community whose research inspired the design of this dataset.

---

# License

This repository is intended for **academic and research purposes**.

The generated datasets may be freely used for:

- academic research,
- benchmarking,
- experimentation,
- educational purposes,

provided appropriate attribution is given.

Commercial usage should follow the licensing terms specified by the project owner.

---
