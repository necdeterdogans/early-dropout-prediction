# Early Dropout Prediction

## Project question
How early can we predict that a student will leave an online course, while
there is still time to help?

## Data source
OULAD (Open University Learning Analytics Dataset)
https://archive.ics.uci.edu/static/public/349/open+university+learning+analytics+dataset.zip

## Stack
- Python 3.12+
- pandas
- pyarrow
- scikit-learn
- matplotlib
- pytest
- ruff

## Working style
- Go step by step. Do one small step, show the result, then wait for the
  user's "devam" before continuing.
- Explain in simple Turkish what was done, why, and what alternatives were
  rejected.
- After each big step, add a short entry to NOTES.md in Turkish: date, what
  we did, why, the result, next step. Ask the user what they learned and
  write their answer in their own words, in both Turkish and English.
- After each big step, suggest a git commit message. Do not commit or push
  without asking first.

## Clean code: avoid spaghetti
- Split by responsibility, not by size. Things that change for different
  reasons live in different files.
- Dependencies go one way: download -> data -> snapshot -> explore / model.
  A file never imports from a later step. No circular imports.
- Loading data, computing, and drawing/printing stay separate. Functions
  that compute take data in and return data. They do not read files, print,
  or plot.
- No global variables that change. A function depends only on its inputs.
- One function does one thing. Avoid deeply nested if/for blocks.
- Clear names. Comments explain why, not what. Fixed values are named
  constants.
- No repeated code, no unused code, no abstraction before it is needed.
- Before adding code, say which file it belongs to and why.
- Every important rule gets a small test. Run ruff and pytest before saying
  a step is done.
- After each big step, check for tangled code and show what could be
  simplified. Do not change it before the user approves.
- When a clean code idea is used for the first time, explain it with an
  example from our own code.

## Data rules
- Never use data from after the cutoff week.
- Never commit data/ or .venv/.
- Never invent results. If something was not run, say so.

## Figures
- Shared style lives in dropout/style.py: serif font (STIXGeneral),
  9 pt, 300 dpi, width 3.4 in (one column) or 7 in (two columns).
- pdf.fonttype and ps.fonttype are set to 42, so exported PDFs embed
  real outlines, not Type 3 bitmap fonts.
- Figures use constrained layout and are saved without
  bbox_inches="tight", so the saved file is exactly 3.4 or 7.0 inches
  wide. Nothing may be cut off regardless.
- Color-blind-safe colors, each paired with its own line style or
  marker, so a figure still reads correctly in black and white. Every
  role has its own color, even roles that never share a figure.
- The same group gets the same color/style/marker in every figure it
  appears in.
- No title inside a figure. No top or right border. No code names
  (raw column or variable names) anywhere in a figure — use plain
  English words instead.
- Save each figure as PDF and PNG in reports/figures/, and the numbers
  behind it as CSV in reports/tables/.
- reports/README.md lists every figure with a one-sentence factual
  caption (what, which students, how many). No interpretation there.
- Before calling a figure done, open the PNG and check: text readable
  at real print size, nothing overlapping or cut off, lines
  distinguishable in black and white, units on the axes.

## Report
The project is planned in another chat, and prompts are brought here one at
a time. Do only what the prompt asks. When finished, stop and write the
report to REPORT.md, replacing the old one (terminal copies arrive
garbled). REPORT.md is gitignored and never committed. The report covers:
- Files created or changed, and the single job of each
- The full code of new or changed functions
- Commands run and their real output, including ruff and pytest
- Decisions made that the prompt did not specify
- Problems, doubts, or anything that looks odd in the data
