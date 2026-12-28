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

- Data loading and cleaning: done.
- Weekly snapshot and leak-free features: done.
- Exploration, a simple rule, a model, next-year check, fairness check,
  a report, and an Orange workflow: planned, not started yet.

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

- `download.py` — downloads the OULAD zip and extracts its CSVs into `data/`.
- `data.py` — merges the student tables and reduces raw clicks to one row
  per student, course and day.
- `snapshot.py` — builds a feature table describing what was known about
  each student at the end of a given course week.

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
