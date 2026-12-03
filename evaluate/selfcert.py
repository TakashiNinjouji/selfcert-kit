# SPDX-License-Identifier: Apache-2.0
"""Evaluate OpenChain self-certification evidence and write Gemara records.

The evaluator checks that each of the 69 checklist items has a maintainer
review bound to evidence digests. It does not judge whether the underlying
activity is adequate, and it never issues a declaration.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalog  # noqa: E402
from review_dates import QUESTIONS, check_dates  # noqa: E402

KIT = Path(__file__).resolve().parents[1]
CATALOG_ID = catalog.CATALOG_ID
# Gemara result values, from the most to the least severe. Needs Review means
# a maintainer has to act; Unknown means technical evidence is missing.
SEVERITY = ('Failed', 'Unknown', 'Needs Review', 'Passed')
EXPECTED = {f'OC-{s}-{i:02}' for s, n in [('5230', 34), ('18974', 35)] for i in range(1, n + 1)}
COMPLETENESS = {'5230': 'OC-5230-33', '18974': 'OC-18974-34'}
ROW_FIELDS = ('id', 'standard', 'checklistOrdinal', 'summary', 'instruction',
              'candidateEvidence', 'technicalChecks', 'method', 'owner')
# conditionalEvidence: {"<condition>": [paths]} adds evidence only when the
# project reports the condition as true, for example a distributed binary.
# recordRequirements: {"<record path>": [fields]} names the record fields that
# must be non-empty for a "yes" answer to this item.
OPTIONAL_FIELDS = ('conditionalEvidence', 'recordRequirements')


def read_json(root, path):
    return json.loads((Path(root) / path).read_text())


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_config(path='selfcert.json'):
    return json.loads(Path(path).read_text())


def today(config, at=None):
    """Today's date in the project's time zone, so local review dates are not in the future."""
    from zoneinfo import ZoneInfo
    at = at or dt.datetime.now(dt.timezone.utc)
    return at.astimezone(ZoneInfo(config.get('timezone', 'UTC'))).date()


def worst(results):
    """The most severe of the given Gemara results, Passed for none."""
    present = set(results)
    return next((s for s in SEVERITY if s in present), 'Passed')


def load_guidance():
    """The 69 questions from the Gemara Guidance Catalog with the pinned sources."""
    return catalog.read_guidance()


def merge_rows(guidance, mapping):
    """Combine the checklist items with a project's evidence mapping.

    guidance is {'items': [...], 'defaultMethod': ...}; load_rows passes the
    items read from the Gemara Control Catalog.
    """
    items = {x['id']: x for x in guidance['items']}
    project = {x['id']: x for x in mapping}
    if (len(items) != len(guidance['items']) or len(project) != len(mapping)
            or set(items) != EXPECTED or set(project) != EXPECTED):
        raise ValueError('Checklist IDs missing, duplicated or unexpected')
    rows = []
    for item in guidance['items']:
        entry = project[item['id']]
        checks = list(entry.get('technicalChecks', []))
        row = {
            **item,
            'instruction': entry.get('instruction', item['instruction']),
            'candidateEvidence': list(entry.get('candidateEvidence', [])),
            'technicalChecks': checks,
            'method': 'hybrid' if checks else guidance.get('defaultMethod', 'manual'),
            'owner': entry.get('owner', ''),
        }
        merged = {k: row[k] for k in ROW_FIELDS}
        for key in OPTIONAL_FIELDS:
            if key in entry:
                merged[key] = entry[key]
        rows.append(merged)
    return rows


def load_rows(config, root='.'):
    """Rows for evaluation: the Gemara Control Catalog's controls merged with the project mapping."""
    guidance = {'items': catalog.read_checklist(), 'defaultMethod': catalog.read_guidance()['defaultMethod']}
    return merge_rows(guidance, read_json(root, config['mapping']))


def has_standard(records, standard):
    return isinstance(records, list) and any(
        isinstance(record, dict) and str(record.get('standard')) == standard
        for record in records
    )


def required_evidence(row, conditions=None):
    """Return the evidence paths a review must cover under the given conditions."""
    conditions = conditions or {}
    paths = list(row['candidateEvidence'])
    for condition, extra in row.get('conditionalEvidence', {}).items():
        if conditions.get(condition):
            paths.extend(p for p in extra if p not in paths)
    return paths


def evaluate(rows, reviews, technical, today, config, *, root='.', reader=None,
             item_hooks=None, evidence_hooks=None, conditions=None):
    """Return one result per checklist item.

    item_hooks maps an item ID to a callable returning (issues, fields).
    The issues apply only to a ``yes`` answer, and the fields are added to
    the result. evidence_hooks maps an evidence path to a callable that
    returns issues for any ``yes`` answer that cites that path.
    """
    root = Path(root).resolve()
    out = (root / config.get('output', 'output')).resolve()
    reader = reader or (lambda path: read_json(root, path))
    item_hooks = item_hooks or {}
    evidence_hooks = evidence_hooks or {}
    for data in (rows, reviews):
        if len(data) != len(EXPECTED) or {x['id'] for x in data} != EXPECTED:
            raise ValueError('Checklist IDs missing, duplicated or unexpected')
    by_id = {x['id']: x for x in reviews}
    checks = {x['id']: x['exit'] for x in technical}
    if (len(checks) != len(technical) or not set(checks) <= set(config['technicalChecks'])
            or not set(gating_checks(config)) <= set(checks)):
        raise ValueError('Missing, duplicate or unexpected technical checks')
    records = config.get('records', {})
    conformance_path = records.get('conformance')
    try:
        conformance = reader(conformance_path) if conformance_path else {}
    except (OSError, ValueError):
        conformance = {}
    if not isinstance(conformance, dict):
        conformance = {}
    reviewers = set(config.get('reviewers', []))
    max_age = int(config.get('maxReviewAgeDays', 365))
    excluded = root / config['reviews']
    results = []
    for row in rows:
        review = by_id[row['id']]
        answer = review['answer']
        if answer not in ('yes', 'no', 'pending'):
            raise ValueError('Invalid answer: ' + row['id'])
        issues = []
        required = required_evidence(row, conditions)
        date_check = (
            check_dates(row['id'], conformance.get('reviews'), today)
            if row['id'] in QUESTIONS else None
        )
        for name in row['technicalChecks']:
            if checks.get(name) != 0:
                issues.append('Technical check not successful: ' + name)
        hook_issues, hook_fields = item_hooks[row['id']](row, review) if row['id'] in item_hooks else ([], {})
        if answer == 'yes':
            # Item hooks check technical evidence, so their issues make the result Unknown.
            issues.extend(hook_issues)
            if date_check is not None and date_check['status'] != 'PASS':
                issues.append('Completed conformance review date check: ' + date_check['status'])
            if review.get('reviewer') not in reviewers or not str(review.get('rationale') or '').strip():
                issues.append('Missing authorized reviewer or rationale')
            try:
                date = dt.date.fromisoformat(review['reviewedAt'])
                if not 0 <= (today - date).days <= max_age:
                    issues.append('Review future-dated or older than project annual limit')
            except (ValueError, TypeError, KeyError):
                issues.append('Invalid review date')
            refs = review.get('evidence', [])
            if not isinstance(refs, list) or not refs:
                issues.append('Missing reviewed evidence')
                refs = []
            paths = set()
            for ref in refs:
                try:
                    path = (root / ref['path']).resolve()
                    if (not path.is_relative_to(root) or path.is_relative_to(out)
                            or not path.is_file() or path == excluded):
                        raise ValueError('Not a durable repository evidence file')
                    if digest(path) != ref['sha256']:
                        raise ValueError('Digest mismatch')
                    paths.add(path.relative_to(root).as_posix())
                except (ValueError, KeyError, TypeError, OSError) as exc:
                    issues.append('Invalid evidence: ' + str(exc))
            if not set(required).issubset(paths):
                issues.append('Required candidate evidence not reviewed')
            for name, hook in evidence_hooks.items():
                if name in required:
                    issues.extend(hook())
            issues.extend(record_issues(row, records, conformance, reader, required))
        failed = answer == 'no' or any(checks.get(n) not in (None, 0, 127) for n in row['technicalChecks'])
        missing = (any(checks.get(n) in (None, 127) for n in row['technicalChecks'])
                   or (answer == 'yes' and bool(hook_issues)))
        status = ('Failed' if failed else 'Passed' if answer == 'yes' and not issues
                  else 'Unknown' if missing else 'Needs Review')
        result = {**row, 'answer': answer, 'result': status, 'issues': issues, 'review': review}
        if date_check is not None:
            result['completedReviewDates'] = date_check
        result.update(hook_fields)
        results.append(result)
    for standard, item_id in COMPLETENESS.items():
        complete = next(x for x in results if x['id'] == item_id)
        if complete['result'] == 'Passed' and any(
                x['result'] != 'Passed' for x in results if x['standard'] == standard and x is not complete):
            complete['result'] = 'Needs Review'
            complete['issues'].append('Other checklist items not satisfied')
    return results


def record_issues(row, records, conformance, reader, required=None):
    """Reject empty templates and empty required fields cited for a ``yes`` answer."""
    issues = []
    cited = set(row['candidateEvidence'] if required is None else required)
    requirements = row.get('recordRequirements', {})
    participants = records.get('participants')
    if participants in cited:
        record = reader(participants)
        fields = ('competenceAssessment', 'awarenessAcknowledgement', 'resourceAssessment')
        if not record['participants'] or any(not all(x.get(k) for k in fields) for x in record['participants']):
            issues.append('Participant records incomplete')
    for name in records.get('operational', []):
        if name not in cited:
            continue
        record = reader(name)
        if name in requirements:
            for field in requirements[name]:
                if not record.get(field):
                    issues.append('Required record field is empty: ' + Path(name).name + '#' + field)
        elif not any(record.values()):
            issues.append('Operational record is an empty template: ' + Path(name).name)
    if records.get('conformance') in cited:
        if not has_standard(conformance.get('reviews'), row['standard']):
            issues.append('Standard-specific review missing')
        if row['id'] in COMPLETENESS.values() and not has_standard(conformance.get('affirmations'), row['standard']):
            issues.append('Explicit affirmation missing')
    return issues


def gating_checks(config):
    """Technical checks that must pass for the technical result; the rest only inform items."""
    return config.get('gatingChecks', config['technicalChecks'])


def readiness(results, technical, as_of, gating=None):
    counts = {s: {k: sum(x['standard'] == s and x['result'] == k for x in results)
                  for k in SEVERITY} for s in ('5230', '18974')}
    gating = set(gating) if gating is not None else {t['id'] for t in technical}
    technical_ok = all(t['exit'] == 0 for t in technical if t['id'] in gating)
    return {
        'asOf': as_of.isoformat(),
        'status': 'NOT_DECLARED',
        'readiness': 'READY_FOR_FINAL_REVIEW' if all(x['result'] == 'Passed' for x in results) and technical_ok else 'NOT_READY',
        'technicalResult': 'Passed' if technical_ok else 'Failed',
        'pending': sum(x['result'] != 'Passed' for x in results),
        'coverage': counts,
        'checklist': results,
    }


def evaluation_log(results, config, stamp):
    """Build a Gemara v1.6.0 Evaluation Log for the checklist catalog."""
    target = config.get('target', {})
    evaluations = []
    for x in results:
        msg = '; '.join(x['issues']) or ('Maintainer review pending' if x['answer'] == 'pending' else 'Recorded answer: ' + x['answer'])
        ref = lambda entry: {'reference-id': CATALOG_ID, 'entry-id': entry}
        evaluations.append({
            'name': x['summary'], 'result': x['result'], 'message': msg, 'control': ref(x['id']),
            'assessment-logs': [{
                'requirement': ref(x['id'] + '-01'), 'description': x['instruction'], 'result': x['result'],
                'message': msg, 'applicability': ['project'], 'steps': [msg], 'steps-executed': 1,
                'start': stamp, 'end': stamp,
            }],
        })
    overall = worst(x['result'] for x in results)
    return {
        'metadata': {
            'id': CATALOG_ID + '-EVAL', 'type': 'EvaluationLog', 'gemara-version': '1.6.0',
            'description': 'All 69 checklist assessments; see readiness.json for review evidence',
            'author': {'id': 'ci', 'name': 'selfcert CI', 'type': 'Software'},
        },
        'target': {'id': target.get('id', 'project'), 'name': target.get('name', 'project'),
                   'type': 'Software', 'version': os.getenv('GITHUB_SHA', 'local')},
        'result': overall,
        'evaluations': evaluations,
    }


def log_results(log):
    """{item id: result} from a Gemara Evaluation Log of the checklist catalog."""
    if log.get('metadata', {}).get('type') != 'EvaluationLog':
        raise ValueError('Not a Gemara Evaluation Log')
    results = {}
    for e in log.get('evaluations', []):
        control = e.get('control', {})
        if control.get('reference-id') != CATALOG_ID or control.get('entry-id') in results:
            raise ValueError('Evaluation Log names another catalog or repeats an item')
        results[control['entry-id']] = e.get('result')
    return results


def technical_passed(technical, config):
    """True when every gating technical check exited 0."""
    exits = {t['id']: t['exit'] for t in technical}
    return all(exits.get(name) == 0 for name in gating_checks(config))


def decide(log, technical_ok, parameters, extra_blockers=()):
    """Fail-closed decision from the checklist Evaluation Log (L5) and the technical result."""
    results = log_results(log)
    return decision({'checklist': [{'id': k, 'result': v} for k, v in results.items()],
                     'technicalResult': 'Passed' if technical_ok else 'Failed'}, parameters, extra_blockers)


def decision(report, parameters, extra_blockers=()):
    """Fail-closed readiness view. Never issue a declaration from incomplete evidence."""
    rows = report.get('checklist', [])
    complete = len(rows) == 69 and {x['id'] for x in rows} == EXPECTED and all(x['result'] == 'Passed' for x in rows)
    technical = report.get('technicalResult') == 'Passed'
    blockers = []
    if not complete:
        blockers.append('CHECKLIST_INCOMPLETE')
    if not technical:
        blockers.append('TECHNICAL_CHECKS_NOT_PASSED')
    blockers.extend(extra_blockers)
    return {'checklistComplete': complete, 'technicalPassed': technical,
            'declarationMode': parameters['declarationMode'], 'declarationStatus': 'NOT_DECLARED',
            'releaseApproval': parameters['releaseApproval'], 'releaseStatus': 'BLOCKED', 'blockers': blockers}


def run(config, as_of=None, *, root='.', item_hooks=None, evidence_hooks=None, reader=None, technical=None,
        conditions=None):
    """Evaluate and write readiness.json and gemara-checklist-evaluation.json."""
    root = Path(root)
    out = root / config.get('output', 'output')
    out.mkdir(exist_ok=True)
    reader = reader or (lambda path: read_json(root, path))
    rows = load_rows(config, root)
    reviews = reader(config['reviews'])
    if technical is None:
        technical = reader(config['technicalResults'])
    now = dt.datetime.now(dt.timezone.utc)
    as_of = as_of or now.date()
    results = evaluate(rows, reviews, technical, as_of, config, root=root, reader=reader,
                       item_hooks=item_hooks, evidence_hooks=evidence_hooks, conditions=conditions)
    report = readiness(results, technical, as_of, gating_checks(config))
    (out / 'readiness.json').write_text(json.dumps(report, indent=2) + '\n')
    log = evaluation_log(results, config, now.isoformat())
    (out / 'gemara-checklist-evaluation.json').write_text(json.dumps(log, indent=2) + '\n')
    import checklogs
    checks = project_checks(rows, reviews, item_hooks, evidence_hooks, conditions)
    stamp = now.isoformat()
    documents = {
        'gemara-technical-checks.json': checklogs.technical_catalog(config),
        'gemara-technical-evaluation.json': checklogs.technical_log(config, technical, stamp),
        'gemara-project-checks.json': checklogs.project_checks_log(rows, checks, stamp, config),
    }
    for name, doc in documents.items():
        path = out / name
        if doc is None:
            path.unlink(missing_ok=True)
        else:
            path.write_text(json.dumps(doc, indent=2) + '\n')
    return report


def project_checks(rows, reviews, item_hooks=None, evidence_hooks=None, conditions=None):
    """Outcomes of the project's own hooks, written as gemara-project-checks.json for other evaluators."""
    by_id = {x['id']: x for x in reviews}
    rows_by_id = {r['id']: r for r in rows}
    return {
        'description': ('Issues reported by project-specific checks: item issues apply to a yes answer and '
                        'make the result Unknown; evidence issues apply to a yes answer citing the path'),
        'conditions': dict(conditions or {}),
        'items': {k: list(h(rows_by_id[k], by_id[k])[0]) for k, h in sorted((item_hooks or {}).items())},
        'evidence': {k: list(h()) for k, h in sorted((evidence_hooks or {}).items())},
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    ev = sub.add_parser('evaluate', help='Write readiness.json and the Gemara Evaluation Log')
    ev.add_argument('--config', default='selfcert.json')
    ev.add_argument('--as-of', type=dt.date.fromisoformat, help='Evaluate evidence on this date (YYYY-MM-DD)')
    de = sub.add_parser('decide', help='Print the fail-closed decision from the Gemara Evaluation Log')
    de.add_argument('--config', default='selfcert.json')
    args = parser.parse_args(argv)
    config = load_config(args.config)
    if args.command == 'evaluate':
        report = run(config, args.as_of or today(config))
        print(json.dumps(report['coverage']), report['readiness'])
    else:
        out = Path(config.get('output', 'output'))
        log = json.loads((out / 'gemara-checklist-evaluation.json').read_text())
        technical = read_json('.', config['technicalResults'])
        print(json.dumps(decide(log, technical_passed(technical, config),
                                read_json('.', config['policyParameters'])), indent=2))


if __name__ == '__main__':
    main()
