"""The agent-work folder standard (AW-POLICY-AGENT-WORK-01): the checker, the renderer, the example and the pages agree."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import agent_work  # noqa: E402

EXAMPLE = ROOT / 'examples' / 'agent-work'


def example():
    return agent_work.load(EXAMPLE)


def proposal(data, pid):
    return next(p for p in data['proposals']['proposals'] if p['id'] == pid)


class ExampleFolder(unittest.TestCase):
    def test_example_is_valid(self):
        self.assertEqual(agent_work.check(example()), [])

    def test_example_readme_is_current(self):
        rendered = agent_work.render(example())
        self.assertEqual((EXAMPLE / 'README.md').read_text(encoding='utf-8'), rendered)
        self.assertTrue(rendered.startswith(agent_work.README_HEADER))

    def test_summary(self):
        s = agent_work.summary(example())
        self.assertEqual(s['agent_ready'], ['P-001'])
        self.assertEqual(s['awaiting_approval'], ['P-002', 'P-003'])
        self.assertEqual(s['too_big'], ['P-003'])
        self.assertEqual(s['start_here'], 'OP-001')


class Rules(unittest.TestCase):
    def problems_after(self, change):
        data = copy.deepcopy(example())
        change(data)
        return agent_work.check(data)

    def assertProblem(self, change, text):
        problems = self.problems_after(change)
        self.assertTrue(any(text in p for p in problems), problems)

    def test_feature_is_required(self):
        self.assertProblem(lambda d: proposal(d, 'P-002').pop('feature'), 'feature must say')

    def test_feature_is_one_short_sentence(self):
        self.assertProblem(lambda d: proposal(d, 'P-002').update(feature='Saves carts. Also adds coupons.'), 'one sentence')
        self.assertProblem(lambda d: proposal(d, 'P-002').update(feature='Keeps your cart'), 'one sentence')
        long = ' '.join(['word'] * 31) + '.'
        self.assertProblem(lambda d: proposal(d, 'P-002').update(feature=long), 'longer than 30 words')

    def test_feature_uses_plain_words(self):
        for text in ('Adds a `pending` state to checkout.', 'Changes src/cart.ts so carts persist.',
                     'Finishes AW-001 for carts.', 'Stores the cart_id in the browser.'):
            self.assertProblem(lambda d, t=text: proposal(d, 'P-002').update(feature=t), 'plain words')

    def test_feature_from_is_request_or_summary(self):
        self.assertProblem(lambda d: proposal(d, 'P-002').update(feature_from='guess'), 'feature_from')

    def test_owner_can_approve_an_ambitious_proposal(self):
        data = copy.deepcopy(example())
        proposal(data, 'P-001')['too_big'] = True
        self.assertEqual(agent_work.check(data), [])
        self.assertEqual(agent_work.summary(data)['agent_ready'], ['P-001'])
        self.assertEqual(agent_work.summary(data)['too_big'], ['P-001', 'P-003'])

    def test_owner_priority_needs_a_date(self):
        self.assertProblem(lambda d: proposal(d, 'P-002').update(priority_source='owner'), 'priority_set_on')
        self.assertProblem(lambda d: proposal(d, 'P-002').update(priority_source='agent'), 'priority_source')

    def test_rank_is_unique_while_awaiting_approval(self):
        self.assertProblem(lambda d: proposal(d, 'P-003').update(rank=1), 'rank must be unique')
        self.assertProblem(lambda d: proposal(d, 'P-003').update(rank=0), 'rank must be a whole number')

    def test_awaiting_approval_follows_rank(self):
        data = copy.deepcopy(example())
        proposal(data, 'P-002')['rank'] = 3
        self.assertEqual(agent_work.summary(data)['awaiting_approval'], ['P-003', 'P-002'])

    def test_suggested_priority_does_not_make_ready(self):
        data = copy.deepcopy(example())
        p = proposal(data, 'P-002')
        p.update(status='approved', priority='P0')
        data['decisions']['decisions'][0]['state'] = 'dropped'
        self.assertNotIn('P-002', agent_work.summary(data)['agent_ready'])

    def test_approval_needs_owner_words_and_date(self):
        self.assertProblem(lambda d: proposal(d, 'P-001')['agent_work'].pop('owner_words'), 'owner_words')
        self.assertProblem(lambda d: proposal(d, 'P-001')['agent_work'].update(on='soon'), 'agent_work.on')

    def test_open_decision_blocks_ready(self):
        data = copy.deepcopy(example())
        proposal(data, 'P-001')['decisions'] = ['P-002-D01']
        self.assertEqual(agent_work.summary(data)['agent_ready'], [])

    def test_decision_shape(self):
        self.assertProblem(lambda d: d['decisions']['decisions'][0].update(question='Expire carts'), 'question mark')
        self.assertProblem(lambda d: d['decisions']['decisions'][0].update(suggested='Yes after thirty days'), 'one to three words')
        self.assertProblem(lambda d: d['decisions']['decisions'][0].update(state='answered'), 'answer')

    def test_cross_references(self):
        self.assertProblem(lambda d: proposal(d, 'P-002')['decisions'].append('NOPE'), 'names decision NOPE')
        self.assertProblem(lambda d: d['tasks']['tasks'][0].update(parent='NOPE'), 'parent NOPE')

    def test_duplicate_ids(self):
        self.assertProblem(lambda d: d['proposals']['proposals'].append(dict(proposal(d, 'P-002'))), 'duplicate id P-002')


class CommandLine(unittest.TestCase):
    def test_render_check_detects_stale_readme(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in agent_work.FILES.values():
                (folder / name).write_text((EXAMPLE / name).read_text(encoding='utf-8'), encoding='utf-8')
            self.assertEqual(agent_work.main(['x', 'render', str(folder), '--check']), 1)
            self.assertEqual(agent_work.main(['x', 'render', str(folder)]), 0)
            self.assertEqual(agent_work.main(['x', 'render', str(folder), '--check']), 0)
            (folder / 'proposals.json').write_text('{"schema": "agent-work/0"}', encoding='utf-8')
            self.assertEqual(agent_work.main(['x', 'check', str(folder)]), 1)


class Pages(unittest.TestCase):
    def test_policy_page_names_both_owner_rules(self):
        page = (ROOT / 'workflows' / 'AGENT_WORK.md').read_text(encoding='utf-8')
        for heading in ('## One proposal, one small feature', '## Priority alignment'):
            self.assertIn(heading, page)
        self.assertIn('AW-POLICY-AGENT-WORK-01', page)

    def test_template_fields_match_the_checker(self):
        template = (ROOT / 'templates' / 'AGENT_WORK.md').read_text(encoding='utf-8')
        for field in ('"feature"', '"too_big"', '"priority_source"', '"priority_set_on"', '"rank"', '"agent_work"', f'"{agent_work.SCHEMA}"'):
            self.assertIn(field, template)

    def test_registered_in_indexes_and_manifest(self):
        manifest = json.loads((ROOT / 'packaging' / 'manifest.json').read_text(encoding='utf-8'))
        self.assertIn('workflows/AGENT_WORK.md', manifest['references'])
        self.assertIn('templates/AGENT_WORK.md', manifest['references'])
        self.assertIn('(AGENT_WORK.md)', (ROOT / 'workflows' / 'README.md').read_text(encoding='utf-8'))
        self.assertIn('(AGENT_WORK.md)', (ROOT / 'templates' / 'README.md').read_text(encoding='utf-8'))
        self.assertIn('**Feature:**', (ROOT / 'templates' / 'PROPOSAL.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
