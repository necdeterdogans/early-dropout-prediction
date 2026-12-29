# Early Dropout Prediction

## The question

How early can we predict that a student will leave an online course,
while there is still time to help? Waiting longer usually makes
predictions more accurate, but it also leaves less time to actually
help the student. This project looks at that trade-off.

- **RQ1.** How does prediction quality change from week 2 to week 12?
- **RQ2.** With a fixed contact budget, how much better is a model
  than the 14-day inactivity rule?
- **RQ3.** Does the gain hold in a later year and across student
  groups?

See `docs/PROTOCOL.md` for the full study design.

## Status

- **Done:** data loading and cleaning, weekly snapshot and leak-free
  features, exploration, two simple rules, the study design, and a
  first logistic-regression/gradient-boosting comparison on the
  model-choice set (2014B).
- **Planned:** the final, single test on 2014J, a group comparison,
  a report, and an Orange workflow.

## First findings

![When students left, by course week](reports/figures/leaving_by_week.png)
![Precision, recall and base rate of the 14-day rule, by week and target](reports/figures/rule_precision_recall.png)

- Of the 10,072 enrolments with a known leaving date, 26.6% left
  before the course even started, and 50.0% had left by the end of
  week 4.
- At week 4, the 14-day inactivity rule flags 2,611 enrolments: 6.9%
  of those flagged go on to leave within 4 weeks (3.7% overall), and
  the rule catches 17.7% of the students who actually do.

### Model-choice result (2014B, optimistic, not the final result)

![Recall at a 10% contact budget, by course week](reports/figures/recall_by_week.png)

**These numbers come from 2014B, the data used to choose the model —
not from 2014J, the locked test set. They are optimistic and are not
the final answer**, which will come from a single, later look at
2014J. At week 4, contacting the top 10% of students by predicted
risk, the chosen model (logistic regression) reaches 31.7% recall,
against 13.0% for the 14-day rule and 10.0% for a random reference.
A second rule that also uses assessment data (rank by missed work,
then by idle days) reaches 30.8%. Comparing the two: **at week 4 the
difference is small (0.9 points, 95% interval -0.2 to 3.2); at weeks
2, 8 and 12 no clear difference was shown, but the intervals are
wider, so this is not proof that they are equal.** See
`reports/tables/` for the secondary target and full intervals.

## How to run it

Requires Python 3.12+.

**Windows:**
```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m dropout.download
pytest
```

**macOS / Linux:**
```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m dropout.download
pytest
```

## Files in `dropout/`

- `__init__.py` — empty, marks `dropout/` as a package.
- `download.py` — downloads the OULAD zip and extracts its CSVs into `data/`.
- `data.py` — merges the student tables and reduces raw clicks to one row
  per student, course and day.
- `snapshot.py` — builds a feature table describing what was known about
  each student at the end of a given course week.
- `rule.py` — a simple rule that flags students idle for too long.
- `evaluate.py` — scores a set of flags against an actual outcome
  (precision, recall, base rate).
- `splits.py` — splits students into train/validation/test by
  presentation, with no student in more than one split.
- `style.py` — shared matplotlib style for every figure.
- `explore.py` — when students leave, and how the idle-days rule
  performs, as charts and tables.
- `flow.py` — the participant-flow figure, from all enrolments down to
  a week's final snapshot and split.
- `assessments.py` — submission, missed-deadline and banked-work
  features per student and course, as known by a cutoff.
- `features.py` — the model input table for one week: snapshot +
  assessment features + within-course percentiles.
- `models.py` — builds and fits a logistic regression or gradient
  boosting model from fixed settings.
- `compare.py` — compares the rules and the models on the model-choice
  set (2014B): grid search, budgeted recall/precision, ablations,
  permutation importance, calibration, and the figures above.
- `uncertainty.py` — 95% bootstrap intervals, resampling students.

## Rules

- No data from after the cutoff week is ever used to build a snapshot.
- Students who had already left before the cutoff are excluded from that
  snapshot, since nothing can be done for them anymore.

## Limits

- Covers one UK distance-learning university, 2013-2014 only. It may not
  generalize to other institutions or years.
- Low activity is a signal, not a cause — it does not explain why a
  student might leave.
- This is meant to help a teacher decide who to reach out to. It is not
  meant to make decisions about students.

## Data credit

Kuzilek J., Hlosta M., Zdrahal Z. (2017). Open University Learning
Analytics dataset. Scientific Data 4:170171.
https://doi.org/10.1038/sdata.2017.171. Licensed under CC BY 4.0.

The data itself is not stored in this repository; `python -m
dropout.download` downloads it from the source above.
