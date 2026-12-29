# Figures

Each figure is saved as `figures/<name>.png` and `figures/<name>.pdf`;
the numbers behind it are in `tables/<name>.csv`. All figures share the
style defined in `dropout/style.py`.

1. **leaving_by_week** — Number of the 10,072 OULAD students with a
   known leaving date who left in each 7-day course week (week 0 =
   before the course started); one student (week 64) falls outside the
   shown range and is noted on the chart.
2. **weekly_activity** — Percentage of students active in their last 7
   visible days at each snapshot week from 1 to 20, shown separately
   for students who eventually left ("left later") and students who
   stayed, with 24,200 to 29,011 students included depending on the
   week.
3. **rule_precision_recall** — Precision, recall and base rate of the
   14-day-idle rule at snapshot weeks 2, 4, 8, 12 and 16, shown
   separately for the two targets (`left`, `left_within_4_weeks`),
   with 24,846 to 27,977 students included depending on the week.
4. **participant_flow_week4** — Of the 32,593 OULAD enrolments, how
   many are excluded at week 4 and why (seen in an earlier split, not
   registered yet, unknown leaving date, already gone), down to the
   25,312 included in that week's snapshot, split into the training
   (11,808), model-choice (5,744) and test (7,760) sets.
5. **recall_by_week** — **2014B, model-choice data.** Recall at a 10%
   contact budget, by course week (2, 4, 8, 12), for the 14-day rule,
   the missed-work rule (ranks by missed assessments, then idle days),
   the chosen model (logistic regression), and an exact random
   reference, with 95% bootstrap intervals; 536 to 586 students
   flagged per week.
6. **recall_by_budget_week4** — **2014B, model-choice data.** Recall
   at 5%/10%/20% contact budgets at week 4, for the same four
   candidates (288 to 1,149 students flagged).
7. **calibration_week4** — **2014B, model-choice data.** Predicted
   vs. observed `left_within_4_weeks` rate for the chosen model at
   week 4, in 10 equal-count bins over the 5,744 students in that
   week's model-choice set.
