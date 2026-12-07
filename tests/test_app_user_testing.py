"""Offline report behavior and package smoke tests, not model/agent/UI acceptance."""
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from app_testing_contract import canonical_kinds, validate_report
from build import ROOT, SKILL, render


class AppUserTestingTests(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((ROOT / 'tests/fixtures/app_user_testing_supplied.json').read_text())
        self.kinds = canonical_kinds(ROOT)

    def validate(self):
        return validate_report(self.report, self.kinds)

    def live_report(self):
        # Fabricated in-memory input to exercise validator branches. No live test ran.
        self.report['basis'] = 'live_agent_attempts'
        self.report['coverage']['independent_reviews'] = True
        for attempt in self.report['attempts']:
            if attempt['evidence_type'] != 'none':
                attempt['evidence_type'] = 'live_ui'

    def test_supplied_fixture_is_valid_and_not_mutated(self):
        original = deepcopy(self.report)
        self.assertIs(self.validate(), self.report)
        self.assertEqual(self.report, original)
        self.assertFalse(self.report['live_acceptance'])
        self.assertEqual(self.report['handoff']['reporting_state'], 'prepared')

    def test_fixture_cannot_become_live_acceptance_or_real_independent_agents(self):
        for field in ('live_acceptance', 'independent_reviews'):
            with self.subTest(field=field):
                self.setUp()
                if field == 'live_acceptance':
                    self.report[field] = True
                else:
                    self.report['coverage'][field] = True
                with self.assertRaises(ValueError):
                    self.validate()

    def test_document_review_cannot_claim_ui_clicks(self):
        self.report['basis'] = 'document_review'
        for attempt in self.report['attempts']:
            if attempt['evidence_type'] != 'none':
                attempt['evidence_type'] = 'document'
        self.validate()
        self.report['attempts'][0]['evidence_type'] = 'live_ui'
        with self.assertRaisesRegex(ValueError, 'cannot claim UI'):
            self.validate()

    def test_independence_needs_actual_distinct_runs_context_and_model(self):
        edits = [
            lambda r: r['reviewers'][1].update(run_ref=r['reviewers'][0]['run_ref']),
            lambda r: r['reviewers'][1].update(context_ref=r['reviewers'][0]['context_ref']),
            lambda r: r['reviewers'][0].update(fresh_context=False),
            lambda r: r['reviewers'][0].update(model=''),
        ]
        for edit in edits:
            with self.subTest(edit=edit):
                self.setUp()
                self.live_report()
                edit(self.report)
                with self.assertRaises(ValueError):
                    self.validate()

    def test_limited_single_review_may_honestly_disclose_shared_context(self):
        self.live_report()
        self.report['coverage']['independent_reviews'] = False
        self.report['reviewers'][0]['fresh_context'] = False
        self.validate()
        self.report['reviewers'][0]['limitations'] = []
        with self.assertRaisesRegex(ValueError, 'shared context'):
            self.validate()

    def test_missing_evidence_and_dangling_task_links_are_rejected(self):
        edits = [
            lambda r: r['attempts'][0].update(evidence_refs=[]),
            lambda r: r['attempts'][0].update(reviewer_id='missing'),
            lambda r: r['claims'][0].update(attempt_ids=['missing']),
            lambda r: r['routes'][0].update(attempt_ids=['missing']),
            lambda r: r['attempts'][3].update(limitations=[]),
        ]
        for edit in edits:
            with self.subTest(edit=edit):
                self.setUp()
                edit(self.report)
                with self.assertRaises(ValueError):
                    self.validate()

    def test_supported_claim_needs_passing_evidence_not_unrun_or_failed_task(self):
        claim = self.report['claims'][0]
        claim.update(verdict='supported', attempt_ids=['A2'])
        self.validate()
        for attempt_id in ('A1', 'A4'):
            with self.subTest(attempt=attempt_id):
                claim['attempt_ids'] = [attempt_id]
                with self.assertRaisesRegex(ValueError, 'passing evidenced attempt'):
                    self.validate()

    def test_recording_completion_needs_stream_playback_and_library(self):
        self.live_report()
        self.report['recording'].update(status='COMPLETE', stream_start_ref='test:start',
                                        finalized_asset_ref='test:playable', library_ref='test:library',
                                        playback_verified=True)
        self.validate()
        complete = deepcopy(self.report['recording'])
        for field in ('stream_start_ref', 'finalized_asset_ref', 'library_ref', 'playback_verified'):
            with self.subTest(field=field):
                self.report['recording'] = deepcopy(complete)
                self.report['recording'][field] = False if field == 'playback_verified' else None
                with self.assertRaises(ValueError):
                    self.validate()
        self.report['recording'] = complete
        self.report['basis'] = 'supplied_fixture'
        self.report['coverage']['independent_reviews'] = False
        for attempt in self.report['attempts']:
            if attempt['evidence_type'] != 'none':
                attempt['evidence_type'] = 'supplied_fixture'
        with self.assertRaisesRegex(ValueError, 'cannot complete recording'):
            self.validate()

    def test_promotion_keeps_idea_history_and_canonical_proposal_independent(self):
        route = self.report['routes'][3]
        for classification in ('strategic', 'technical'):
            route['origin']['classification'] = classification
            self.validate()
        original = deepcopy(route)
        for edit in (
            lambda r: r['origin'].update(idea=None),
            lambda r: r['origin']['idea'].update(history_refs=[]),
            lambda r: r['promotion'].update(canonical_proposal_ref='test:other-proposal'),
        ):
            with self.subTest(edit=edit):
                self.report['routes'][3] = deepcopy(original)
                edit(self.report['routes'][3])
                with self.assertRaises(ValueError):
                    self.validate()

    def test_derived_routes_require_canonical_sources_kind_and_provenance(self):
        original = deepcopy(self.report['routes'][0])
        for name, value in (('source_id', ''), ('destination_ref', ''), ('source_revision', ''),
                            ('kind', 'new testing backlog'), ('provenance_refs', [])):
            with self.subTest(field=name):
                self.report['routes'][0] = deepcopy(original)
                self.report['routes'][0][name] = value
                with self.assertRaises(ValueError):
                    self.validate()

    def test_unbounded_or_exceeded_budgets_are_rejected(self):
        for field, value in (('max_runs', 2), ('max_runs', -1), ('max_task_attempts', 3),
                             ('max_task_attempts', True), ('stop_condition', '')):
            with self.subTest(field=field, value=value):
                self.setUp()
                self.report['coverage'][field] = value
                with self.assertRaises(ValueError):
                    self.validate()

    def test_zero_reviewers_and_tasks_is_valid_blocked_coverage(self):
        self.report.update(reviewers=[], attempts=[], claims=[], routes=[])
        self.report['coverage'].update(max_runs=0, max_task_attempts=0,
                                       rationale='No app access or independent agents. All tasks blocked.')
        self.validate()

    def test_fixture_cannot_claim_persistence_publication_or_retest(self):
        for change in (
            dict(reporting_state='persisted', readback_ref='fixture:receipt'),
            dict(publication_authorized=True, approval_ref='fixture:idea-answer'),
            dict(retest_status='PASS', retest_ref='fixture:edited-draft'),
        ):
            with self.subTest(change=change):
                self.setUp()
                self.report['handoff'].update(change)
                with self.assertRaises(ValueError):
                    self.validate()

    def test_live_updates_still_need_readback_separate_approval_and_retest_evidence(self):
        for change in (dict(reporting_state='persisted'), dict(publication_authorized=True),
                       dict(retest_status='PASS')):
            with self.subTest(change=change):
                self.setUp()
                self.live_report()
                self.report['handoff'].update(change)
                with self.assertRaises(ValueError):
                    self.validate()

    def test_package_smoke_includes_report_workflow_in_each_format(self):
        output = render(ROOT)
        refs = ('workflows/APP_USER_TESTING.md', 'templates/APP_USER_TESTING.md')
        for ref in refs:
            canonical = (ROOT / ref).read_bytes()
            self.assertEqual(output[SKILL + '/references/' + ref], canonical)
            self.assertIn(('## Source: ' + ref).encode(), output['dist/chatgpt/KNOWLEDGE.md'])
            for archive, prefix in (
                ('skill', 'agent-workflows/references/'),
                ('plugin', 'skills/agent-workflows/references/'),
            ):
                with zipfile.ZipFile(io.BytesIO(output['dist/agent-workflows-' + archive + '.zip'])) as z:
                    self.assertEqual(z.read(prefix + ref), canonical)
        # The evidence fixture/helper must never travel as installed runtime or real data.
        for path, data in output.items():
            if path.endswith('.zip'):
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    self.assertFalse(any(name.endswith(('.py', '.json')) and 'plugin.json' not in name
                                         for name in z.namelist()))


if __name__ == '__main__':
    unittest.main()
