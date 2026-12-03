# CycloneDX 1.7 attestation export

`cdxa.py` writes `selfcert.cdxa.json` next to `readiness.json`. It copies
the recorded evaluation of all 69 checklist items into CycloneDX 1.7
attestations (CDXA). It adds no judgement of its own. The document itself
is unsigned. With `attest: true`, the reusable workflow signs it with a
GitHub artifact attestation outside the document.

```bash
python kit/export/cdxa.py fetch-schemas .cache/cdxa-1.7
python kit/export/cdxa.py export --config selfcert.json --schemas .cache/cdxa-1.7
python kit/export/cdxa.py check --config selfcert.json --schemas .cache/cdxa-1.7
```

`fetch-schemas` downloads the official schema files from CycloneDX
specification commit `4b3f59453366e27c8073fd24e98bf21ef8892c8e` (tag
`1.7`) and rejects any file whose SHA-256 differs from the pinned value.
`check` rebuilds the document from the evaluation and fails if the file
differs. Validation needs the packages in `kit/requirements.txt`.

## Inputs and determinism

The inputs are `readiness.json`, the Gemara Evaluation Log, the technical
results and `selfcert.json`. The export fails unless the log and readiness
agree on every item result and name the same target. The commit comes from
the log, which records `GITHUB_SHA` in CI. Locally, where the log records
`local`, pass `--commit`.

The only dates are `asOf` and the recorded review dates. The serial number
is a UUID derived from the target ID and the commit. Items follow the
checklist order and checks follow `technicalChecks`. The same inputs
therefore give the same bytes. The document digests `readiness.json` but
not the Evaluation Log, whose assessment times change on every run.

## Mapping

| Source | CDXA field |
| --- | --- |
| Checklist item | `definitions.standards[].requirements[]`, with the item ID as `bom-ref` |
| Project and commit | `declarations.targets.components[]`, version set to the commit |
| Maintainer review | `claims[]` entry `claim:<id>`: the project instruction as `predicate`, the rationale as `reasoning` |
| Reviewed files | `evidence[]` entry `evidence:review:<id>` with the paths and the reviewer, and the SHA-256 of each file in the claim's `externalReferences` |
| `yes` or `no` answer | Maintainer attestation map: the item claim under `claims` or `counterClaims` |
| Technical check | `claims[]` entry `claim:check:<name>` and `evidence[]` entry `evidence:check:<name>`, authored by CI |
| Check result per item | CI attestation map: exit 0 under `claims`, other failures under `counterClaims`, 127 and missing results under neither |
| Gating and item-only checks | Two CI attestations, one for `gatingChecks` and one for the other checks |
| Assessors | `assessor:maintainer` and `assessor:ci`, both with `thirdParty` false |

## Properties

CDXA has no field for these values. They are BOM-level `properties`, linked
to the item or check by name.

| Property | Value |
| --- | --- |
| `selfcert:as-of`, `selfcert:commit` | Evaluation date and commit |
| `selfcert:status`, `selfcert:readiness`, `selfcert:technical-result` | Values from `readiness.json` |
| `selfcert:item:<id>:result` | `Passed`, `Failed`, `Needs Review` or `Unknown` |
| `selfcert:item:<id>:answer` | `yes`, `no` or `pending` |
| `selfcert:item:<id>:method` | `manual` or `hybrid` |
| `selfcert:item:<id>:reviewer`, `selfcert:item:<id>:reviewedAt` | Recorded review, when present |
| `selfcert:item:<id>:issue` | One property per evaluation issue |
| `selfcert:check:<name>:role` | `gating` or `item-only` |
| `selfcert:check:<name>:exit` | Exit code, or `missing` |
| `selfcert:checklist-ordinal` | On each requirement |

## Not exported

- Conformance and confidence scores, the affirmation and the CDXA
  `signature` fields stay empty. The kit records no declaration, and the
  export refuses a `readiness.json` whose status is not `NOT_DECLARED`.
- Project-specific result fields added by evaluator hooks.
- The completeness rule for the last item of each standard, which depends
  on the other items. Only its result is kept.
