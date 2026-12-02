# M4 completed conformance review dates

The date checks cover ISO/IEC 5230:2020 section 6 question 34 and ISO/IEC
18974:2023 section 4.4.2 question 35 in the pinned OpenChain Generation 2
Version 1 checklists (2025-08-18). They cover parts of A06, A14 and A19.
[Official references and local IDs](M4-CHECKLIST-CROSSWALK.md)

| Local ID | Machine check | Evidence and human review |
| --- | --- | --- |
| `OC-5230-34` | Check each gap between observed completion dates and the time since the latest completion. The deadline is 18 calendar months from the preceding completion, inclusive. | At least two distinct completed dates establish one observable interval. Confirm the history covers the program and that each applicable review occurred. |
| `OC-18974-35` | Check whether the latest completion falls on or after the date 18 calendar months before evaluation and on or before the evaluation date. | Provide the latest completed review for ISO/IEC 18974 and confirm its scope and content. |

Calendar shifts use the final day of the target month when the original
day does not exist there. The input is the existing
`compliance/records/conformance.json` object's `reviews` list. The date
checks expect `standard`, `status: completed` and a completion date in
`reviewedAt` (YYYY-MM-DD). Scheduled records and records for the other
standard do not supply completion dates. Missing or invalid completed dates
produce `UNKNOWN` with a diagnostic. The machine checks report observed
timing. The maintainer must also confirm record authenticity, scope,
review content, and completeness. The separate project annual limit on
the age of an affirmative checklist assessment still applies.

Run from the repository root with the pinned tools. The assessment uses
existing technical results produced by `scripts/run_checks.py`.

```bash
python -m unittest discover -s tests -v
python scripts/assess_checklist.py --as-of 2026-12-02
jq '.checklist[] | select(.completedReviewDates) |
    {id, answer, result, completedReviewDates}' output/readiness.json
```

The local run on `35cb409` with this change passed 31 Python tests and six
technical checks from `python scripts/run_checks.py`.
Synthetic fixtures exercised the inclusive 18-month boundaries, overdue
reviews, incomplete history, missing and future dates, scheduled reviews
and the other standard. The checklist catalog and evaluation log passed
Gemara CUE validation. With the real empty review history, both machine
results were `UNKNOWN`; all 69 human answers remained `pending`.
