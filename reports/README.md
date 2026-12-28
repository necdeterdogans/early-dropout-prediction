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
