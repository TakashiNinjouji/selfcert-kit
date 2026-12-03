# selfcert kit

> **Moved.** Development continues in
> [self-assessment-automation/kit](https://github.com/self-assessment-automation/kit).
> This repository is kept for the history of the experiment: its commits,
> pull requests and CI runs, which earlier records link to. It will be
> archived read-only after 2026-12-08. Please open issues and pull requests
> in the new repository.

A small, language-independent kit for continuous self-assessment against
the OpenChain ISO/IEC 5230 and ISO/IEC 18974 self-certification
checklists. It turns maintainer reviews and technical check results into
a Gemara Evaluation Log and a fail-closed decision. It does not certify
anything or issue a declaration.

The kit adds files to a project and does not change its source code or
build. Evaluation needs Python 3 only, and schema validation of the
CycloneDX export needs `requirements.txt`. A reusable GitHub workflow
runs the same evaluation in CI.

The kit was developed in
[selfcert-example](https://github.com/TakashiNinjouji/selfcert-example), a
Rust sample project that uses it, and was moved here with its history.

## Get started

1. Copy the templates into your project. Existing files are kept.

   ```bash
   git clone https://github.com/TakashiNinjouji/selfcert-kit
   python selfcert-kit/init.py --target . --project my-project --maintainer my-github-login
   ```

2. Evaluate. Every item starts as `Needs Review`.

   ```bash
   python selfcert-kit/evaluate/selfcert.py evaluate
   python selfcert-kit/evaluate/selfcert.py decide
   ```

   The evaluator writes `output/readiness.json` and the Gemara
   Evaluation Log `output/gemara-checklist-evaluation.json`.

3. Complete `POLICY.md` and `compliance/PROCEDURES.md`, replacing each
   `TODO:` line. Then record your reviews in
   `compliance/records/assessments.json`, one checklist item at a time:

   ```json
   {
     "id": "OC-5230-01",
     "answer": "yes",
     "reviewer": "my-github-login",
     "reviewedAt": "2026-12-02",
     "rationale": "Adopted POLICY.md version 1.0",
     "evidence": [{"path": "POLICY.md", "sha256": "<sha256 of POLICY.md>"}]
   }
   ```

   The item becomes `Passed` when every file listed for it in
   `compliance/checklist.json` is reviewed with a matching digest. Editing
   a reviewed file returns the item to `Needs Review`.

To see what an item needs and record a review with computed digests:

```bash
python selfcert-kit/review.py show OC-5230-01
python selfcert-kit/review.py record OC-5230-01 --answer yes \
    --reviewer my-github-login --rationale "Adopted POLICY.md version 1.0"
```

The helper records your answer. It does not decide it.

To evaluate on every push and pull request, add one workflow, for example
`.github/workflows/selfcert.yml`. Pin the workflow and the kit to the same
commit SHA of this repository:

```yaml
name: selfcert
on: [push, pull_request]
permissions:
  contents: read
jobs:
  selfcert:
    uses: TakashiNinjouji/selfcert-kit/.github/workflows/selfcert.yml@<commit-sha>
    with:
      kit-ref: <commit-sha>
      # Optional: also evaluate with the selfcert-pvtr Privateer plugin and compare
      pvtr-ref: <selfcert-pvtr-commit-sha>
```

The workflow validates the catalog and the Evaluation Log against the
Gemara v1.6.0 schema, writes and validates the Gemara reference exports,
exports and validates `selfcert.cdxa.json`, and
uploads `selfcert-evaluation` with the log, `readiness.json`,
`decision.json`, the exports and the CDXA file. With `pvtr-ref`, it
also evaluates the project with the
[selfcert-pvtr](https://github.com/TakashiNinjouji/selfcert-pvtr) Privateer
plugin at that commit and fails unless all 69 results match. Use `working-directory` and `config`
when the project is not at the repository root. The
[minimal example](examples/minimal/) is the output of `init` and is
evaluated this way in this repository's CI.

## Levels

- **Assess.** Maintainer reviews only. This is what `init` sets up.
- **Connect.** Write technical results to
  `compliance/technical-results.json` as `[{"id": "<check>", "exit": 0}]`,
  list the check IDs under `technicalChecks` in `selfcert.json`, and assign
  them to items in `compliance/checklist.json`. Those items are evaluated as
  `hybrid`. Language-specific adapters, such as one for Rust with
  `cargo deny`, `cargo audit` and REUSE, are future work.
- **Attest.** Export all 69 items to unsigned CycloneDX 1.7 attestations
  (CDXA) and validate them against the pinned official schema:

  ```bash
  python selfcert-kit/export/cdxa.py fetch-schemas .cache/cdxa-1.7
  python selfcert-kit/export/cdxa.py export --schemas .cache/cdxa-1.7 --commit "$(git rev-parse HEAD)"
  ```

  Maintainer reviews and CI checks appear as separate assessors and
  attestations. Conformance, affirmation and the CDXA signature fields stay
  empty. [Mapping and properties](export/CDXA.md)

  To sign the Evaluation Log, `readiness.json` and the export with a
  GitHub artifact attestation, set `attest: true` and grant the calling
  job these permissions:

  ```yaml
  jobs:
    selfcert:
      uses: TakashiNinjouji/selfcert-kit/.github/workflows/selfcert.yml@<commit-sha>
      permissions:
        contents: read
        id-token: write
        attestations: write
      with:
        kit-ref: <commit-sha>
        attest: true
  ```

  The workflow verifies the signatures after signing. Verify them later
  with `gh attestation verify <file> --repo <owner>/<repo> --signer-workflow
  TakashiNinjouji/selfcert-kit/.github/workflows/selfcert.yml
  --predicate-type
  https://github.com/TakashiNinjouji/selfcert-kit/predicates/self-assessment/v1`.
  A signature shows which repository, workflow and commit produced the
  files, not that the reviews are adequate. Artifact attestations need a
  public repository or a GitHub plan that supports them for private ones.
  The Rust sample project in this repository shows the wider experiments,
  including SBOM quality checks.

With no technical checks configured, the technical result is `Passed`
because there is nothing to fail.

## Gemara exports

Besides the Control Catalog (L2) and the Evaluation Log (L5), the kit
writes three Gemara v1.6.0 documents whose schemas are still experimental:

- `guidance/openchain-guidance-catalog.json`, a Guidance Catalog (L1) with
  one guideline per checklist question. It is the source of the checklist.
  `evaluate/catalog.py` generates the Control Catalog from it, and the
  evaluator reads the Control Catalog.
- `output/gemara-policy.json`, a Policy (L3) with the scope, the imported
  guidance and controls, one assessment plan per item, the review and
  technical-check methods and the release and declaration gates. A
  project-specific `instruction` becomes an assessment requirement
  modification. The policy text stays in `POLICY.md`.
- `output/gemara-enforcement.json`, an Enforcement Log (L6) with one action
  per gate, citing the items that are not `Passed`.

The kit also writes `output/gemara-reviews-<login>.json`, an Evaluation
Log (L5) of each reviewer's recorded answers. A `yes` is `Passed` and a
`no` is `Failed`; each entry cites the reviewed files with the recorded
SHA-256 as evidence. Pending answers are not reviews and are left out.
The logs are derived from the review records, which stay the source.

```bash
python selfcert-kit/export/gemara.py policy
python selfcert-kit/export/gemara.py enforcement   # after evaluate and decide
python selfcert-kit/export/gemara.py reviews
python selfcert-kit/evaluate/parity.py output/gemara-checklist-evaluation.json output/pvtr-checklist-evaluation.json
```

The Policy states the review age limit as a parameter of each assessment
plan, and references the evidence mapping and `selfcert.json` as local
supplements for what a Policy cannot state. `evaluate` also writes the
technical results as `output/gemara-technical-evaluation.json`, an
Evaluation Log of the Control Catalog `output/gemara-technical-checks.json`
with one control per configured check, and the outcomes of a project's own
hooks as `output/gemara-project-checks.json`, an Evaluation Log of the
checklist catalog with the project conditions as evidence.
The selfcert-pvtr plugin evaluates from the Policy, the review logs and
these supplements; `parity.py` compares its log with the kit's.

The Python evaluation does not read the Policy or the Enforcement Log, and
`selfcert.py decide` reads the Evaluation Log rather than `readiness.json`.
Because the checklist comes from the Guidance Catalog, a change to that
experimental schema can affect the evaluation.

What Gemara v1.6.0 cannot express is kept in local supplements, each
listed with the condition for removing it in
[GEMARA-SUPPLEMENTS.md](GEMARA-SUPPLEMENTS.md).

How the paraphrased questions correspond to the official checklists is
recorded in [docs/CHECKLIST-CROSSWALK.md](docs/CHECKLIST-CROSSWALK.md), and
the rule for the two periodic review questions in
[docs/REVIEW-DATES.md](docs/REVIEW-DATES.md). The research records of the
experiment behind the kit are in
[self-assessment-automation/lab](https://github.com/self-assessment-automation/lab).

How the four repositories and the Gemara documents fit together is shown in [self-assessment-automation/lab](https://github.com/self-assessment-automation/lab#how-the-repositories-fit-together).

## Templates

`init` creates `selfcert.json`, `POLICY.md`, `compliance/PROCEDURES.md`,
`compliance/checklist.json`, `compliance/parameters.json`, an empty
`compliance/technical-results.json` and empty records under
`compliance/records/`. The default evidence mapping points each checklist
item to the policy, the procedures or a record. Adjust it to your project.
The templates are concise starting points, not legal advice. They are
dedicated to the public domain under [CC0-1.0](LICENSES/CC0-1.0.txt),
so you can adopt and edit them without attribution. The minimal example
is under CC0-1.0 too. The rest of the kit is licensed under Apache-2.0.

## Contents

| Path | Gemara layer | Purpose |
| --- | --- | --- |
| `guidance/openchain-guidance-catalog.json` | L1, Gemara Guidance Catalog (experimental) | The 69 paraphrased checklist questions as guidelines; the source of the checklist |
| `guidance/sources.json` | L1, local format | The pinned official checklists, with commit and SHA-256 |
| `controls/openchain-checklist-controls.json` | L2, Gemara Control Catalog | One control per question, linked to its guideline, generated from the Guidance Catalog and read by the evaluator |
| `evaluate/selfcert.py` | L5 and L6 | Evaluation, Gemara Evaluation Log and fail-closed decision |
| `evaluate/review_dates.py` | L5 | Calendar checks for the two periodic review questions |
| `evaluate/catalog.py` | L1 and L2 | Reads the Guidance Catalog, checks its sources, and regenerates or checks the Control Catalog |
| `export/cdxa.py` | | CycloneDX 1.7 attestation export and pinned schema validation |
| `export/gemara.py` | L3, L5 and L6 | Policy and Enforcement Log (experimental) and the reviewers' Evaluation Logs |
| `evaluate/parity.py` | L5 | Compares two checklist Evaluation Logs item by item |
| `templates/` | L3 and L4, local format | Policy, procedures, evidence mapping and empty records for a new project |
| `init.py` | | Copies the templates into a project |
| `examples/minimal/` | L3 and L4, local format | Project created by `init`, evaluated in CI |
| `.github/workflows/selfcert.yml` | | Reusable workflow for evaluation, Gemara and CDXA validation and upload |

## Configuration

A project supplies three things:

- `selfcert.json` with the locations of its records and settings
- an evidence mapping with one entry per checklist ID. Each entry may list
  `candidateEvidence`, `technicalChecks`, `owner` and a project-specific
  `instruction`. Items with technical checks are evaluated as `hybrid`,
  and the others as `manual`.
- maintainer reviews, and optionally technical results as
  `[{"id": "<check>", "exit": 0}]`

Checks listed in `gatingChecks` in `selfcert.json` decide the technical
result. Other configured checks only inform the items they are assigned
to, which suits evidence that is not available on the first run.

A mapping entry can also name `recordRequirements`, the record fields that
must be filled for a `yes` answer, and `conditionalEvidence`, evidence that
applies only under a condition the project reports, such as a distributed
binary.

```bash
python kit/evaluate/selfcert.py evaluate --config selfcert.json
python kit/evaluate/selfcert.py decide --config selfcert.json
```

An item is `Passed` only when an authorized reviewer answered `yes` with a
rationale within the age limit, every candidate evidence file was reviewed
with a matching SHA-256 digest, and its technical checks succeeded. A `no`
answer or a failed technical check gives `Failed`. A missing technical
result gives `Unknown`. Every other case, for example a pending, stale or
outdated review, gives `Needs Review`, which asks the maintainer to act.
These are Gemara result values, ordered `Failed`, `Unknown`,
`Needs Review`, `Passed` from the most severe. Editing reviewed evidence
returns the item to `Needs Review`.

See [selfcert.json](https://github.com/TakashiNinjouji/selfcert-example/blob/main/selfcert.json) in
selfcert-example for a configuration with technical checks.

Set `timezone` in `selfcert.json`, for example `Asia/Tokyo`, so that a
review dated in the maintainer's local time is not treated as future-dated
by a runner in UTC.

## Limits

- Every item needs a maintainer review. Technical checks can fail an item
  or support a review, but they cannot pass it alone. The kit records and
  checks reviews. It does not decide whether the underlying activity is
  adequate.
- Schema validation checks the structure of the Gemara and CDXA
  documents, not their substance.
- The evaluation uses only the L2 catalog and the L5 log. The L1, L3 and L6
  Gemara documents are reference exports to experimental schemas.

## Feedback and contributions

Feedback on the evidence model, the evaluation rules and their limits is
welcome. For public issues, include the commit or CI run and the steps to
reproduce. Follow the DCO and REUSE requirements when contributing, and
use the private reporting process for vulnerabilities.
[Issues](https://github.com/TakashiNinjouji/selfcert-kit/issues) ·
[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## Development

```bash
python -m unittest discover -s tests
python evaluate/catalog.py --check
```

CI also runs REUSE lint, evaluates the minimal example with the reusable
workflow and compares the results with the selfcert-pvtr plugin.
[selfcert-example](https://github.com/TakashiNinjouji/selfcert-example)
runs further end-to-end tests with a real project.

## License

Licensed under [Apache-2.0](LICENSE). The templates in
[templates/](templates/) and the [minimal example](examples/minimal/) are
dedicated to the public domain under [CC0-1.0](LICENSES/CC0-1.0.txt).
[REUSE.toml](REUSE.toml) records the license of each file. The checklist
catalogs paraphrase the official OpenChain self-certification checklists,
which are dedicated to the public domain under CC0-1.0 and remain
authoritative; [guidance/sources.json](guidance/sources.json) pins them.
Copyright 2026 selfcert-kit contributors.

OpenChain is a trademark of the Linux Foundation. This project is not
affiliated with or endorsed by the OpenChain Project, the Gemara project
or the Privateer project.
