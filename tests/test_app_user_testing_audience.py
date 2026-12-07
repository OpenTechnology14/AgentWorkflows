"""Synthetic audience/persona provenance checks; no research, runtime or live agent use."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from app_testing_contract import canonical_kinds, validate_report
from build import ROOT


class AudiencePersonaTests(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((ROOT/'tests/fixtures/app_user_testing_audience.json').read_text())
        self.kinds = canonical_kinds(ROOT)

    def validate(self):
        return validate_report(self.report, self.kinds)

    def add_second_version(self):
        audience = self.report['audience_review']
        audience['version'] = 2
        updated = deepcopy(audience['personas'][0])
        updated.update(version=2, change_note='Explicit synthetic audience update; first version retained.')
        updated['history_refs'].append(updated['source_ref']+'@v2')
        updated['attributes']['communication_style']['value'] = 'Brief questions followed by an explicit example.'
        audience['personas'].append(updated)
        return updated

    def test_supplied_profiles_validate_without_mutation_or_research_claim(self):
        before = deepcopy(self.report)
        self.assertIs(self.validate(), self.report)
        self.assertEqual(self.report, before)
        self.assertEqual(self.report['audience_review']['state'], 'supplied')
        self.assertFalse(self.report['live_acceptance'])
        self.assertEqual(self.report['audience_review']['personas'][2]['attributes']['target_segment']['basis'],
                         'hypothesis')

    def test_legacy_report_stays_valid_without_invented_audience_provenance(self):
        legacy = json.loads((ROOT/'tests/fixtures/app_user_testing_supplied.json').read_text())
        before = deepcopy(legacy)
        validate_report(legacy, self.kinds)
        self.assertEqual(legacy, before)
        self.assertNotIn('audience_review', legacy)

    def test_new_linkage_cannot_bypass_validation_under_legacy_version(self):
        self.report['schema_version'] = 1
        with self.assertRaisesRegex(ValueError, 'audience linkage requires schema version 2'):
            self.validate()
        self.report.pop('audience_review')
        with self.assertRaisesRegex(ValueError, 'persona assignment requires schema version 2'):
            self.validate()

    def test_initial_review_requires_all_source_categories(self):
        original = deepcopy(self.report['audience_review']['input_refs'])
        for name in original:
            with self.subTest(source=name):
                self.report['audience_review']['input_refs'] = dict(original, **{name:''})
                with self.assertRaises(ValueError):
                    self.validate()

    def test_explicit_unavailable_source_remains_honest_gap(self):
        audience = self.report['audience_review']
        audience['input_refs']['market_audience_evidence'] = 'unavailable: no market study was supplied'
        self.validate()

    def test_icp_matches_and_documented_trait_sources_must_be_retained(self):
        original = deepcopy(self.report)
        for edit in (
            lambda r: r['audience_review']['icp_reconciliation'].update(source_refs=[]),
            lambda r: r['audience_review']['personas'][0].update(icp_source_refs=[]),
            lambda r: r['audience_review']['personas'][0]['attributes']['goals_jobs'].update(source_refs=[]),
            lambda r: r['audience_review']['personas'][0]['attributes']['goals_jobs'].update(source_refs=['unknown:source']),
        ):
            with self.subTest(edit=edit):
                self.report = deepcopy(original)
                edit(self.report)
                with self.assertRaises(ValueError):
                    self.validate()

    def test_hypotheses_need_reasons_and_cannot_be_labelled_research_or_approval(self):
        original = deepcopy(self.report)
        for change in (dict(hypothesis_note=''), dict(basis='verified market research'),
                       dict(basis='owner approved'), dict(basis='documented', source_refs=[])):
            with self.subTest(change=change):
                self.report = deepcopy(original)
                self.report['audience_review']['personas'][2]['attributes']['target_segment'].update(change)
                with self.assertRaises(ValueError):
                    self.validate()

    def test_assignment_needs_known_persona_source_and_exact_version(self):
        original = deepcopy(self.report['reviewers'][0]['persona_ref'])
        for change in (dict(source_id='missing'), dict(source_ref='wrong:ref'), dict(version=99),
                       dict(version=0), dict(version=True)):
            with self.subTest(change=change):
                self.report['reviewers'][0]['persona_ref'] = dict(original, **change)
                with self.assertRaises(ValueError):
                    self.validate()

    def test_reviewers_receive_persona_and_original_source_context(self):
        original = list(self.report['reviewers'][0]['context_sources'])
        required = [self.report['audience_review']['source_ref'],
                    self.report['audience_review']['personas'][0]['source_ref'], 'fixture:icps/solo@v1']
        for ref in required:
            with self.subTest(missing=ref):
                self.report['reviewers'][0]['context_sources'] = [x for x in original if x != ref]
                with self.assertRaisesRegex(ValueError, 'source context must be supplied'):
                    self.validate()

    def test_qa_overlay_is_not_a_saved_persona_substitute(self):
        self.report['reviewers'][0].pop('persona_ref')
        self.report['reviewers'][0]['qa_overlay'] = 'novice'
        with self.assertRaises(ValueError):
            self.validate()

    def test_reviewers_need_different_canonical_profiles_not_relabelled_clones(self):
        self.report['reviewers'][1]['persona_ref'] = deepcopy(self.report['reviewers'][0]['persona_ref'])
        with self.assertRaisesRegex(ValueError, 'different saved personas'):
            self.validate()
        self.setUp()
        personas = self.report['audience_review']['personas']
        for name in personas[0]['attributes']:
            personas[1]['attributes'][name]['value'] = personas[0]['attributes'][name]['value']
        with self.assertRaisesRegex(ValueError, 'relabelled clone'):
            self.validate()

    def test_retests_keep_old_versions_and_explicit_updates_keep_history(self):
        updated = self.add_second_version()
        self.validate()
        self.assertEqual(self.report['reviewers'][0]['persona_ref']['version'], 1)
        self.report['reviewers'][0]['persona_ref']['version'] = 2
        self.validate()
        self.assertEqual(updated['origin_review_version'], 1)
        self.assertEqual(self.report['audience_review']['personas'][0]['version'], 1)

    def test_different_segment_labels_cannot_substitute_for_different_personalities(self):
        profiles = self.report['audience_review']['personas']
        for name in ('personality', 'communication_style', 'review_style'):
            profiles[1]['attributes'][name]['value'] = profiles[0]['attributes'][name]['value']
        with self.assertRaisesRegex(ValueError, 'distinct saved personalities'):
            self.validate()

    def test_different_personalities_can_share_a_communication_style(self):
        profiles = self.report['audience_review']['personas']
        profiles[1]['attributes']['communication_style']['value'] = profiles[0]['attributes']['communication_style']['value']
        self.validate()

    def test_updates_cannot_erase_history_change_origin_or_omit_reason(self):
        self.add_second_version()
        original = deepcopy(self.report)
        for change in (dict(history_refs=['only:new']), dict(origin_review_version=2),
                       dict(change_note=''), dict(source_ref='new:canonical-ref')):
            with self.subTest(change=change):
                self.report = deepcopy(original)
                self.report['audience_review']['personas'][-1].update(change)
                with self.assertRaises(ValueError):
                    self.validate()

    def test_saved_personas_need_readback_before_live_assignment(self):
        # Fabricated live-shaped validator input, never actual run/persistence evidence.
        self.report['basis'] = 'live_agent_attempts'
        self.report['coverage']['independent_reviews'] = True
        for attempt in self.report['attempts']:
            if attempt['evidence_type'] != 'none': attempt['evidence_type'] = 'live_ui'
        audience = self.report['audience_review']
        audience['state'] = 'prepared'
        with self.assertRaisesRegex(ValueError, 'save/read back personas'):
            self.validate()
        audience['state'] = 'saved'
        with self.assertRaisesRegex(ValueError, 'readback_ref'):
            self.validate()
        audience['readback_ref'] = 'test:persona-readback'
        self.validate()

    def test_fixture_personas_cannot_claim_real_persistence(self):
        self.report['audience_review'].update(state='saved', readback_ref='fixture:receipt')
        with self.assertRaisesRegex(ValueError, 'cannot claim real persona persistence'):
            self.validate()

    def test_initial_prepared_audience_review_can_have_zero_app_reviewers(self):
        self.report['basis'] = 'document_review'
        self.report['audience_review']['state'] = 'prepared'
        self.report.update(reviewers=[], attempts=[], claims=[], routes=[])
        self.report['coverage'].update(max_runs=0, max_task_attempts=0,
                                       rationale='Persona drafts prepared; no app review started.')
        self.validate()

    def test_r3_same_canonical_ref_cannot_alias_different_ids(self):
        baseline = deepcopy(self.report)
        for number in (1, 2):
            for identical in (False, True):
                for live_shaped in (False, True):
                    with self.subTest(version=number, identical=identical, live_shaped=live_shaped):
                        self.report = deepcopy(baseline)
                        profiles = self.report['audience_review']['personas']
                        if identical:
                            profiles[1] = dict(deepcopy(profiles[0]), source_id=profiles[1]['source_id'])
                        profile = profiles[1]
                        profile.update(source_ref=profiles[0]['source_ref'], version=number,
                                       history_refs=[profiles[0]['source_ref']+'@v1'])
                        if number == 2:
                            profile['history_refs'].append(profile['source_ref']+'@v2')
                            profile['change_note'] = 'Another version cannot create another identity.'
                        self.report['reviewers'][1]['persona_ref'].update(source_ref=profile['source_ref'],
                                                                        version=number)
                        self.report['reviewers'][1]['context_sources'].extend(
                            [profile['source_ref'], *profile['source_context_refs']])
                        if live_shaped:
                            # Fabricated validator input, not actual persistence/live evidence.
                            self.report['basis'] = 'live_agent_attempts'
                            self.report['coverage']['independent_reviews'] = True
                            self.report['audience_review'].update(state='saved', readback_ref='test:readback')
                            for attempt in self.report['attempts']:
                                if attempt['evidence_type'] != 'none': attempt['evidence_type'] = 'live_ui'
                        with self.assertRaisesRegex(ValueError, 'canonical record ref aliases different source IDs'):
                            self.validate()

    def test_r3_alias_conflicts_reject_even_without_reviewer_assignments(self):
        profiles = self.report['audience_review']['personas']
        profiles[1]['source_ref'] = profiles[0]['source_ref']
        self.report.update(reviewers=[], attempts=[], claims=[], routes=[])
        with self.assertRaisesRegex(ValueError, 'canonical record ref aliases different source IDs'):
            self.validate()

    def test_r3_one_identity_version_rejects_identical_or_conflicting_snapshots(self):
        baseline = deepcopy(self.report)
        for conflicting in (False, True):
            with self.subTest(conflicting=conflicting):
                self.report = deepcopy(baseline)
                duplicate = deepcopy(self.report['audience_review']['personas'][0])
                if conflicting:
                    duplicate['attributes']['personality']['value'] = 'Conflicting snapshot of the same saved version.'
                self.report['audience_review']['personas'].append(duplicate)
                with self.assertRaisesRegex(ValueError, 'duplicate snapshot version'):
                    self.validate()

    def test_r3_retained_versions_are_history_not_different_reviewer_personas(self):
        updated = self.add_second_version()
        self.validate()  # Distinct saved profiles plus retained v1/v2 history are legitimate.
        self.report['reviewers'][1]['persona_ref'] = {
            name:updated[name] for name in ('source_id', 'source_ref', 'version')}
        with self.assertRaisesRegex(ValueError, 'canonical records, not versions or aliases'):
            self.validate()

    def test_r3_shared_document_profiles_use_explicit_qualified_refs(self):
        for profile, reviewer in zip(self.report['audience_review']['personas'], self.report['reviewers']):
            ref = 'fixture:profiles#'+profile['source_id']
            profile.update(source_ref=ref, history_refs=[ref+'@v1'])
            reviewer['persona_ref']['source_ref'] = ref
            reviewer['context_sources'].append(ref)
        before = deepcopy(self.report)
        self.validate()
        self.assertEqual(self.report, before)

    def bind_http_test_ref(self, index, ref, number=1):
        profile = self.report['audience_review']['personas'][index]
        profile.update(source_ref=ref, version=number, history_refs=[ref+'@v1'])
        if number > 1:
            profile.update(history_refs=[ref+'@v1', ref+'@v2'], change_note='Explicit synthetic version.')
        self.report['reviewers'][index]['persona_ref'].update(source_ref=ref, version=number)
        self.report['reviewers'][index]['context_sources'].append(ref)

    def test_r4_equivalent_http_refs_cannot_create_different_personas(self):
        baseline = deepcopy(self.report)
        pairs = (
            ('https://example.invalid/profiles#solo', 'https://EXAMPLE.INVALID/profiles#solo'),
            ('https://example.invalid/profiles#solo', 'HTTPS://example.invalid/profiles#solo'),
            ('https://example.invalid/profiles#solo', 'https://example.invalid:443/profiles#solo'),
            ('http://example.invalid/profiles#solo', 'HTTP://EXAMPLE.INVALID:80/profiles#solo'),
            ('https://example.invalid#solo', 'https://example.invalid/#solo'),
        )
        for first, alias in pairs:
            for number in (1, 2):
                for live_shaped in (False, True):
                    with self.subTest(alias=alias, version=number, live_shaped=live_shaped):
                        self.report = deepcopy(baseline)
                        self.bind_http_test_ref(0, first)
                        self.bind_http_test_ref(1, alias, number)
                        if live_shaped:
                            # Fabricated branch input only; no actual live task/storage evidence.
                            self.report['basis'] = 'live_agent_attempts'
                            self.report['coverage']['independent_reviews'] = True
                            self.report['audience_review'].update(state='saved', readback_ref='test:readback')
                            for attempt in self.report['attempts']:
                                if attempt['evidence_type'] != 'none': attempt['evidence_type'] = 'live_ui'
                        before = deepcopy(self.report)
                        with self.assertRaisesRegex(ValueError, 'canonical record ref aliases different source IDs'):
                            self.validate()
                        self.assertEqual(self.report, before)

    def test_r4_padded_canonical_ids_refs_and_controls_reject(self):
        baseline = deepcopy(self.report)
        edits = (
            lambda r: r['audience_review'].update(source_id=' AUDIENCE-1'),
            lambda r: r['audience_review']['personas'][0].update(source_id='ICP-SOLO '),
            lambda r: r['reviewers'][0]['persona_ref'].update(source_id=' ICP-SOLO '),
            lambda r: r['audience_review']['personas'][0].update(source_ref=' https://example.invalid/profiles#solo '),
            lambda r: r['reviewers'][0]['persona_ref'].update(source_ref='fixture:personas/solo '),
            lambda r: r['audience_review']['personas'][0].update(source_ref='https://exam\tple.invalid/profiles#solo'),
            lambda r: r['audience_review']['personas'][0].update(source_ref='fixture:personas/so\nlo'),
        )
        for edit in edits:
            with self.subTest(edit=edit):
                self.report = deepcopy(baseline)
                edit(self.report)
                with self.assertRaisesRegex(ValueError, 'not canonical'):
                    self.validate()

    def test_r4_meaningful_http_path_query_fragment_and_endpoint_differences_stay_distinct(self):
        baseline = deepcopy(self.report)
        pairs = (
            ('https://example.invalid/Profiles#solo', 'https://example.invalid/profiles#solo'),
            ('https://example.invalid/profiles?Role=solo#card', 'https://example.invalid/profiles?role=solo#card'),
            ('https://example.invalid/profiles?id=Solo#card', 'https://example.invalid/profiles?id=solo#card'),
            ('https://example.invalid/profiles?a=1&b=2#card', 'https://example.invalid/profiles?b=2&a=1#card'),
            ('https://example.invalid/profiles#Solo', 'https://example.invalid/profiles#solo'),
            ('https://example.invalid/profiles#solo', 'https://example.invalid/profiles?#solo'),
            ('https://example.invalid/profiles', 'https://example.invalid/profiles#'),
            ('https://example.invalid/profiles#solo', 'https://example.invalid:444/profiles#solo'),
            ('http://example.invalid/profiles#solo', 'https://example.invalid/profiles#solo'),
        )
        for first, second in pairs:
            with self.subTest(first=first, second=second):
                self.report = deepcopy(baseline)
                self.bind_http_test_ref(0, first)
                self.bind_http_test_ref(1, second)
                before = deepcopy(self.report)
                self.validate()
                self.assertEqual(self.report, before)

    def test_r4_opaque_scheme_record_refs_and_ids_remain_case_sensitive(self):
        self.bind_http_test_ref(0, 'Fixture:Profiles#solo')
        self.bind_http_test_ref(1, 'fixture:Profiles#solo')
        self.report['audience_review']['personas'][1]['source_id'] = 'icp-solo'
        self.report['reviewers'][1]['persona_ref']['source_id'] = 'icp-solo'
        self.validate()

    def test_r4_http_equivalent_binding_and_version_history_remain_valid(self):
        self.bind_http_test_ref(0, 'https://example.invalid/profiles#solo')
        self.report['reviewers'][0]['persona_ref']['source_ref'] = 'HTTPS://EXAMPLE.INVALID:443/profiles#solo'
        updated = self.add_second_version()
        updated['source_ref'] = 'HTTPS://EXAMPLE.INVALID:443/profiles#solo'
        before = deepcopy(self.report)
        self.validate()
        self.assertEqual(self.report, before)
        self.assertEqual(self.report['reviewers'][0]['persona_ref']['version'], 1)
        self.report['reviewers'][1]['persona_ref'] = {
            name:updated[name] for name in ('source_id', 'source_ref', 'version')}
        with self.assertRaisesRegex(ValueError, 'canonical records, not versions or aliases'):
            self.validate()

    def test_r4_ambiguous_or_malformed_http_refs_require_absolute_canonical_input(self):
        baseline = deepcopy(self.report)
        for ref in ('https:profiles#solo', 'https://example.invalid:bad/profiles#solo',
                    'https://example.invalid/pro files#solo'):
            with self.subTest(ref=ref):
                self.report = deepcopy(baseline)
                self.report['audience_review']['personas'][0]['source_ref'] = ref
                with self.assertRaises(ValueError):
                    self.validate()


if __name__ == '__main__':
    unittest.main()
