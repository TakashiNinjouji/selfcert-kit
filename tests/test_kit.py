# SPDX-License-Identifier: Apache-2.0
"""Tests for the kit: evaluation, catalogs, templates, init and the review helper."""
import datetime as dt
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / 'evaluate'))
import catalog  # noqa: E402
sys.path.insert(0, str(KIT))
import init as kit_init  # noqa: E402
import review as kit_review  # noqa: E402
import selfcert  # noqa: E402

TODAY = dt.date(2026, 12, 2)


def minimal_project(root):
    """Write the smallest project a kit user could start from."""
    ids = sorted(selfcert.EXPECTED)
    (root / 'records').mkdir()
    (root / 'POLICY.md').write_text('# Policy\n')
    (root / 'mapping.json').write_text(json.dumps([{'id': i} for i in ids]))
    (root / 'records' / 'reviews.json').write_text(json.dumps([{'id': i, 'answer': 'pending'} for i in ids]))
    (root / 'technical.json').write_text('[]')
    (root / 'parameters.json').write_text(json.dumps({'declarationMode': 'manual', 'releaseApproval': 'required'}))
    config = {
        'target': {'id': 'demo', 'name': 'demo'},
        'mapping': 'mapping.json',
        'reviews': 'records/reviews.json',
        'reviewers': ['maintainer'],
        'maxReviewAgeDays': 365,
        'technicalResults': 'technical.json',
        'technicalChecks': [],
        'policyParameters': 'parameters.json',
        'records': {},
        'output': 'output',
    }
    (root / 'selfcert.json').write_text(json.dumps(config))
    return config


def review_policy(root):
    path = root / 'records' / 'reviews.json'
    reviews = json.loads(path.read_text())
    reviews[0].update(answer='yes', reviewer='maintainer', reviewedAt='2026-12-01', rationale='Reviewed',
                      evidence=[{'path': 'POLICY.md',
                                 'sha256': hashlib.sha256((root / 'POLICY.md').read_bytes()).hexdigest()}])
    path.write_text(json.dumps(reviews))
    return reviews[0]['id']


class Kit(unittest.TestCase):
    def test_minimal_project_is_unknown_until_reviewed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = minimal_project(root)
            report = selfcert.run(config, TODAY, root=root)
            self.assertEqual(len(report['checklist']), 69)
            self.assertTrue(all(x['result'] == 'Needs Review' and x['method'] == 'manual' for x in report['checklist']))
            log = json.loads((root / 'output' / 'gemara-checklist-evaluation.json').read_text())
            self.assertEqual(log['metadata']['type'], 'EvaluationLog')
            self.assertEqual(log['result'], 'Needs Review')
            self.assertEqual({e['control']['reference-id'] for e in log['evaluations']}, {selfcert.CATALOG_ID})

    def test_one_review_passes_and_changed_evidence_reverts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = minimal_project(root)
            item = review_policy(root)
            result = lambda: next(x for x in selfcert.run(config, TODAY, root=root)['checklist'] if x['id'] == item)
            self.assertEqual(result()['result'], 'Passed')
            (root / 'POLICY.md').write_text('# Policy, edited after review\n')
            self.assertEqual(result()['result'], 'Needs Review')
            self.assertIn('Invalid evidence: Digest mismatch', result()['issues'])

    def test_cli_and_fail_closed_decision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            minimal_project(root)
            cli = [sys.executable, str(KIT / 'evaluate' / 'selfcert.py')]
            subprocess.run(cli + ['evaluate', '--as-of', TODAY.isoformat()], cwd=root, check=True, capture_output=True)
            out = subprocess.run(cli + ['decide'], cwd=root, check=True, capture_output=True, text=True).stdout
            decision = json.loads(out)
            self.assertEqual(decision['declarationStatus'], 'NOT_DECLARED')
            self.assertEqual(decision['blockers'], ['CHECKLIST_INCOMPLETE'])

    def test_catalog_is_generated_from_guidance(self):
        self.assertEqual(catalog.CATALOG.read_text(), catalog.render())
        controls = json.loads(catalog.CATALOG.read_text())['controls']
        self.assertEqual({c['id'] for c in controls}, selfcert.EXPECTED)

    def test_kit_contains_no_sample_project_paths(self):
        # The kit's code, catalogs and templates; its repository documents may name the maintainer.
        kit = KIT
        files = [kit / 'init.py', kit / 'review.py'] + [
            p for d in ('evaluate', 'export', 'controls', 'guidance', 'templates', 'examples') for p in (kit / d).rglob('*')]
        for path in files:
            if path.is_file() and path.suffix in ('.json', '.md', '.py'):
                self.assertNotIn('TakashiNinjouji', path.read_text(), path)
        for folder in ('guidance', 'controls'):
            for path in (KIT / folder).rglob('*.json'):
                self.assertNotIn('compliance/records', path.read_text(), path)

class Init(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_init_then_evaluate(self):
        created, skipped = kit_init.init(self.root, 'demo-project', 'demo-maintainer')
        self.assertIn('selfcert.json', created)
        self.assertIn('POLICY.md', created)
        self.assertEqual(skipped, [])
        for path in self.root.rglob('*'):
            if path.is_file():
                self.assertNotIn('{{', path.read_text(), path)
        self.assertIn('demo-maintainer', (self.root / 'POLICY.md').read_text())
        config = selfcert.load_config(self.root / 'selfcert.json')
        report = selfcert.run(config, TODAY, root=self.root)
        self.assertEqual(len(report['checklist']), 69)
        self.assertTrue(all(x['result'] == 'Needs Review' for x in report['checklist']))
        self.assertTrue(all(x['method'] == 'manual' for x in report['checklist']))
        evidence = {p for x in report['checklist'] for p in x['candidateEvidence']}
        self.assertTrue(all((self.root / p).is_file() for p in evidence), evidence)

    def test_policy_review_passes_after_init(self):
        kit_init.init(self.root, 'demo-project', 'demo-maintainer')
        path = self.root / 'compliance' / 'records' / 'assessments.json'
        reviews = json.loads(path.read_text())
        entry = next(x for x in reviews if x['id'] == 'OC-5230-01')
        entry.update(answer='yes', reviewer='demo-maintainer', reviewedAt='2026-12-01', rationale='Adopted',
                     evidence=[{'path': 'POLICY.md',
                                'sha256': hashlib.sha256((self.root / 'POLICY.md').read_bytes()).hexdigest()}])
        path.write_text(json.dumps(reviews))
        config = selfcert.load_config(self.root / 'selfcert.json')
        result = next(x for x in selfcert.run(config, TODAY, root=self.root)['checklist'] if x['id'] == 'OC-5230-01')
        self.assertEqual(result['result'], 'Passed')

    def test_init_keeps_existing_files(self):
        (self.root / 'POLICY.md').write_text('# Existing policy\n')
        created, skipped = kit_init.init(self.root, 'demo-project', 'demo-maintainer')
        self.assertIn('POLICY.md', skipped)
        self.assertNotIn('POLICY.md', created)
        self.assertEqual((self.root / 'POLICY.md').read_text(), '# Existing policy\n')

    def test_template_mapping_matches_guidance(self):
        mapping = json.loads((KIT / 'templates' / 'compliance' / 'checklist.json').read_text())
        self.assertEqual({x['id'] for x in mapping}, selfcert.EXPECTED)
        self.assertTrue(all(not x['technicalChecks'] for x in mapping))


class EvidenceRules(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.config = minimal_project(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def configure(self, entry, operational=()):
        mapping = [{'id': i} for i in sorted(selfcert.EXPECTED)]
        mapping[0] = {'id': mapping[0]['id'], **entry}
        (self.root / 'mapping.json').write_text(json.dumps(mapping))
        self.config['records'] = {'operational': list(operational)}
        return mapping[0]['id']

    def review(self, item, paths):
        path = self.root / 'records' / 'reviews.json'
        reviews = json.loads(path.read_text())
        digest = lambda p: hashlib.sha256((self.root / p).read_bytes()).hexdigest()
        next(x for x in reviews if x['id'] == item).update(
            answer='yes', reviewer='maintainer', reviewedAt='2026-12-01', rationale='Reviewed',
            evidence=[{'path': p, 'sha256': digest(p)} for p in paths])
        path.write_text(json.dumps(reviews))

    def result(self, item, **kw):
        return next(x for x in selfcert.run(self.config, TODAY, root=self.root, **kw)['checklist'] if x['id'] == item)

    def test_record_requirement_needs_the_named_field(self):
        ops = 'records/ops.json'
        (self.root / ops).write_text(json.dumps({'channelTests': [], 'improvements': ['other']}))
        item = self.configure({'candidateEvidence': [ops], 'recordRequirements': {ops: ['channelTests']}}, [ops])
        self.review(item, [ops])
        first = self.result(item)
        self.assertEqual(first['result'], 'Needs Review')
        self.assertIn('Required record field is empty: ops.json#channelTests', first['issues'])
        (self.root / ops).write_text(json.dumps({'channelTests': [{'date': '2026-12-01'}], 'improvements': []}))
        self.review(item, [ops])
        self.assertEqual(self.result(item)['result'], 'Passed')

    def test_conditional_evidence_applies_only_when_condition_holds(self):
        (self.root / 'binary.json').write_text('{}')
        item = self.configure({'candidateEvidence': ['POLICY.md'],
                               'conditionalEvidence': {'binaryDistributed': ['binary.json']}})
        self.review(item, ['POLICY.md'])
        self.assertEqual(self.result(item)['result'], 'Passed')
        self.assertEqual(self.result(item, conditions={'binaryDistributed': True})['result'], 'Needs Review')
        self.review(item, ['POLICY.md', 'binary.json'])
        self.assertEqual(self.result(item, conditions={'binaryDistributed': True})['result'], 'Passed')

class ReviewHelper(unittest.TestCase):
    def test_record_then_evaluate_and_reset(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kit_init.init(root, 'demo-project', 'demo-maintainer')
            config = root / 'selfcert.json'
            text = kit_review.show('OC-5230-01', config, {})
            self.assertIn('POLICY.md', text)
            self.assertIn('Current answer: pending', text)
            with self.assertRaises(ValueError):
                kit_review.record('OC-5230-01', config, 'yes', 'someone-else', 'Adopted', TODAY, [], {})
            with self.assertRaises(ValueError):
                kit_review.record('OC-5230-01', config, 'yes', 'demo-maintainer', ' ', TODAY, [], {})
            entry = kit_review.record('OC-5230-01', config, 'yes', 'demo-maintainer', 'Adopted', TODAY, [], {})
            self.assertEqual([e['path'] for e in entry['evidence']], ['POLICY.md'])
            result = lambda: next(x for x in selfcert.run(selfcert.load_config(config), TODAY, root=root)['checklist']
                                  if x['id'] == 'OC-5230-01')
            self.assertEqual(result()['result'], 'Passed')
            kit_review.record('OC-5230-01', config, 'pending', None, None, TODAY, [], {})
            self.assertEqual(result()['result'], 'Needs Review')

    def test_rejects_missing_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kit_init.init(root, 'demo-project', 'demo-maintainer')
            (root / 'POLICY.md').unlink()
            with self.assertRaises(ValueError):
                kit_review.record('OC-5230-01', root / 'selfcert.json', 'yes', 'demo-maintainer', 'Adopted', TODAY, [], {})


class MinimalExample(unittest.TestCase):
    EXAMPLE = KIT / 'examples' / 'minimal'

    def test_example_is_the_init_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            kit_init.init(tmp, 'example', 'example-maintainer')
            fresh = {p.relative_to(tmp).as_posix(): p.read_bytes() for p in Path(tmp).rglob('*') if p.is_file()}
        stored = {p.relative_to(self.EXAMPLE).as_posix(): p.read_bytes()
                  for p in self.EXAMPLE.rglob('*') if p.is_file() and 'output' not in p.parts}
        self.assertEqual(stored, fresh)

    def test_example_evaluates_all_items_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in self.EXAMPLE.rglob('*'):
                if path.is_file() and 'output' not in path.parts:
                    target = root / path.relative_to(self.EXAMPLE)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(path.read_bytes())
            config = selfcert.load_config(root / 'selfcert.json')
            report = selfcert.run(config, TODAY, root=root)
            self.assertEqual(len(report['checklist']), 69)
            self.assertEqual({x['result'] for x in report['checklist']}, {'Needs Review'})
            self.assertEqual(report['readiness'], 'NOT_READY')
            log = json.loads((root / 'output' / 'gemara-checklist-evaluation.json').read_text())
            self.assertEqual(len(log['evaluations']), 69)


class TimeZone(unittest.TestCase):
    def test_today_uses_the_project_time_zone(self):
        at = dt.datetime(2026, 12, 2, 15, 30, tzinfo=dt.timezone.utc)
        self.assertEqual(selfcert.today({}, at), dt.date(2026, 12, 2))
        self.assertEqual(selfcert.today({'timezone': 'Asia/Tokyo'}, at), dt.date(2026, 12, 3))


if __name__ == '__main__':
    unittest.main()
