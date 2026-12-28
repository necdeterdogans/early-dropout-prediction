# Study protocol

## 1. Question and research questions

**Main question:** How early can we predict that a student will leave an
online course, while there is still time to help?

- **RQ1.** How does prediction quality change from week 2 to week 12?
- **RQ2.** With a fixed contact budget, how much better is a model than
  the 14-day inactivity rule?
- **RQ3.** Does the gain hold in a later year and across student groups?

| RQ | Data | Metric | Comparison | Planned figure |
|---|---|---|---|---|
| RQ1 | Validation set (2014B), weeks 2, 4, 8, 12 | Recall@10% (main), PR-AUC | Same model, across weeks | `recall_by_week.png` |
| RQ2 | Validation set (2014B) for model choice; test set (2014J) for the final, single comparison | Recall@10%/5%/20%, precision, PR-AUC, ROC-AUC, Brier | Best model vs. 14-day rule, with bootstrap difference | `model_vs_rule.png` |
| RQ3 | Test set (2014J), overall and by group | Recall@10% with 95% CI, per group | Model-minus-rule gain, test vs. validation, and across groups | `gain_by_group.png` |

## 2. Targets and weeks

- **Main target:** `left_within_4_weeks`.
- **Secondary target:** `left`.
- **Weeks evaluated:** 2, 4, 8, 12 (course week at prediction time).

Both targets are defined in `dropout/snapshot.py` and are never used as
features.

## 3. Train / validation / test split

- **Train:** presentations 2013B and 2013J.
- **Validation (model choice):** presentation 2014B.
- **Test (used once, at the end):** presentation 2014J.
- Every `id_student` seen in an earlier split is removed from every
  later split, even if they reappear under a different module. This is
  implemented once, in `dropout/splits.py` (`split_students`), and
  reused everywhere a split is needed.

**Design numbers** (from the real data, computed via
`dropout/splits.py` and `dropout/data.load_students`):

| Presentation | Enrolments | Unique students |
|---|---|---|
| 2013B | 4,684 | 4,679 |
| 2013J | 8,845 | 8,830 |
| 2014B | 7,804 | 7,333 |
| 2014J | 11,260 | 10,670 |

| Split | Raw rows | Removed (seen earlier) | Final rows | Final unique students |
|---|---|---|---|---|
| Train | 13,529 | 0 (earliest split) | 13,529 | 13,327 |
| Validation | 7,804 | 963 | 6,841 | 6,393 |
| Test | 11,260 | 1,647 | 9,613 | 9,065 |

2,589 students are enrolled in more than one presentation in the whole
dataset; the counts above are exactly how many of those overlaps get
resolved by the removal rule.

**Modules missing from training:** course `CCC` has no 2013B or 2013J
presentation in OULAD at all (its first presentation is 2014B). This
means `CCC` is entirely absent from training, while it appears in both
validation and test. A model trained this way has never seen `CCC`'s
assessment structure or VLE layout during training; `CCC`-specific
behaviour in validation/test is an out-of-module generalization
question, not interpolation. This is a real limitation of the design,
not an error, and must be reported wherever module-level results are
shown, not just here.

**Students and leavers per set and week**, using `take_snapshot` on
each split's own students and VLE rows (so no split's snapshot uses
another split's data):

| Set | Week | n students | left (n, %) | left_within_4_weeks (n, %) |
|---|---|---|---|---|
| Train | 2 | 12,077 | 2,287 (18.9%) | 470 (3.9%) |
| Train | 4 | 11,808 | 2,011 (17.0%) | 384 (3.3%) |
| Train | 8 | 11,427 | 1,627 (14.2%) | 296 (2.6%) |
| Train | 12 | 11,132 | 1,331 (12.0%) | 355 (3.2%) |
| Validation | 2 | 5,858 | 1,194 (20.4%) | 221 (3.8%) |
| Validation | 4 | 5,744 | 1,078 (18.8%) | 227 (4.0%) |
| Validation | 8 | 5,518 | 852 (15.4%) | 164 (3.0%) |
| Validation | 12 | 5,354 | 688 (12.9%) | 145 (2.7%) |
| Test | 2 | 7,842 | 1,412 (18.0%) | 219 (2.8%) |
| Test | 4 | 7,760 | 1,313 (16.9%) | 249 (3.2%) |
| Test | 8 | 7,513 | 1,065 (14.2%) | 248 (3.3%) |
| Test | 12 | 7,265 | 817 (11.2%) | 181 (2.5%) |

The participant flow for week 4, from all 32,593 enrolments down to the
final combined snapshot, is in `reports/figures/participant_flow_week4.png`
(`reports/tables/participant_flow_week4.csv` has the numbers).

## 4. Models

- 14-day inactivity rule (`dropout/rule.py`, already built).
- Logistic regression.
- Gradient boosting.

No model-fitting code exists yet. This document only fixes the design
before any is written.

## 5. Metrics

- **Main metric:** recall when contacting the top 10% of students by
  predicted risk, at each week. Also reported at 5% and 20%.
- **Secondary metrics:** precision at the same budgets, PR-AUC,
  ROC-AUC, Brier score, and a calibration plot (predicted vs. observed
  rate, grouped into risk bins).

**Ties in the rule.** The rule's score is `days_idle`, an integer with
few distinct values, so many students tie at whatever value sits on
the contact-budget boundary (e.g., the 10% cutoff may fall in the
middle of a block of students who are all idle for exactly the same
number of days). Policy: students are ranked by `days_idle` descending;
ties at the boundary are broken by a fixed random seed (not by
`id_student` order, which could otherwise correlate with enrolment
order), so the contacted group is always exactly the requested budget
size and the result is reproducible.

## 6. Uncertainty

95% bootstrap confidence intervals, resampling students (not rows) with
replacement, for every metric above, and for the model-minus-rule
difference at each budget and week.

## 7. Student groups

Reported for `gender`, `age_band`, `disability`, `imd_band`, with group
sizes (from the full cleaned student table):

| Column | Groups (size) |
|---|---|
| gender | M (17,875), F (14,718) |
| age_band | 0-35 (22,944), 35-55 (9,433), 55<= (216) |
| disability | N (29,429), Y (3,164) |
| imd_band | 10 bands, 2,536-3,654 each; 1,111 missing |

These groups are used only to check whether the model's gain over the
rule holds across groups (RQ3) and in a sensitivity analysis (point 7
below). **The model is not claimed to be "fair"** — checking a gap
across groups is not the same as certifying the absence of one, and no
such certification is made here or later.

Demographics are **not** inputs to the main-analysis models. They are
added only in a separate sensitivity analysis, to see whether including
them changes the group-level gap — not to tune or justify the main
model.

## 8. Assessment features

- Only **submissions** before the cutoff are used (`date_submitted` in
  `studentAssessment.csv`, compared against the week's cutoff day) —
  i.e., whether and when a student submitted, not how they did.
- **Scores are not used as features anywhere**, because the date a
  score becomes visible to the student (or would have been available
  to a predictive system) is not recorded in OULAD; using a score risks
  leaking information from after the cutoff.
- `is_banked` (a credit carried over from a previous attempt rather
  than a real submission this presentation) is **tracked as its own
  feature**, separate from ordinary submission counts, since it does
  not represent engagement in the current presentation.

## 9. Known weakness of the baseline

At week 4, the 14-day rule flags 2,611 students; only 6.9% of them
leave within 4 weeks, and recall is 17.7% — most contacted students
will not leave soon, and most near-term leavers are missed. By week 12,
the rule flags 31% of students, a very large contact load for a modest
recall gain (step 4's results). **RQ2 must return to this**: any gain a
model shows over the rule has to be read against this known weakness,
not just against the rule's raw recall number.

## 10. What was already seen

Steps 3 and 4 (`dropout/explore.py`) ran on **all years combined**,
including 2014J — the presentation that this protocol now designates
as the test set. No model was fit in steps 3-4, so there is no
row-level leakage into a trained model. But the project team has
already seen aggregate patterns from 2014J (e.g., the week 11-12
activity dip, the rule's precision/recall curve) before this protocol
was written. This is a form of exploratory look-ahead at the
aggregate level: design choices made here (which weeks to evaluate,
which rule threshold to keep as the baseline) could be subtly
influenced by having seen that data. This is disclosed here rather
than hidden, and no further exploratory analysis will use the test
set before the final RQ2/RQ3 comparison.

## 11. Changes

- 2026-12-29 — Initial protocol written (this version).

## Related files

- `docs/TRIPOD_AI.md` — reporting checklist status.
- `docs/DESIGN_NUMBERS.md` — the design numbers above, as their own
  document.
- `dropout/splits.py`, `dropout/flow.py` — split and participant-flow
  code backing the numbers above.
- `reports/figures/participant_flow_week4.{png,pdf}` — the flow figure.
