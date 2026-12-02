# SPDX-License-Identifier: Apache-2.0
"""Export the kit evaluation to unsigned CycloneDX 1.7 attestations (CDXA).

The export copies the recorded results. It never adds a conformance score,
an affirmation or a declaration. Schema validation needs jsonschema; see
kit/requirements.txt.
"""
import argparse
import hashlib
import json
import re
import sys
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'evaluate'))
import selfcert  # noqa: E402

SCHEMA = 'bom-1.7.schema.json'
SCHEMA_BASE = 'http://cyclonedx.org/schema/'
SCHEMA_SOURCE = ('https://raw.githubusercontent.com/CycloneDX/specification/'
                 '4b3f59453366e27c8073fd24e98bf21ef8892c8e/schema/')
SCHEMA_DIGESTS = {
    SCHEMA: 'df472ef4aaf593904c479293723a1a5c191d6672715c93b3c0b5c318f3914221',
    'cryptography-defs.schema.json': '018ea7f78b5208ec647cfd10f669cc9c26aba6aceb79c4da7f9c0ef4c99b60de',
    'jsf-0.82.schema.json': '8bae002c25e723db7ee1f26afde680ae1a2b1a8f6b4b4b0fd65dc3becb090aae',
    'spdx.schema.json': '54a6288292bc6c90b0d3952f5f939f17436fa76704ffe68a46e5b78539c7cc1b',
}
OUTPUT = 'selfcert.cdxa.json'
SOURCES = ('readiness.json', 'gemara-checklist-evaluation.json')
STANDARDS = {'5230': ('ISO/IEC 5230', '2020'), '18974': ('ISO/IEC 18974', '2023')}
NAMESPACE = uuid.UUID('6f1d3c38-6c7e-4a43-9d4f-3a0b8e0c5e71')
P = 'selfcert:'


def sha256(content):
    return hashlib.sha256(content).hexdigest()


def fetch_schemas(directory):
    """Download the pinned CycloneDX 1.7 schemas and check their digests."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for name, expected in SCHEMA_DIGESTS.items():
        with urllib.request.urlopen(SCHEMA_SOURCE + name, timeout=60) as response:
            content = response.read()
        if sha256(content) != expected:
            raise ValueError(f'Official schema hash mismatch: {name}')
        (directory / name).write_bytes(content)


def validator(schema_dir):
    """Return a validator for the pinned CycloneDX 1.7 schema after checking its digests."""
    from jsonschema import Draft7Validator
    from referencing import Registry, Resource
    schemas = {}
    for name, expected in SCHEMA_DIGESTS.items():
        content = (Path(schema_dir) / name).read_bytes()
        if sha256(content) != expected:
            raise ValueError(f'Official schema hash mismatch: {name}')
        schemas[name] = json.loads(content)
    registry = Registry().with_resources(
        (schema['$id'], Resource.from_contents(schema)) for schema in schemas.values())
    return Draft7Validator(schemas[SCHEMA], registry=registry, format_checker=Draft7Validator.FORMAT_CHECKER)


def checks(config, technical):
    """Return (id, exit, gating) for each configured check, in configuration order."""
    exits = {t['id']: t['exit'] for t in technical}
    gating = set(selfcert.gating_checks(config))
    return [(name, exits.get(name), name in gating) for name in config['technicalChecks']]


def project(config, out, technical, commit=None):
    """Build the CDXA document from readiness.json and the Gemara Evaluation Log in ``out``."""
    raw = {name: (Path(out) / name).read_bytes() for name in SOURCES}
    readiness, log = (json.loads(raw[name]) for name in SOURCES)
    rows = readiness['checklist']
    if len(rows) != 69 or {r['id'] for r in rows} != selfcert.EXPECTED:
        raise ValueError('Readiness must contain the 69 checklist items')
    if readiness['status'] != 'NOT_DECLARED':
        raise ValueError('Declarations are not exported')
    logged = {e['control']['entry-id']: e['result'] for e in log['evaluations']}
    if logged != {r['id']: r['result'] for r in rows}:
        raise ValueError('Gemara Evaluation Log contradicts readiness.json')
    target = config.get('target', {})
    if log['target']['id'] != target.get('id', 'project'):
        raise ValueError('Gemara Evaluation Log names another target')
    recorded = log['target'].get('version')
    commit = commit or recorded
    if not re.fullmatch(r'[0-9a-f]{40}', str(commit)) or recorded not in (commit, 'local'):
        raise ValueError('A 40-character commit matching the Evaluation Log is required')
    guidance = json.loads(selfcert.GUIDANCE.read_text())
    source = guidance['source']
    files = {f['standard']: f for f in source['files']}
    tech = checks(config, technical)
    target_ref = 'target:' + target.get('id', 'project')

    properties = [
        (P + 'as-of', readiness['asOf']),
        (P + 'commit', commit),
        (P + 'status', readiness['status']),
        (P + 'readiness', readiness['readiness']),
        (P + 'technical-result', readiness['technicalResult']),
    ]
    for name, code, gating in tech:
        properties += [(f'{P}check:{name}:role', 'gating' if gating else 'item-only'),
                       (f'{P}check:{name}:exit', 'missing' if code is None else str(code))]
    claims, evidence, reviewed = [], [], {}
    for row in rows:
        review = row['review']
        item = f'{P}item:{row["id"]}:'
        properties += [(item + 'result', row['result']), (item + 'answer', row['answer']),
                       (item + 'method', row['method'])]
        properties += [(item + key, str(review[key])) for key in ('reviewer', 'reviewedAt') if review.get(key)]
        properties += [(item + 'issue', issue) for issue in row['issues']]
        refs = [r for r in review.get('evidence', []) if isinstance(r, dict) and 'path' in r]
        claim = {'bom-ref': 'claim:' + row['id'], 'target': target_ref,
                 'predicate': row['instruction'], 'evidence': []}
        if str(review.get('rationale') or '').strip():
            claim['reasoning'] = review['rationale']
        if refs:
            ref = 'evidence:review:' + row['id']
            entry = {'bom-ref': ref,
                     'data': [{'name': r['path'], 'contents': {'url': r['path']}} for r in refs]}
            if review.get('reviewer'):
                entry['reviewer'] = {'name': review['reviewer']}
            evidence.append(entry)
            claim['evidence'].append(ref)
            claim['externalReferences'] = [
                {'type': 'evidence', 'url': r['path'], 'hashes': [{'alg': 'SHA-256', 'content': r['sha256']}]}
                for r in refs]
        claim['evidence'] += ['evidence:check:' + n for n in row['technicalChecks']]
        if not claim['evidence']:
            del claim['evidence']
        claims.append(claim)
        reviewed.setdefault(review.get('reviewer'), None)
    for name, code, gating in tech:
        claims.append({
            'bom-ref': 'claim:check:' + name, 'target': target_ref,
            'predicate': f'Technical check {name} exits with code 0',
            'evidence': ['evidence:check:' + name]})
        evidence.append({'bom-ref': 'evidence:check:' + name, 'propertyName': f'{P}check:{name}:exit',
                         'data': [{'name': config['technicalResults'] + '#' + name}],
                         'author': {'name': log['metadata']['author']['name']}})

    maintainer = {'summary': 'Maintainer reviews of the checklist items. No conformance is declared.',
                  'assessor': 'assessor:maintainer', 'map': []}
    for row in rows:
        if row['answer'] in ('yes', 'no'):
            key = 'claims' if row['answer'] == 'yes' else 'counterClaims'
            maintainer['map'].append({'requirement': row['id'], key: ['claim:' + row['id']]})
    attestations = [maintainer]
    for gating, label in ((True, 'Gating technical checks: a failure blocks merges'),
                          (False, 'Technical checks that inform items only')):
        names = {n: code for n, code, g in tech if g == gating}
        mapping = []
        for row in rows:
            assigned = [n for n in row['technicalChecks'] if n in names]
            if not assigned:
                continue
            entry = {'requirement': row['id']}
            passed = [n for n in assigned if names[n] == 0]
            failed = [n for n in assigned if names[n] not in (None, 0, 127)]
            if passed:
                entry['claims'] = ['claim:check:' + n for n in passed]
            if failed:
                entry['counterClaims'] = ['claim:check:' + n for n in failed]
            mapping.append(entry)
        if names:
            attestations.append({'summary': label + '. No conformance is declared.',
                                 'assessor': 'assessor:ci', 'map': mapping})

    reviewers = sorted(r for r in reviewed if r)
    maintainer_org = {'name': target.get('name', 'project')}
    if reviewers:
        maintainer_org['contact'] = [{'name': r} for r in reviewers]
    standards = []
    for code, (name, version) in STANDARDS.items():
        doc = files[code]
        standards.append({
            'bom-ref': 'standard:' + code, 'name': name, 'version': version,
            'description': 'OpenChain self-certification checklist, paraphrased. The official checklist is authoritative.',
            'owner': 'OpenChain Project',
            'requirements': [{
                'bom-ref': g['id'], 'identifier': g['id'], 'text': g['instruction'],
                'descriptions': [g['summary']],
                'properties': [{'name': P + 'checklist-ordinal', 'value': str(g['checklistOrdinal'])}],
            } for g in guidance['items'] if g['standard'] == code],
            'externalReferences': [{
                'type': 'documentation',
                'url': f'{source["repository"]}/blob/{source["commit"]}/{doc["path"]}',
                'hashes': [{'alg': 'SHA-256', 'content': doc['sha256']}]}],
        })
    return {
        '$schema': SCHEMA_BASE + SCHEMA,
        'bomFormat': 'CycloneDX',
        'specVersion': '1.7',
        'serialNumber': uuid.uuid5(NAMESPACE, f'{target.get("id", "project")}@{commit}').urn,
        'version': 1,
        # The Evaluation Log holds run timestamps, so only readiness.json is digested.
        'externalReferences': [{'type': 'evidence', 'url': SOURCES[0],
                                'hashes': [{'alg': 'SHA-256', 'content': sha256(raw[SOURCES[0]])}]}],
        'definitions': {'standards': standards},
        'declarations': {
            'assessors': [
                {'bom-ref': 'assessor:maintainer', 'thirdParty': False, 'organization': maintainer_org},
                {'bom-ref': 'assessor:ci', 'thirdParty': False,
                 'organization': {'name': log['metadata']['author']['name']}},
            ],
            'attestations': attestations,
            'claims': claims,
            'evidence': evidence,
            'targets': {'components': [{'type': 'application', 'bom-ref': target_ref,
                                        'name': target.get('name', 'project'), 'version': commit}]},
        },
        'properties': [{'name': k, 'value': v} for k, v in properties],
    }


def load(config_path, out=None):
    config = selfcert.load_config(config_path)
    root = Path(config_path).resolve().parent
    out = Path(out) if out else root / config.get('output', 'output')
    technical = selfcert.read_json(root, config['technicalResults'])
    return config, out, technical


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    fe = sub.add_parser('fetch-schemas', help='Download and check the pinned CycloneDX 1.7 schemas')
    fe.add_argument('directory', type=Path)
    for name, text in (('export', 'Write selfcert.cdxa.json'), ('check', 'Verify an existing export')):
        p = sub.add_parser(name, help=text)
        p.add_argument('--config', default='selfcert.json')
        p.add_argument('--output', type=Path, help='Directory with the evaluation (default: from config)')
        p.add_argument('--commit', help='Evaluated commit when the Evaluation Log records "local"')
        p.add_argument('--schemas', type=Path, required=name == 'check',
                       help='Directory with the pinned CycloneDX 1.7 schemas')
    args = parser.parse_args(argv)
    try:
        if args.command == 'fetch-schemas':
            fetch_schemas(args.directory)
            print(f'Pinned CycloneDX 1.7 schemas verified: {args.directory}')
            return
        config, out, technical = load(args.config, args.output)
        path = out / OUTPUT
        document = project(config, out, technical, args.commit)
        if args.command == 'check' and json.loads(path.read_bytes()) != document:
            raise ValueError('CDXA export differs from the evaluation it was made from')
        if args.schemas:
            validator(args.schemas).validate(document)
        if args.command == 'export':
            path.write_text(json.dumps(document, indent=2) + '\n')
    except Exception as exc:  # report any failure as one line and a non-zero exit
        parser.exit(1, f'CDXA export failed: {type(exc).__name__}: {exc}\n')
    print(f'CDXA {"verified" if args.command == "check" else "written"}: {path}'
          + (' (schema valid)' if args.schemas else ''))


if __name__ == '__main__':
    main()
