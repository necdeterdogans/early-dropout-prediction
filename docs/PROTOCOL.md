# Study protocol

**Status: Approved 2026-12-29**, before any model was fit. External
feedback pending. See §13.

## 1. Question and research questions

**Main question:** How early can we predict that a student will leave an
online course, while there is still time to help?

- **RQ1.** How does prediction quality change from week 2 to week 12?
- **RQ2.** With a fixed contact budget, how much better is a model than
  the 14-day inactivity rule?
- **RQ3.** Does the gain hold in a later year and across student groups?

| RQ | Data | Metric | Comparison | Figure |
|---|---|---|---|---|
| RQ1 | Validation (2014B), weeks 2/4/8/12 | Recall@10%, PR-AUC | Same model, across weeks | `recall_by_week.png` |
| RQ2 | Validation to choose; test (2014J) once | Recall@10/5/20%, precision, PR-AUC, ROC-AUC, Brier | Best model vs. rule, bootstrap diff | `model_vs_rule.png` |
| RQ3 | Test (2014J), overall + by group | Recall@10% + 95% CI | Model-minus-rule gain, across groups | `gain_by_group.png` |

## Primary result (fixed in advance)

**Week 4, target `left_within_4_weeks`, recall at a 10% contact budget,
best model minus the 14-day rule, on the test set (2014J), with a 95%
bootstrap interval.** Everything else — other weeks, budgets, targets,
PR-AUC, calibration, groups — is **secondary** and labelled so.

## 2. Targets and weeks

Main target `left_within_4_weeks`; secondary `left`. Weeks 2, 4, 8, 12
(`dropout/snapshot.py`); never used as features.

## 3. Split, refit, timing

- **Train:** 2013B+2013J. **Model choice:** 2014B. **Test (once):**
  2014J. A student seen earlier is removed from every later split
  (`dropout/splits.py`), even under a different module.
- **Refit before test:** choose the model/settings on 2014B, then
  refit that one configuration on 2013B+2013J+2014B combined before
  the single test run. Reason: `CCC` has no 2013 presentation, so it
  is invisible to training unless 2014B is folded in; a real
  university would also use all data collected so far, not hold back
  the latest presentation.
- **Timing:** OULAD's convention is "B" = February start, "J" =
  October start; exact calendar dates aren't recorded, only this
  convention and each presentation's length. 2014B's longest run is
  241 days, reaching about late September — shortly before 2014J's
  October start, consistent with no overlap.
- **2013J wasn't fully finished when 2014B started** (2013J runs to
  roughly July 2014 from an October 2013 start; 2014B begins February
  2014). Using complete 2013J outcomes for training is acceptable for
  *choosing* a model from already-collected history, but is not a
  faithful real-time simulation — disclosed, not hidden.
- **"Used once"** = one script run covering every week, budget and
  group in a single pass. Test results are reported **twice**: with
  all modules, and excluding `CCC`.
- Key counts (full tables: `docs/DESIGN_NUMBERS.md`): train 13,529
  rows/13,327 students; validation 6,841/6,393 (963 removed); test
  9,613/9,065 (1,647 removed); `CCC`: 0 training rows, 1,372
  validation, 1,600 test.

## 4. Models

14-day rule (built, **primary baseline**); logistic regression;
gradient boosting.

**Secondary baseline — the "missed-work rule":** rank by
`n_due_not_submitted` (descending), ties broken by `days_idle`
(descending). Added *after* seeing 2014B results and *before* any
2014J result (§13), because most of the model's gain over the 14-day
rule appears to come from assessment data — a fair comparison needs a
second, simple rule that also uses it. **The 14-day rule stays the
primary baseline**; the missed-work rule is reported alongside it,
not in place of it.

**Fixed settings** (chosen before any model is fit or compared):

- **Logistic regression:** `log1p` applied to click-count features,
  all inputs standardised, `C` tried over {0.01, 0.1, 1, 10}.
- **`HistGradientBoostingClassifier`:** `learning_rate` ∈ {0.03, 0.1},
  `max_leaf_nodes` ∈ {5, 15, 31}, `max_iter` ∈ {100, 300}, no early
  stopping, a fixed random seed.
- **No class weights and no resampling** for either model, so that
  predicted probabilities stay meaningful (directly comparable to an
  actual rate) rather than being rescaled to compensate for the rare
  class.

**Choosing the model:** the model type and its settings are chosen by
**PR-AUC on 2014B, for `left_within_4_weeks` at week 4** — not by
recall@10%, which is too noisy to choose by with only 227 leavers in
validation at that target and week (`docs/DESIGN_NUMBERS.md`). The
same model type and settings, once chosen, are used for **all** weeks
(2, 4, 8, 12) — a separate model is fit per week (§5), but all four
share the one configuration chosen this way. If two settings are
within 0.002 PR-AUC of each other, the simpler one is kept, logistic
regression before gradient boosting.

## 5. Features

`clicks_before_start`, `clicks`, `active_days`, `clicks_last_week`,
`days_idle` (step 2); number of submissions before the cutoff; number
of assessments due but not submitted; number banked (`is_banked`, kept
separate). Each click feature also as a **percentile within the same
module and presentation**, from other students' pre-cutoff values only.
No module/presentation identity, no demographics. **One model per
week.**

## 6. Metrics and ties

Main: recall@10% (also 5%, 20%). Secondary: precision at the same
budgets, PR-AUC, ROC-AUC, Brier, calibration.

**Ties:** the rule's score (`days_idle`) has few distinct values. Rank
descending; where the budget cutoff falls inside a tie block of size
*m* with *b* slots left, that block contributes its **expected** share
of true positives, `(b/m) × (positives in block)` — fixed and
reproducible, no random seed. Model scores are continuous, so this
rarely applies to them.

## 7. Uncertainty

95% bootstrap intervals, resampling students, for every metric and for
the model-minus-rule difference, at each budget and week.

## 8. Groups (RQ3 only)

Uses **`left`**, not `left_within_4_weeks` (too rare per group — see
`docs/DESIGN_NUMBERS.md`). Merged for size: `age_band` → `0-35` /
`35+`; `imd_band` → five 20-point bands + `Missing`; `gender`,
`disability` unchanged. **A group with fewer than 100 leavers (by
`left`) in the test set is not interpreted**, and the results table
marks it (at week 4, only `imd_band: Missing`, 41 leavers). **Not a
fairness claim** — checking a gap isn't certifying its absence.
Demographics enter only a separate sensitivity analysis, never the
main models.

## 9. Assessment features

See §5. Scores are never used as features — their release date to a
real system is unknown, unlike the submission date.

## 10. Known weakness of the baseline

At week 4 the rule flags 2,611 students; 6.9% leave within 4 weeks,
recall 17.7%. By week 12 it flags 31%. **RQ2 must read any model gain
against this**, not against the rule's raw recall alone.

## 11. What was already seen

Steps 3-4 ran on all years, including 2014J, before this protocol
existed. No model was fit, so no row-level leakage — but the team has
seen aggregate 2014J patterns (the week 11-12 dip, the rule's
precision/recall curve), which could subtly shape choices made here.
Disclosed; no further exploratory use of the test set before the final
comparison.

## 12. Limitations

- **Repeated-student removal** restricts the test set to students not
  seen earlier anywhere in the dataset. *Planned:* a sensitivity run
  that keeps them.
- **Unknown-leaving-date exclusion uses `final_result`**, not knowable
  at prediction time; used only to drop 93 unusable enrolments
  (whole dataset) from any snapshot, never as a feature — but the
  study population was partly defined with hindsight.
- `CCC` missing from training before the §3 refit.

## 13. Changes

- **Approved 2026-12-29**, before any model was fit. External feedback
  pending. Further changes from here are logged below, dated and
  explained.
- **2026-12-29** — Fixed the model settings in §4 (logistic
  regression's `log1p`/standardisation/`C` grid; gradient boosting's
  learning rate, leaf, and iteration grid; no class weights or
  resampling) before fitting or comparing any model.
- **2026-12-29** — Added the missed-work rule (§4) as a secondary
  baseline, after seeing the first 2014B comparison (the model's gain
  looked like it came mostly from assessment data) and before any
  2014J result existed. No model settings were changed.

## Related files

`docs/DESIGN_NUMBERS.md` (every count) · `docs/TRIPOD_AI.md` (TRIPOD+AI
status) · `dropout/splits.py`, `dropout/flow.py` (split/flow code) ·
`reports/figures/participant_flow_week4.{png,pdf}`.
