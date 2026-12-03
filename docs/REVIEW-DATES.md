# M4 completed conformance review dates

The date checks cover ISO/IEC 5230:2020 section 6 question 34 and ISO/IEC
18974:2023 section 4.4.2 question 35 in the pinned OpenChain Generation 2
Version 1 checklists (2025-08-18). They cover parts of A06, A14 and A19.
[Official references and local IDs](M4-CHECKLIST-CROSSWALK.md)

| Local ID | Machine check | Evidence and human review |
| --- | --- | --- |
| `OC-5230-34` | Check whether the latest completion falls on or after the date 18 calendar months before evaluation and on or before the evaluation date. | Provide the latest completed review for ISO/IEC 5230 and confirm its scope and content. |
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

## One rule for both questions

The ISO/IEC 5230 check originally required at least two completed dates
and checked each interval between them, because checklist Q34 asks that
conformance is reviewed at least every 18 months. A program on its first
declaration has no earlier review, so Q34 could not pass. The verification
material of both standards (5230 §3.6.2.1 and 18974 §4.4.2.1) asks for a
document affirming conformance within the past 18 months of obtaining
conformance, and 18974 Q35 asks for a review within the last 18 months.
The 5230 check now uses the 18974 rule. No OpenChain guidance on first
declarations was found, so this is a project reading. Gaps between earlier
reviews are no longer checked. The maintainer confirms that reviews recur.
