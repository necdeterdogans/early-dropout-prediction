# Design numbers

Supporting numbers for `docs/PROTOCOL.md`, computed from the real,
cleaned OULAD data via `dropout/data.py`, `dropout/splits.py` and
`dropout/snapshot.py`.

## Enrolments and unique students per presentation

| Presentation | Enrolments | Unique students |
|---|---|---|
| 2013B | 4,684 | 4,679 |
| 2013J | 8,845 | 8,830 |
| 2014B | 7,804 | 7,333 |
| 2014J | 11,260 | 10,670 |

## Students shared between sets, and how many are removed

2,589 students are enrolled in more than one presentation across the
whole dataset. The split rule (`dropout/splits.py`) removes a student
from a later split if they were already seen in an earlier one:

| Split | Raw rows | Removed (seen in an earlier split) | Final rows | Final unique students |
|---|---|---|---|---|
| Train | 13,529 | 0 (earliest split) | 13,529 | 13,327 |
| Validation | 7,804 | 963 | 6,841 | 6,393 |
| Test | 11,260 | 1,647 | 9,613 | 9,065 |

Final rows across the three splits (13,529 + 6,841 + 9,613 = 29,983)
match the "seen in an earlier split" stage of the week-4 participant
flow exactly (`reports/tables/participant_flow_week4.csv`).

## Modules missing from training

Course `CCC` has no 2013B or 2013J presentation in OULAD at all (its
first presentation is 2014B). `CCC` is therefore completely absent
from the training split, while it appears in both validation and test.
This is a real generalization gap, not an error — see
`docs/PROTOCOL.md` §3 and `docs/TRIPOD_AI.md` for how it is tracked.

**`CCC` enrolments per split** (final, deduped rows = unique students,
since `CCC` has one presentation per period):

| Split | `CCC` rows |
|---|---|
| Train | 0 |
| Validation | 1,372 |
| Test | 1,600 |

## Students and leavers per set and week

Using `take_snapshot` on each split's own students and VLE rows (no
split's snapshot uses another split's data):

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

## Leavers per group in the test set at week 4, both targets

Counts only — no model or rule results on 2014J appear anywhere in
this file. Groups are as merged in `docs/PROTOCOL.md` §8. Total test
week 4: n = 7,760; `left` = 1,313; `left_within_4_weeks` = 249.

| Group | n | left (n) | left_within_4_weeks (n) |
|---|---|---|---|
| gender: F | 3,473 | 561 | 105 |
| gender: M | 4,287 | 752 | 144 |
| age_band: 0-35 | 5,311 | 906 | 179 |
| age_band: 35+ | 2,449 | 407 | 70 |
| disability: N | 7,086 | 1,142 | 214 |
| disability: Y | 674 | 171 | 35 |
| imd_band: 0-20% | 1,469 | 274 | 53 |
| imd_band: 20-40% | 1,641 | 307 | 54 |
| imd_band: 40-60% | 1,573 | 274 | 58 |
| imd_band: 60-80% | 1,474 | 221 | 42 |
| imd_band: 80-100% | 1,299 | 196 | 38 |
| imd_band: Missing | 304 | 41 | 4 |

**Why RQ3 uses `left`, not `left_within_4_weeks`, for groups:** only 4
of the 12 groups above have 100 or more `left_within_4_weeks` leavers
(disability: N, 214; age_band: 0-35, 179; gender: M, 144; gender: F,
105); the other 8 are below 100 — too rare to interpret per group in
most cases. With `left`, only one group falls below the 100-leaver
threshold: `imd_band: Missing` (41 leavers) — this group must not be
interpreted in group-level results tables, as noted in
`docs/PROTOCOL.md` §8. No group has zero leavers; nothing here makes
any planned comparison impossible.
