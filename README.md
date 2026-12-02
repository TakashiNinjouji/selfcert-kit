# selfcert kit

A small, language-independent kit for continuous self-assessment against
the OpenChain ISO/IEC 5230 and ISO/IEC 18974 self-certification
checklists. It turns maintainer reviews and technical check results into
a Gemara Evaluation Log and a fail-closed decision. It does not certify
anything or issue a declaration.

This directory holds the first part of the kit. Templates, an `init`
script and a reusable workflow are planned next.

## Contents

| Path | Gemara layer | Purpose |
| --- | --- | --- |
| `guidance/openchain-checklists.json` | L1, local format | Paraphrased index of the 69 checklist questions with the pinned CC0-1.0 source |
| `controls/openchain-checklist-controls.json` | L2, Gemara Control Catalog | One control per question, generated from the index |
| `evaluate/selfcert.py` | L5 and L6 | Evaluation, Gemara Evaluation Log and fail-closed decision |
| `evaluate/review_dates.py` | L5 | Calendar checks for the two periodic review questions |
| `evaluate/catalog.py` | L2 | Regenerates or checks the catalog |

## How a project uses it

A project supplies three things, and the kit needs only Python:

- `selfcert.json` with the locations of its records and settings
- an evidence mapping with one entry per checklist ID. Each entry may list
  `candidateEvidence`, `technicalChecks`, `owner` and a project-specific
  `instruction`. Items with technical checks are evaluated as `hybrid`,
  and the others as `manual`.
- maintainer reviews, and optionally technical results as
  `[{"id": "<check>", "exit": 0}]`

```bash
python kit/evaluate/selfcert.py evaluate --config selfcert.json
python kit/evaluate/selfcert.py decide --config selfcert.json
```

An item is `Passed` only when an authorized reviewer answered `yes` with a
rationale within the age limit, every candidate evidence file was reviewed
with a matching SHA-256 digest, and its technical checks succeeded. A `no`
answer or a failed technical check gives `Failed`. Every other case gives
`Unknown`. Editing reviewed evidence returns the item to `Unknown`.

See the root [selfcert.json](../selfcert.json) for the sample project's
configuration.

## Limits

- Every item needs a maintainer review. Technical checks can fail an item
  or support a review, but they cannot pass it alone. The kit records and
  checks reviews. It does not decide whether the underlying activity is
  adequate.
- Schema validation checks the structure of the Gemara documents, not
  their substance.
- Only the L2 catalog and the L5 log use native Gemara schemas.
