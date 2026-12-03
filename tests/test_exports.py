# SPDX-License-Identifier: Apache-2.0
"""Tests for the Gemara documents the kit writes besides the checklist evaluation."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
for sub in ('evaluate', 'export', 'tests'):
    sys.path.insert(0, str(KIT / sub))
import checklogs  # noqa: E402
import gemara  # noqa: E402
import parity  # noqa: E402
import selfcert  # noqa: E402
from test_kit import TODAY, minimal_project, review_policy  # noqa: E402


class Project(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.config = minimal_project(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def rows_reviews(self):
        rows = selfcert.load_rows(self.config, self.root)
        return rows, selfcert.read_json(self.root, self.config['reviews'])


class PolicyExport(Project):
    def test_every_plan_states_the_review_age_and_the_review_method(self):
        rows, reviews = self.rows_reviews()
        policy = gemara.build_policy(self.config, rows, reviews, gemara.generic_instructions(), self.root)
        plans = policy['adherence']['assessment-plans']
        self.assertEqual(len(plans), 69)
        for plan in plans:
            self.assertEqual(plan['evaluation-methods'][0]['id'], gemara.REVIEW_METHOD)
            self.assertEqual(plan['parameters'][0]['accepted-values'], ['365'])
        refs = {r['id'] for r in policy['metadata']['mapping-references']}
        self.assertTrue({gemara.EVIDENCE_MAPPING_ID, gemara.CONFIG_ID} <= refs)


class ReviewLogs(Project):
    def test_pending_project_has_no_review_log(self):
        rows, reviews = self.rows_reviews()
        self.assertEqual(gemara.build_review_logs(self.config, rows, reviews), {})

    def test_a_recorded_yes_is_a_passed_entry_with_its_evidence(self):
        item = review_policy(self.root)
        rows, reviews = self.rows_reviews()
        logs = gemara.build_review_logs(self.config, rows, reviews)
        self.assertEqual(set(logs), {'maintainer'})
        [entry] = logs['maintainer']['evaluations']
        self.assertEqual((entry['control']['entry-id'], entry['result']), (item, 'Passed'))
        [evidence] = entry['assessment-logs'][0]['evidence']
        self.assertEqual(evidence['source']['coordinate'], 'POLICY.md')
        self.assertTrue(evidence['source']['digest'].startswith('sha256:'))


class CheckLogs(Project):
    def test_no_checks_and_no_hooks_write_nothing(self):
        rows, _ = self.rows_reviews()
        self.assertIsNone(checklogs.technical_catalog(self.config))
        self.assertIsNone(checklogs.technical_log(self.config, [], 'T'))
        self.assertIsNone(checklogs.project_checks_log(rows, {}, 'T', self.config))

    def test_technical_results_map_to_gemara_results(self):
        config = {**self.config, 'technicalChecks': ['lint', 'build', 'scan'], 'gatingChecks': ['build']}
        catalog = checklogs.technical_catalog(config)
        self.assertEqual([c['id'] for c in catalog['controls']], ['CHECK-LINT', 'CHECK-BUILD', 'CHECK-SCAN'])
        log = checklogs.technical_log(config, [{'id': 'lint', 'exit': 0}, {'id': 'build', 'exit': 2}], 'T')
        self.assertEqual([e['result'] for e in log['evaluations']], ['Passed', 'Failed', 'Unknown'])
        self.assertEqual(log['result'], 'Failed')

    def test_hooks_and_conditions_become_entries(self):
        rows, _ = self.rows_reviews()
        target = rows[0]['id']
        checks = {'conditions': {'distributed': True}, 'items': {target: ['scan missing']}, 'evidence': {}}
        log = checklogs.project_checks_log(rows, checks, 'T', self.config)
        [entry] = log['evaluations']
        self.assertEqual((entry['control']['entry-id'], entry['result']), (target, 'Unknown'))
        [condition] = entry['assessment-logs'][0]['evidence']
        self.assertEqual((condition['id'], condition['payload']), ('condition-distributed', True))

    def test_run_writes_the_documents_only_when_there_is_something_to_say(self):
        selfcert.run(self.config, TODAY, root=self.root)
        names = {p.name for p in (self.root / 'output').iterdir()}
        self.assertFalse({'gemara-technical-checks.json', 'gemara-project-checks.json'} & names)
        config = {**self.config, 'technicalChecks': ['build']}
        (self.root / 'technical.json').write_text(json.dumps([{'id': 'build', 'exit': 0}]))
        selfcert.run(config, TODAY, root=self.root)
        names = {p.name for p in (self.root / 'output').iterdir()}
        self.assertTrue({'gemara-technical-checks.json', 'gemara-technical-evaluation.json'} <= names)


class Parity(Project):
    def test_compare_reports_each_differing_item(self):
        selfcert.run(self.config, TODAY, root=self.root)
        log = json.loads((self.root / 'output' / 'gemara-checklist-evaluation.json').read_text())
        counts, differences = parity.compare(log, log)
        self.assertEqual((counts, differences), ({'Needs Review': 69}, []))
        other = json.loads(json.dumps(log))
        other['evaluations'][5]['result'] = 'Passed'
        _, differences = parity.compare(log, other)
        self.assertEqual(len(differences), 1)


class TraceableLog(Project):
    def test_entries_name_the_plan_the_rules_and_the_review(self):
        item = review_policy(self.root)
        selfcert.run(self.config, TODAY, root=self.root)
        log = json.loads((self.root / 'output' / 'gemara-checklist-evaluation.json').read_text())
        entries = {e['control']['entry-id']: e['assessment-logs'][0] for e in log['evaluations']}
        reviewed = entries[item]
        self.assertEqual(reviewed['plan'], {'reference-id': 'DEMO-POLICY', 'entry-id': 'AP-' + item})
        self.assertEqual(reviewed['steps'][:2], ['maintainer-answer', 'reviewer-authorized'])
        [review] = reviewed['evidence']
        self.assertEqual(review['source'], {'reference-id': 'DEMO-REVIEWS-MAINTAINER', 'entry-id': item})
        refs = {r['id'] for r in log['metadata']['mapping-references']}
        self.assertIn('DEMO-REVIEWS-MAINTAINER', refs)
        pending = next(a for i, a in entries.items() if i != item)
        self.assertEqual((pending['steps'], 'evidence' in pending), (['maintainer-answer'], False))

    def test_a_failed_check_stops_the_rules(self):
        x = {'id': 'OC-5230-02', 'answer': 'yes', 'technicalChecks': ['build'], 'result': 'Failed',
             'candidateEvidence': []}
        self.assertEqual(selfcert.assessment_steps(x), ['maintainer-answer', 'technical-checks'])


if __name__ == '__main__':
    unittest.main()
