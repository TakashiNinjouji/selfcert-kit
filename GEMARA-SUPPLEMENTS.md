# Gemara gaps and local supplements

The kit writes Gemara v1.6.0 documents wherever the schemas can express
what the evaluation needs. Where they cannot, it uses a local file or a
convention, kept separate so that it can be removed once Gemara covers
the need. Each gap is described in the
[feedback drafts](https://github.com/TakashiNinjouji/selfcert-example/blob/main/docs/GEMARA-FEEDBACK.md),
which have not been posted yet.

| Local supplement or convention | What Gemara v1.6.0 cannot state | Feedback | Remove when |
| --- | --- | --- | --- |
| [guidance/sources.json](guidance/sources.json) | A structured digest of the pinned OpenChain checklists cited by the Guidance Catalog | 7 | A mapping reference can carry a digest |
| The evidence mapping, `compliance/checklist.json`, referenced from the Policy as `SELFCERT-EVIDENCE-MAPPING` | The files, conditional files and record fields a review must cover; `evidence-requirements` is prose | 8 | An assessment plan can list required evidence |
| `selfcert.json`, referenced from the Policy as `SELFCERT-CONFIG` | Where the review records, operational records and technical results are | 8 | As above, or evidence locations are part of the Policy |
| Project conditions, such as a distributed binary, recorded as `Condition` evidence in `gemara-project-checks.json` | A project fact that decides which evidence a review must cover | 8 | An assessment plan can state conditional evidence |
| The review age as a parameter repeated in all 69 assessment plans | A parameter shared by every plan | 3 | A Policy can define parameters for all plans |
| The review method repeated in full in all 69 assessment plans | A plan that refers to a method defined once | 2 | A plan can refer to a method by `id` |
| One review Evaluation Log per reviewer, with the reviewer as the log author | Who performed an individual assessment | 9 | An assessment log can name its executor |
| An Enforcement Log action that cites every `Passed` entry when the gate stays closed for another reason | A justification that is not an evaluation result | 4 | A justification can name a policy constraint |
| Entry IDs written as `reference-id` in `entries` of a multi-entry mapping | A separate entry identifier at that level | 1 | Convention only; follows the schema's own test data |

The [selfcert-pvtr](https://github.com/TakashiNinjouji/selfcert-pvtr)
plugin also corrects its Privateer SDK output: one log per suite in a
list, the `v1.5.0` stamp, an assessment message taken from the last step,
and empty `steps` for requirements without steps. These are SDK matters,
not schema gaps.
