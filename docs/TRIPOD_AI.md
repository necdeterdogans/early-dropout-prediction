# TRIPOD+AI checklist status

This maps the project against the general structure of the TRIPOD+AI
reporting guideline for prediction model studies (Collins et al.,
2024). It is written from the guideline's known structure, not copied
from the official checklist document — treat item wording here as our
own paraphrase, and check the published checklist directly before
using this for a real submission.

Status values: **Done**, **Planned** (part of this protocol, not yet
executed), **N/A** (does not apply to this project).

## Title and abstract

| Item | Status | Note |
|---|---|---|
| Identify the report as developing/validating a prediction model | Planned | Will apply once a model exists. |
| Structured summary | Planned | |

## Introduction

| Item | Status | Note |
|---|---|---|
| Background and rationale | Done | README.md, `docs/PROTOCOL.md` §1. |
| Objectives, incl. whether this is a development or validation study | Done | This is a development + single held-out-year validation study (`docs/PROTOCOL.md` §3). |

## Methods

| Item | Status | Note |
|---|---|---|
| Source of data, dates, setting | Done | CLAUDE.md, README.md: OULAD, one UK distance-learning university, 2013-2014. |
| Participant eligibility | Done | `dropout/snapshot.py` inclusion rules; `docs/PROTOCOL.md` §3, participant flow figure. |
| Outcome definition and timing | Done | `left`, `left_within_4_weeks` in `dropout/snapshot.py`; never used as features. |
| Predictors / features, and when they are known | Done for current features | Click-based features (step 2); assessment-submission features planned (`docs/PROTOCOL.md` §5). No feature uses post-cutoff information by construction. |
| Sample size, how it was determined | Done | Exact counts per split and week in `docs/DESIGN_NUMBERS.md`; no power calculation was done — this is an observational dataset, not a recruited sample. |
| Missing data handling | Done for current features | `dropout/data.py` reads `"?"` as missing; `docs/PROTOCOL.md` §9 explains why scores are excluded (release date unknown) rather than imputed. |
| Statistical analysis methods | Planned | Models, metrics, uncertainty and ties are specified (`docs/PROTOCOL.md` §4-7) but not yet implemented. |
| Risk groups / subgroup analysis | Planned | Design fixed in `docs/PROTOCOL.md` §8: gender, age_band, disability, imd_band, as a sensitivity analysis, not a fairness certification; not yet executed. |
| Class imbalance handling | Planned | Base rates are already reported (`docs/DESIGN_NUMBERS.md`); how imbalance is handled in model fitting (if at all) is not yet decided — to be added when model code exists. |
| Development vs. validation data separation | Done | `dropout/splits.py`: chronological, with cross-split student removal. |
| Code and data availability | Done | Code is this repository; OULAD is public (CC BY 4.0, link in README.md) and not redistributed. |

## Results

| Item | Status | Note |
|---|---|---|
| Participant flow | Done | `reports/figures/participant_flow_week4.png`. |
| Participant characteristics (baseline, per split) | Planned | Counts exist in `docs/DESIGN_NUMBERS.md`, but a full baseline-characteristics table (demographics by split) has not been assembled yet. |
| Model development details | Planned | No model exists yet. |
| Model performance (discrimination, calibration) | Planned | Metrics specified in `docs/PROTOCOL.md` §6. |
| Model performance by subgroup | Planned | `docs/PROTOCOL.md` §8, RQ3. |

## Discussion

| Item | Status | Note |
|---|---|---|
| Limitations | Planned | README.md "Limits" and `docs/PROTOCOL.md` §10-12 state known limitations so far (baseline weakness, prior exposure to test-year data, the `CCC` module gap, repeated-student removal, the `final_result`-based exclusion); the full discussion section is written once model results exist. |
| Interpretation for intended use | Done | README.md: decision support for a teacher, not a decision about a student. |
| Implications | Planned | To be written after RQ1-RQ3 are answered. |

## Other information

| Item | Status | Note |
|---|---|---|
| Supplementary material | Done | `reports/` (figures, tables), `NOTES.md`. |
| Funding / conflicts of interest | N/A | Personal portfolio project, no funding or conflicts to declare. |

## AI-specific additions (beyond the original TRIPOD checklist)

| Item | Status | Note |
|---|---|---|
| Data pre-processing pipeline is reproducible | Done | `dropout/download.py`, `dropout/data.py`, `pytest` suite. |
| Human-AI interaction / intended deployment context | Done | README.md: flags a teacher should review, not an automated decision. |
| Fairness considerations, explicitly scoped | Done | `docs/PROTOCOL.md` §8: sensitivity analysis only, no fairness claim made. |
| Explainability approach | Planned | Logistic regression is directly interpretable by construction; gradient boosting's explanation approach has not been decided — to be fixed once that model exists. |
