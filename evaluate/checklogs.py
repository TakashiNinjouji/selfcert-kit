# SPDX-License-Identifier: Apache-2.0
"""Technical results and project-specific checks as Gemara v1.6.0 documents.

The kit's evaluation reads these results directly. Other evaluators, such
as the selfcert-pvtr Privateer plugin, read them from these documents:

- gemara-technical-checks.json, a Control Catalog with one control per
  configured technical check;
- gemara-technical-evaluation.json, an Evaluation Log of that catalog
  from the technical results;
- gemara-project-checks.json, an Evaluation Log of the checklist catalog
  with the outcome of the project's own hooks for each item they affect,
  and the project conditions as evidence.
"""
import os

CATALOG_ID = 'OPENCHAIN-SELFCERT'
TECHNICAL_ID = 'SELFCERT-TECHNICAL-CHECKS'
GEMARA_VERSION = '1.6.0'
MISSING = 127
CI = {'id': 'selfcert-ci', 'name': 'selfcert CI', 'type': 'Software'}


def policy_id(config):
    """Identifier of the project's Gemara Policy written by export/gemara.py."""
    return config.get('target', {}).get('id', 'project').upper() + '-POLICY'


def review_log_id(config, login):
    """Identifier of a reviewer's Evaluation Log written by export/gemara.py."""
    return f"{config.get('target', {}).get('id', 'project').upper()}-REVIEWS-{login.upper()}"


def control_id(check):
    return 'CHECK-' + check.upper()


def target(config):
    t = config.get('target', {})
    return {'id': t.get('id', 'project'), 'name': t.get('name', 'project'),
            'type': 'Software', 'version': os.getenv('GITHUB_SHA', 'local')}


def technical_catalog(config):
    """A Control Catalog with one control per technical check, or None without checks."""
    checks = config.get('technicalChecks', [])
    if not checks:
        return None
    gating = set(config.get('gatingChecks', checks))
    group = {'id': 'technical', 'title': 'Technical checks', 'description': 'Checks run by the project CI'}
    controls = [{
        'id': control_id(c), 'title': 'Technical check ' + c,
        'objective': 'The configured technical check ' + c + ' succeeds'
                     + (' and decides the technical result' if c in gating else ''),
        'group': 'technical',
        'assessment-requirements': [{'id': control_id(c) + '-01', 'text': f'The check {c} exits 0',
                                     'applicability': ['project'], 'state': 'Active'}],
        'state': 'Active',
    } for c in checks]
    return {
        'metadata': {
            'id': TECHNICAL_ID, 'type': 'ControlCatalog', 'gemara-version': GEMARA_VERSION,
            'description': 'The technical checks configured in selfcert.json',
            'author': CI,
            'applicability-groups': [{'id': 'project', 'title': 'Project',
                                      'description': 'Supplied software and the program that governs it'}],
        },
        'title': 'Technical checks', 'groups': [group], 'controls': controls,
    }


def technical_log(config, technical, stamp):
    """An Evaluation Log of the technical checks: exit 0 Passed, 127 or no result Unknown, else Failed."""
    checks = config.get('technicalChecks', [])
    if not checks:
        return None
    exits = {t['id']: t['exit'] for t in technical}
    evaluations = []
    for c in checks:
        code = exits.get(c, MISSING)
        result = 'Passed' if code == 0 else 'Unknown' if code == MISSING else 'Failed'
        message = f'Check {c} exited {code}' if c in exits else f'No result for check {c}'
        ref = lambda e: {'reference-id': TECHNICAL_ID, 'entry-id': e}
        evaluations.append({
            'name': 'Technical check ' + c, 'result': result, 'message': message, 'control': ref(control_id(c)),
            'assessment-logs': [{
                'requirement': ref(control_id(c) + '-01'), 'description': f'Run the check {c}',
                'result': result, 'message': message, 'applicability': ['project'],
                'steps': [c], 'steps-executed': 1, 'start': stamp, 'end': stamp,
                'evidence': [{'id': c + '-exit', 'type': 'ExitCode', 'collected-at': stamp, 'payload': code}],
            }],
        })
    return _log(config, TECHNICAL_ID + '-EVAL', 'Results of the configured technical checks',
                TECHNICAL_ID, 'Technical checks in gemara-technical-checks.json', evaluations)


def project_checks_log(rows, checks, stamp, config):
    """An Evaluation Log of the items the project's hooks affect, or None without hooks.

    An item hook issue gives Unknown, as in the kit's evaluation; an issue
    of an evidence hook gives Needs Review for each item that requires that
    evidence. The outcomes apply to a yes answer only. The conditions are
    recorded as evidence of every entry.
    """
    from selfcert import required_evidence
    items, evidence = checks.get('items', {}), checks.get('evidence', {})
    conditions = checks.get('conditions', {})
    if not items and not evidence and not conditions:
        return None
    payload = [{'id': 'condition-' + k, 'type': 'Condition', 'collected-at': stamp, 'payload': bool(v)}
               for k, v in sorted(conditions.items())]
    evaluations = []
    for row in rows:
        required = required_evidence(row, conditions)
        hooked = [p for p in evidence if p in required]
        if row['id'] not in items and not hooked:
            continue
        unknown = list(items.get(row['id'], []))
        review = [i for p in hooked for i in evidence[p]]
        result = 'Unknown' if unknown else 'Needs Review' if review else 'Passed'
        message = '; '.join(unknown + review) or 'Project-specific checks reported no issue'
        steps = (['item-check'] if row['id'] in items else []) + ['evidence-check:' + p for p in hooked]
        ref = lambda e: {'reference-id': CATALOG_ID, 'entry-id': e}
        log = {'requirement': ref(row['id'] + '-01'), 'description': 'Project-specific checks for this question',
               'result': result, 'message': message, 'applicability': ['project'],
               'steps': steps, 'steps-executed': len(steps), 'start': stamp, 'end': stamp}
        if payload:
            log['evidence'] = payload
        evaluations.append({'name': row['summary'], 'result': result, 'message': message,
                            'control': ref(row['id']), 'assessment-logs': [log]})
    if not evaluations:
        # Conditions without hooked items still have to reach other evaluators.
        row = rows[0]
        ref = lambda e: {'reference-id': CATALOG_ID, 'entry-id': e}
        log = {'requirement': ref(row['id'] + '-01'), 'description': 'Project conditions',
               'result': 'Not Run', 'message': 'No project-specific check for this question',
               'applicability': ['project'], 'steps': ['conditions'], 'steps-executed': 0}
        if payload:
            log['evidence'] = payload
        evaluations.append({'name': row['summary'], 'result': 'Not Run', 'message': log['message'],
                            'control': ref(row['id']), 'assessment-logs': [log]})
    return _log(config, CATALOG_ID + '-PROJECT-CHECKS', 'Outcomes of project-specific checks; apply to yes answers',
                CATALOG_ID, 'OpenChain self-certification checklist controls', evaluations)


def _log(config, log_id, description, catalog, catalog_title, evaluations):
    severity = ('Failed', 'Unknown', 'Needs Review', 'Passed', 'Not Run')
    present = {e['result'] for e in evaluations}
    return {
        'metadata': {
            'id': log_id, 'type': 'EvaluationLog', 'gemara-version': GEMARA_VERSION,
            'description': description, 'author': CI,
            'mapping-references': [{'id': catalog, 'title': catalog_title, 'version': GEMARA_VERSION}],
        },
        'target': target(config),
        'result': next(s for s in severity if s in present),
        'evaluations': evaluations,
    }
