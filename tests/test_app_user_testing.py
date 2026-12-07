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

    def test_supported_claim_needs_matching_directional_evidence(self):
        claim = self.report['claims'][0]
        claim.update(verdict='supported', attempt_ids=['A2'])
        links = deepcopy(claim['evidence_links'])
        claim['evidence_links'] = [links[1]]
        self.validate()
        for attempt_id, relation in (('A1', 'contradicts'), ('A4', 'inconclusive')):
            with self.subTest(attempt=attempt_id, relation=relation):
                claim['attempt_ids'] = [attempt_id]
                claim['evidence_links'] = [dict(attempt_id=attempt_id, relation=relation,
                                               rationale='This result does not support the save promise.')]
                with self.assertRaisesRegex(ValueError, 'matching directional evidence'):
                    self.validate()

    def test_r1_exact_claim_repros_and_updated_contract_variants_are_rejected(self):
        # Reproduce R1's original inputs without new fields, and with explicit links
        # retained, so rejection cannot depend solely on the schema extension.
        for legacy in (True, False):
            for case in ('mixed_evidence_supported', 'pass_only_contradicted'):
                with self.subTest(legacy=legacy, case=case):
                    self.setUp()
                    claim = self.report['claims'][0]
                    claim.update(verdict='supported', limitations=[])
                    if case == 'pass_only_contradicted':
                        claim.update(verdict='contradicted', attempt_ids=['A2'])
                        claim['evidence_links'] = [claim['evidence_links'][1]]
                    if legacy:
                        for row in self.report['claims']:
                            row.pop('evidence_links')
                            row.pop('qualification')
                    message = ('declare each attempt' if legacy else
                               'mixed evidence' if case == 'mixed_evidence_supported' else
                               'matching directional evidence')
                    with self.assertRaisesRegex(ValueError, message):
                        self.validate()

    def test_mixed_evidence_allows_qualified_support_or_scoped_contradiction(self):
        claim = self.report['claims'][0]
        for verdict, scope, treatment in (
            ('supported', 'Only the delayed-reload condition.',
             'A1 failed immediate reload; delayed support does not verify the unconditional promise.'),
            ('contradicted', 'Unconditional guarantee refuted by immediate reload.',
             'A2 succeeded after waiting; this does not imply every save fails.'),
        ):
            with self.subTest(verdict=verdict):
                claim.update(verdict=verdict, qualification=dict(scope=scope, counterevidence=treatment))
                self.validate()
        valid = deepcopy(claim)
        for field in ('scope', 'counterevidence', 'limitations'):
            with self.subTest(missing=field):
                self.report['claims'][0] = deepcopy(valid)
                claim = self.report['claims'][0]
                if field == 'limitations':
                    claim[field] = []
                else:
                    claim['qualification'][field] = ''
                with self.assertRaises(ValueError):
                    self.validate()

    def test_task_status_does_not_determine_claim_direction(self):
        claim = self.report['claims'][0]
        claim.update(text='Immediate reload can lose a card.', verdict='supported', attempt_ids=['A1'],
                     evidence_links=[dict(attempt_id='A1', relation='supports',
                                          rationale='The failed persistence task observed that loss.')])
        self.validate()
        claim.update(text='No saved card survives any reload.', verdict='contradicted', attempt_ids=['A2'],
                     evidence_links=[dict(attempt_id='A2', relation='contradicts',
                                          rationale='The passing delayed-reload task is a counterexample.')])
        self.validate()

    def test_claim_links_must_explain_every_selected_attempt_once(self):
        original = deepcopy(self.report['claims'][0]['evidence_links'])
        for links in (original[:1], original + [original[0]],
                      [dict(original[0], rationale=''), original[1]],
                      [dict(original[0], attempt_id='missing'), original[1]]):
            with self.subTest(links=links):
                self.report['claims'][0]['evidence_links'] = links
                with self.assertRaises(ValueError):
                    self.validate()

    def test_r1_independent_metadata_without_returned_results_is_rejected(self):
        self.live_report()
        self.report.update(attempts=[], claims=[], routes=[])
        with self.assertRaisesRegex(ValueError, 'every independent reviewer needs an attributed task result'):
            self.validate()

    def test_each_independent_reviewer_needs_returned_coverage(self):
        self.live_report()
        self.report.update(claims=[], routes=[])
        self.report['attempts'] = [a for a in self.report['attempts'] if a['reviewer_id'] != 'critic']
        with self.assertRaisesRegex(ValueError, 'every independent reviewer'):
            self.validate()

    def test_failed_live_tasks_are_valid_independent_coverage(self):
        self.live_report()
        self.report.update(claims=[], routes=[])
        self.report['attempts'] = self.report['attempts'][:3]
        for attempt in self.report['attempts']:
            attempt.update(status='FAIL', observed='Attempted UI task did not reach its expected result.')
        self.validate()

    def test_blocked_or_unrun_returns_are_honest_coverage_not_live_acceptance(self):
        self.live_report()
        self.report.update(claims=[], routes=[])
        self.report['attempts'] = self.report['attempts'][:3]
        for attempt, status in zip(self.report['attempts'], ('BLOCKED', 'NOT RUN', 'BLOCKED')):
            attempt.update(status=status, evidence_type='none', evidence_refs=[],
                           initial_state='Test environment unavailable.', action='No UI action attempted.',
                           observed='Task not performed because the test environment was unavailable.',
                           limitations=['Prerequisite unavailable; no completed UI task or capability proof.'])
        self.validate()
        original = deepcopy(self.report)
        self.report.update(live_acceptance=True, acceptance_ref='test:assertion')
        with self.assertRaisesRegex(ValueError, 'no live UI pass'):
            self.validate()
        self.report = deepcopy(original)
        self.report['claims'] = [dict(id='test-claim', text='Task works.', source_ref='test:copy',
                                     verdict='supported', attempt_ids=['A1'], limitations=[], qualification=None,
                                     evidence_links=[dict(attempt_id='A1', relation='supports',
                                                          rationale='Claimed from a blocked task.')])]
        with self.assertRaisesRegex(ValueError, 'directional evidence needs an observed task result'):
            self.validate()
        self.report = deepcopy(original)
        self.report['attempts'][0].update(evidence_type='live_ui')
        with self.assertRaisesRegex(ValueError, 'observation reference'):
            self.validate()

    def test_document_or_fixture_results_cannot_masquerade_as_live_coverage(self):
        for evidence_type in ('document', 'supplied_fixture'):
            with self.subTest(evidence_type=evidence_type):
                self.setUp()
                self.live_report()
                self.report['attempts'][0]['evidence_type'] = evidence_type
                with self.assertRaisesRegex(ValueError, 'not a returned live task result'):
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
