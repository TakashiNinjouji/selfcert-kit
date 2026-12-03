# SPDX-License-Identifier: Apache-2.0
"""Export a project's policy (L3) and enforcement results (L6) as Gemara v1.6.0 documents.

  python kit/export/gemara.py policy --config selfcert.json       # output/gemara-policy.json
  python kit/export/gemara.py enforcement --config selfcert.json  # output/gemara-enforcement.json
  python kit/export/gemara.py reviews --config selfcert.json      # output/gemara-reviews-<login>.json

The Policy and Enforcement Log schemas are experimental in Gemara v1.6.0.
They are generated from the kit configuration, the evidence mapping, the
Evaluation Log and output/decision.json. The review logs are Evaluation
Logs (L5) of the maintainer reviews, one per reviewer, derived from the
review records without changing them. The Python evaluation does not read
these documents; the selfcert-pvtr plugin evaluates from the Policy and the
review logs. The Guidance Catalog (L1) is the source of the checklist, and
kit/evaluate/catalog.py generates the Control Catalog from it.
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / 'evaluate'))
import catalog  # noqa: E402
import selfcert  # noqa: E402

GEMARA_VERSION = catalog.GEMARA_VERSION
CI = {'id': 'selfcert-ci', 'name': 'selfcert CI', 'type': 'Software'}
REVIEW_METHOD = 'EV-REVIEW'
RELEASE_GATE = 'EM-RELEASE-GATE'
DECLARATION_GATE = 'EM-DECLARATION-GATE'
EVALUATION_LOG_ID = selfcert.CATALOG_ID + '-EVAL'
REPOSITORY_ID = 'PROJECT-REPOSITORY'
EVIDENCE_MAPPING_ID = 'SELFCERT-EVIDENCE-MAPPING'
CONFIG_ID = 'SELFCERT-CONFIG'
MAX_AGE_PARAMETER = 'max-review-age-days'
REVIEW_STEP = 'maintainer-review'
STEPS = {RELEASE_GATE: 'kit/evaluate/selfcert.py:decision#releaseStatus',
         DECLARATION_GATE: 'kit/evaluate/selfcert.py:decision#declarationStatus'}


def policy_id(config):
    return config.get('target', {}).get('id', 'project').upper() + '-POLICY'


def maintainers(config):
    return [{'name': r, 'social': 'https://github.com/' + r} for r in config.get('reviewers', [])] or [{'name': 'Maintainer'}]


def policy_version(root):
    """The version stated on the first lines of POLICY.md, if any."""
    path = Path(root) / 'POLICY.md'
    if not path.is_file():
        return None
    match = re.search(r'^Version ([0-9][^\s.]*(?:\.[0-9]+)*)', path.read_text(), re.M)
    return match.group(1) if match else None


def adoption(config, rows, reviews):
    """The date the maintainer recorded adoption of the policy, from the reviews of the policy items."""
    from zoneinfo import ZoneInfo
    cited = {r['id'] for r in rows if 'POLICY.md' in r['candidateEvidence']}
    dates = sorted(x['reviewedAt'] for x in reviews
                   if x.get('id') in cited and x.get('answer') == 'yes' and x.get('reviewedAt'))
    if not dates:
        return None
    day = dt.date.fromisoformat(dates[0])
    zone = ZoneInfo(config.get('timezone', 'UTC'))
    return dt.datetime.combine(day, dt.time(), zone).isoformat()


def evidence_text(row, config):
    parts = []
    if row['candidateEvidence']:
        parts.append('Maintainer review recording the SHA-256 of ' + ', '.join(row['candidateEvidence']))
    else:
        parts.append('Maintainer review')
    for condition, paths in sorted(row.get('conditionalEvidence', {}).items()):
        parts.append(f'when {condition}, also ' + ', '.join(paths))
    for record, fields in sorted(row.get('recordRequirements', {}).items()):
        parts.append(f'non-empty {", ".join(fields)} in {record}')
    if row['technicalChecks']:
        parts.append('technical checks ' + ', '.join(row['technicalChecks']))
    return '; '.join(parts) + f". A review older than {config.get('maxReviewAgeDays', 365)} days does not count."


def check_method(check, gating):
    return {'id': 'EV-CHECK-' + check.upper(), 'type': 'Behavioral', 'mode': 'Automated',
            'required': check in gating, 'executor': CI,
            'description': f"Technical check {check}; " + ('decides the technical result' if check in gating
                                                           else 'informs the items it is assigned to')}


def build_policy(config, rows, reviews, generic_instructions, root='.'):
    reviewers = maintainers(config)
    gating = set(selfcert.gating_checks(config)) if config.get('technicalChecks') else set()
    review = {'id': REVIEW_METHOD, 'type': 'Intent', 'mode': 'Manual', 'required': True,
              'executor': {'id': 'maintainer', 'name': ', '.join(c['name'] for c in reviewers), 'type': 'Human'},
              'description': ('Authorized maintainer answers yes with a rationale and the SHA-256 of each '
                              'reviewed evidence file; editing reviewed evidence voids the review')}
    checks = {c: check_method(c, gating) for c in config.get('technicalChecks', [])}
    plans, modifications = [], []
    for row in rows:
        plans.append({
            'id': 'AP-' + row['id'],
            'requirement-id': row['id'] + '-01',
            'frequency': 'Every evaluation',
            'evaluation-methods': [review] + [checks[c] for c in row['technicalChecks'] if c in checks],
            'evidence-requirements': evidence_text(row, config),
            # Repeated in every plan; Gemara v1.6.0 has no policy-level parameters.
            'parameters': [{'id': MAX_AGE_PARAMETER, 'label': 'Maximum review age in days',
                            'description': 'A maintainer review older than this many days does not count',
                            'accepted-values': [str(config.get('maxReviewAgeDays', 365))]}],
        })
        if row['instruction'] != generic_instructions[row['id']]:
            modifications.append({
                'id': 'MOD-' + row['id'], 'target-id': row['id'] + '-01', 'modification-type': 'Modify',
                'modification-rationale': 'Project-specific instruction in the evidence mapping',
                'text': row['instruction']})
    catalog_import = {'reference-id': selfcert.CATALOG_ID}
    if modifications:
        catalog_import['assessment-requirement-modifications'] = modifications
    target = config.get('target', {})
    metadata = {
        'id': policy_id(config), 'type': 'Policy', 'gemara-version': GEMARA_VERSION,
        'description': ('Structure of the self-certification policy: scope, imported checklist guidance and '
                        'controls, assessment plans and gates. The policy text is POLICY.md.'),
        'author': {'id': 'maintainer', 'name': reviewers[0]['name'], 'type': 'Human'},
        'mapping-references': [
            catalog.guidance_reference(),
            {'id': selfcert.CATALOG_ID, 'title': 'OpenChain self-certification checklist controls',
             'version': GEMARA_VERSION,
             'description': 'Gemara Control Catalog in kit/controls/openchain-checklist-controls.json'},
            {'id': 'POLICY-TEXT', 'title': 'Policy text', 'version': policy_version(root) or 'unversioned',
             'url': 'file:POLICY.md'},
            # Local supplements for what a Gemara v1.6.0 Policy cannot state.
            {'id': EVIDENCE_MAPPING_ID, 'title': 'Evidence mapping (local supplement)', 'version': GEMARA_VERSION,
             'description': ('Evidence files, conditional evidence and record fields that each review must '
                             'cover; evidence-requirements in an assessment plan is prose'),
             'url': 'file:' + config['mapping']},
            {'id': CONFIG_ID, 'title': 'Kit configuration (local supplement)', 'version': GEMARA_VERSION,
             'description': 'Locations of the review records, operational records and technical results',
             'url': 'file:selfcert.json'},
        ],
    }
    version = policy_version(root)
    if version:
        metadata['version'] = version
    doc = {
        'title': f"{target.get('name', 'Project')} self-certification policy",
        'metadata': metadata,
        'contacts': {'responsible': reviewers, 'accountable': reviewers},
        'scope': {'in': {'groups': [catalog.GROUP['id']]}},
        'imports': {'guidance': [{'reference-id': catalog.GUIDANCE_ID}], 'catalogs': [catalog_import]},
        'adherence': {
            'evaluation-methods': [review] + list(checks.values()),
            'assessment-plans': plans,
            'enforcement-methods': [
                {'id': RELEASE_GATE, 'type': 'Gate', 'mode': 'Automated', 'required': True, 'executor': CI,
                 'description': ('Release stays BLOCKED unless every item is Passed, the technical result is '
                                 'Passed and no other blocker remains')},
                {'id': DECLARATION_GATE, 'type': 'Gate', 'mode': 'Automated', 'required': True, 'executor': CI,
                 'description': 'The kit never issues a declaration; the status stays NOT_DECLARED'},
            ],
            'non-compliance': ('An item that is not Passed keeps the release blocked and the declaration '
                               'withheld until a maintainer review and the linked checks support it.'),
        },
    }
    adopted = adoption(config, rows, reviews)
    if adopted:
        doc['implementation-plan'] = {
            'evaluation-timeline': {'start': adopted, 'notes': 'Evaluated on each run of the configured workflow'},
            'enforcement-timeline': {'start': adopted, 'notes': 'Gates apply from the recorded adoption'},
        }
    return doc


def finding(item, policy):
    return {'result': item['result'],
            'requirement': {'reference-id': selfcert.CATALOG_ID, 'entry-id': item['id'] + '-01'},
            'plan': {'reference-id': policy, 'entry-id': 'AP-' + item['id']},
            'log': {'reference-id': EVALUATION_LOG_ID, 'entry-id': item['id']}}


def build_enforcement(config, decision, log):
    """One action per gate, justified by the Evaluation Log entries that are not Passed."""
    policy = policy_id(config)
    items = [{'id': k, 'result': v} for k, v in selfcert.log_results(log).items()]
    stamp = next((a['end'] for e in log.get('evaluations', []) for a in e.get('assessment-logs', [])), None)
    stamp = stamp or dt.datetime.now(dt.timezone.utc).isoformat()
    open_items = [x for x in items if x['result'] != 'Passed']
    blockers = decision.get('blockers', [])

    def action(method, blocked, message):
        if blocked:
            # Without an open item the block rests on other blockers; cite every entry, which are all Passed.
            cited = open_items or items
            disposition = 'Enforced'
        else:
            # An open gate rests on Passed results only.
            cited, disposition = [x for x in items if x['result'] == 'Passed'], 'Clear'
        return {'disposition': disposition, 'method': {'reference-id': policy, 'entry-id': method},
                'message': message, 'start': stamp, 'end': stamp, 'steps': [STEPS[method]],
                'justification': {'assessments': [finding(x, policy) for x in cited]}}

    release_blocked = decision.get('releaseStatus') != 'READY'
    declared = decision.get('declarationStatus') not in (None, 'NOT_DECLARED')
    actions = [
        action(RELEASE_GATE, release_blocked,
               f"Release {decision.get('releaseStatus')}: " + (', '.join(blockers) or 'no blockers')),
        action(DECLARATION_GATE, not declared,
               f"Declaration {decision.get('declarationStatus')}; {len(open_items)} items not Passed"),
    ]
    dispositions = {a['disposition'] for a in actions}
    target = log.get('target') or {'id': 'project', 'name': 'project', 'type': 'Software'}
    return {
        'metadata': {
            'id': config.get('target', {}).get('id', 'project').upper() + '-ENFORCEMENT',
            'type': 'EnforcementLog', 'gemara-version': GEMARA_VERSION,
            'description': 'Release and declaration gates applied to the latest evaluation',
            'author': CI,
            'mapping-references': [
                {'id': policy, 'title': 'Self-certification policy', 'version': GEMARA_VERSION,
                 'description': 'Gemara Policy in gemara-policy.json'},
                {'id': selfcert.CATALOG_ID, 'title': 'OpenChain self-certification checklist controls',
                 'version': GEMARA_VERSION},
                {'id': EVALUATION_LOG_ID, 'title': 'Checklist evaluation log', 'version': target.get('version', 'local'),
                 'description': 'Gemara Evaluation Log in gemara-checklist-evaluation.json'},
            ],
        },
        'target': target,
        'disposition': 'Enforced' if 'Enforced' in dispositions else 'Clear',
        'actions': actions,
    }


def review_start(day, config):
    from zoneinfo import ZoneInfo
    zone = ZoneInfo(config.get('timezone', 'UTC'))
    return dt.datetime.combine(dt.date.fromisoformat(day), dt.time(), zone).isoformat()


def build_review_logs(config, rows, reviews, version='local'):
    """One Gemara Evaluation Log (L5) per reviewer, with an entry for each recorded yes or no.

    Pending answers are not reviews and are left out. Each entry cites the
    reviewed files with the SHA-256 the maintainer recorded.
    """
    policy = policy_id(config)
    target = config.get('target', {})
    summaries = {r['id']: r['summary'] for r in rows}
    by_reviewer = {}
    for review in reviews:
        if review.get('answer') not in ('yes', 'no') or not review.get('reviewer') or not review.get('reviewedAt'):
            continue
        by_reviewer.setdefault(review['reviewer'], []).append(review)
    logs = {}
    for login, entries in sorted(by_reviewer.items()):
        evaluations = []
        for review in entries:
            item = review['id']
            start = review_start(review['reviewedAt'], config)
            result = 'Passed' if review['answer'] == 'yes' else 'Failed'
            # The rationale as recorded; an empty one stays empty so that evaluators can reject it.
            message = str(review.get('rationale') or '').strip()
            assessment = {
                'requirement': {'reference-id': selfcert.CATALOG_ID, 'entry-id': item + '-01'},
                'plan': {'reference-id': policy, 'entry-id': 'AP-' + item},
                'description': 'Maintainer review of the evidence for this question',
                'result': result, 'message': message, 'applicability': ['project'],
                'steps': [REVIEW_STEP], 'steps-executed': 1, 'start': start, 'end': start,
            }
            evidence = [{'id': f'{item}-E{n}', 'type': 'File', 'collected-at': start,
                         'source': {'reference-id': REPOSITORY_ID, 'coordinate': ref['path'],
                                    'digest': 'sha256:' + ref['sha256']}}
                        for n, ref in enumerate(review.get('evidence') or [], 1)
                        if isinstance(ref, dict) and ref.get('path') and ref.get('sha256')]
            if evidence:
                assessment['evidence'] = evidence
            evaluations.append({'name': summaries.get(item, item), 'result': result, 'message': message,
                                'control': {'reference-id': selfcert.CATALOG_ID, 'entry-id': item},
                                'assessment-logs': [assessment]})
        logs[login] = {
            'metadata': {
                'id': f"{target.get('id', 'project').upper()}-REVIEWS-{login.upper()}",
                'type': 'EvaluationLog', 'gemara-version': GEMARA_VERSION,
                'description': ('Maintainer reviews of the checklist questions, derived from '
                                + config['reviews'] + '; the records stay the source'),
                'author': {'id': login, 'name': login, 'type': 'Human'},
                'mapping-references': [
                    {'id': selfcert.CATALOG_ID, 'title': 'OpenChain self-certification checklist controls',
                     'version': GEMARA_VERSION},
                    {'id': policy, 'title': 'Self-certification policy', 'version': GEMARA_VERSION,
                     'description': 'Gemara Policy in gemara-policy.json'},
                    {'id': REPOSITORY_ID, 'title': 'Project repository', 'version': version,
                     'description': 'Evidence paths are relative to the repository root'},
                ],
            },
            'target': {'id': target.get('id', 'project'), 'name': target.get('name', 'project'),
                       'type': 'Software', 'version': version},
            'result': selfcert.worst(e['result'] for e in evaluations),
            'evaluations': evaluations,
        }
    return logs


def generic_instructions():
    return {x['id']: x['instruction'] for x in selfcert.load_guidance()['items']}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('policy', 'enforcement', 'reviews'))
    parser.add_argument('--config', default='selfcert.json')
    args = parser.parse_args(argv)
    config = selfcert.load_config(args.config)
    root = Path(args.config).resolve().parent
    out = root / config.get('output', 'output')
    out.mkdir(exist_ok=True)
    if args.command == 'policy':
        rows = selfcert.load_rows(config, root)
        reviews = selfcert.read_json(root, config['reviews'])
        doc = build_policy(config, rows, reviews, generic_instructions(), root)
        path = out / 'gemara-policy.json'
    elif args.command == 'reviews':
        import os
        rows = selfcert.load_rows(config, root)
        reviews = selfcert.read_json(root, config['reviews'])
        for old in out.glob('gemara-reviews-*.json'):
            old.unlink()
        logs = build_review_logs(config, rows, reviews, os.getenv('GITHUB_SHA', 'local'))
        for login, doc in logs.items():
            path = out / f'gemara-reviews-{login}.json'
            path.write_text(json.dumps(doc, indent=2) + '\n')
            print('wrote', path.relative_to(root).as_posix())
        if not logs:
            print('no recorded reviews; no review log written')
        return
    else:
        read = lambda name: json.loads((out / name).read_text())
        doc = build_enforcement(config, read('decision.json'), read('gemara-checklist-evaluation.json'))
        path = out / 'gemara-enforcement.json'
    path.write_text(json.dumps(doc, indent=2) + '\n')
    print('wrote', path.relative_to(root).as_posix())


if __name__ == '__main__':
    main()
