"""The Questions index is derived from each project's gate tables; these tests pin how it is read, rendered and checked.

Everything runs offline. The network is replaced, and the only repository touched is a throwaway one built in a temporary
directory.
"""
from pathlib import Path
import contextlib
import copy
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
import questions_index as qi  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
REF = 'a' * 40
TABLE = """# Lane

| ID | Decision | Source | Blocks | Default if unanswered | State |
|---|---|---|---|---|---|
| PL-D01 | Root license **Question:** Confirm MIT as the root license? (yes / no) | P-001 §4 | Public release | Keep private | open — the only gate on release. More text. |
| PL-D02 | Supported OS **Question:** Make macOS and Ubuntu the supported systems? | P-001 | The release workflow | Both, unverified | blocked by PL-D01 |
| PL-D03 | An answered one **Question:** Was this answered? | P-001 | Nothing | None | **Resolved** — landed on main |
| PL-D04 | Has a pipe **Question:** Pick a \\| b or c? | P-001 | Docs \\| code | Pick b | open |
| PL-D05 | No question here, so not a decision | P-001 | Nothing | None | open |
| PL-D06 | Too **Question:** Many cells? | P-001 | Nothing | None | open | extra |

Prose: the rule is `**Question:** <one short sentence>` and that mention is documentation, not a decision.

**Decision for the owner:** a paragraph decision. **Question:** Give it its own lane document?

| ID | Run | Proof | Needs | Source | State |
|---|---|---|---|---|---|
| ST-R01 | A run, not a decision | Proof | Needs | Source | open |
"""

# Source rows link to their own repository with relative paths; copied here those links would be broken.
LINKED = """| ID | Decision | Source | Default if unanswered | State |
|---|---|---|---|---|
| X-D01 | Pick **Question:** Use [the plan](../plans/P.md#a) or [`code`](../c.py)? | [P-072 §3](../proposals/P.md#3-goals); [guide](<../../g d.md>) | Preserve both, as [`../A.md`](../A.md) does | open |
"""

# A table with no recommendation column of its own: "If accepted as written" is the proposed answer.
ACCEPT = """| ID | Proposal | What accepting it settles | If accepted as written | State |
|---|---|---|---|---|
| EX-A02 | P-068 Local feature | The plan **Question:** Accept the plan? | Hybrid; prototype first (CT-D04) | open |
"""

# A table whose header the parser does not recognise (no ID/State columns): its Question rows must be reported.
UNKNOWN = """| Key | Decision | Status |
|---|---|---|
| K-1 | Pick **Question:** Which one? | open |
"""


class Offline(unittest.TestCase):
    """Replaces a module function for the length of one test."""

    def patched(self, **replacements):
        for name, fake in replacements.items():
            patcher = mock.patch.object(qi, name, fake)
            patcher.start()
            self.addCleanup(patcher.stop)


class ParsingTests(unittest.TestCase):
    def setUp(self):
        self.decisions, self.unindexed = qi.parse_tables(TABLE)
        self.by_id = {d['id']: d for d in self.decisions}

    def test_open_and_blocked_rows_are_decisions_and_resolved_ones_are_not(self):
        self.assertEqual(sorted(self.by_id), ['PL-D01', 'PL-D02', 'PL-D04'])

    def test_the_question_is_the_first_sentence_with_its_options(self):
        self.assertEqual(self.by_id['PL-D01']['question'], 'Confirm MIT as the root license? (yes / no)')
        self.assertEqual(self.by_id['PL-D02']['question'], 'Make macOS and Ubuntu the supported systems?')

    def test_default_blocks_source_and_state_come_from_their_columns(self):
        d = self.by_id['PL-D01']
        self.assertEqual((d['recommended'], d['blocks'], d['depends_on']), ('Keep private', 'Public release', 'P-001 §4'))
        self.assertEqual(d['state'], 'open')            # the first clause of the state, not its whole explanation
        self.assertEqual(self.by_id['PL-D02']['state'], 'blocked by PL-D01')

    def test_an_escaped_pipe_stays_inside_its_cell(self):
        d = self.by_id['PL-D04']
        self.assertEqual(d['question'], 'Pick a | b or c?')
        self.assertEqual(d['blocks'], 'Docs | code')

    def test_the_source_line_is_recorded(self):
        self.assertEqual(self.by_id['PL-D01']['line'], 5)

    def test_a_row_with_the_wrong_number_of_cells_is_reported_not_dropped(self):
        reasons = {(u['line'], u['reason']) for u in self.unindexed}
        self.assertIn((10, 'row has 7 cells, its table has 6'), reasons)

    def test_a_paragraph_decision_is_reported_and_a_mention_in_code_is_not(self):
        lines = [u['line'] for u in self.unindexed]
        self.assertIn(14, lines)                         # the paragraph decision
        self.assertNotIn(12, lines)                      # the sentence that quotes the format in backticks

    def test_rows_without_a_question_are_ignored(self):
        self.assertNotIn('PL-D05', self.by_id)
        self.assertNotIn('ST-R01', self.by_id)

    def test_every_question_line_is_accounted_for_as_a_decision_a_closed_row_or_an_unindexed_entry(self):
        everything, unindexed = qi.parse_tables(TABLE, closed_ok=True)
        marked = sum(1 for line in TABLE.split('\n') if qi.has_question(line))
        self.assertEqual(len(everything) + len(unindexed), marked)

    def test_closed_rows_are_kept_and_marked_only_when_asked_for(self):
        everything, _ = qi.parse_tables(TABLE, closed_ok=True)
        self.assertEqual({d['id'] for d in everything if d.get('closed')}, {'PL-D03'})
        self.assertFalse(any('closed' in d for d in self.decisions))

    def test_a_table_the_parser_does_not_recognise_is_reported_not_skipped(self):
        decisions, unindexed = qi.parse_tables(UNKNOWN)
        self.assertEqual(decisions, [])
        self.assertEqual([(u['line'], u['reason']) for u in unindexed], [(3, 'a Question line outside a table row with an ID')])

    def test_if_accepted_as_written_is_read_as_the_recommendation_when_there_is_no_default_column(self):
        decisions, _ = qi.parse_tables(ACCEPT)
        self.assertEqual(decisions[0]['recommended'], 'Hybrid; prototype first (CT-D04)')
        self.assertEqual(decisions[0]['blocks'], '')

    def test_question_extraction_edge_cases(self):
        self.assertEqual(qi.question_of('x **Question:** Is it? Yes. Then more text.'), 'Is it?')
        self.assertEqual(qi.question_of('**Question:** No mark here'), 'No mark here')
        self.assertEqual(qi.question_of('nothing'), '')
        self.assertTrue(qi.has_question('a **Question:** b'))
        self.assertFalse(qi.has_question('the rule is `**Question:** <sentence>`'))

    def test_the_closed_words_cover_the_example_lane_vocabulary(self):
        # tests/docs/test_decision_questions.py in that repository: resolved, decided, done and dropped are closed
        for word in ('resolved', 'decided', 'done', 'dropped'):
            self.assertIn(word, qi.CLOSED)

    def test_closed_states(self):
        for closed in ('**Resolved** — landed', 'Answered 2026-11-01', 'closed.', 'Done', 'decided 2026-11-12', 'dropped 2026-11-12', 'Resolved'):
            self.assertTrue(qi.state_is_closed(closed), closed)
        for open_ in ('open', 'blocked by ST-D01', 'still open', 'Development authorized', 'Open — resolved in PR 12, pending merge', 'Not resolved'):
            self.assertFalse(qi.state_is_closed(open_), open_)


class LinkTests(unittest.TestCase):
    def setUp(self):
        decisions, _ = qi.parse_tables(LINKED)
        self.row = decisions[0]

    def test_a_link_in_a_cell_is_reduced_to_its_label(self):
        self.assertEqual(self.row['question'], 'Use the plan or `code`?')
        self.assertEqual(self.row['depends_on'], 'P-072 §3; guide')
        self.assertEqual(self.row['recommended'], 'Preserve both, as `../A.md` does')

    def test_no_source_relative_link_reaches_the_rendered_index(self):
        sources = {'projects': [{'project': 'Alpha', 'repo': 'o/alpha', 'visibility': 'private', 'ref': REF, 'files': ['docs/gates.md']}]}
        data = {'decisions': [{'project': 'Alpha', 'file': 'docs/gates.md', **self.row}], 'unindexed': [], 'closed': {'Alpha': 0}}
        targets = re.findall(r'\]\(([^)]*)\)', qi.render(sources, data))
        self.assertTrue(targets)
        for target in targets:
            self.assertTrue(target.startswith(f'https://github.com/o/alpha/blob/{REF}/') or target == 'QUESTIONS.md', target)

    def test_plain_text_and_images(self):
        self.assertEqual(qi.plain('a **b** [c](d) ![e](f.png) g'), 'a b c e g')
        self.assertEqual(qi.plain('[x]\n(not a link)'), '[x] (not a link)')


def sample_root(tmp: Path, decisions=None, unindexed=None, closed=None):
    sources = {'projects': [{'project': 'Alpha', 'repo': 'o/alpha', 'visibility': 'private', 'ref': REF, 'files': ['docs/gates.md']}]}
    found, skipped = qi.parse_tables(TABLE)
    data = {'decisions': decisions if decisions is not None else [{'project': 'Alpha', 'file': 'docs/gates.md', **d} for d in found],
            'unindexed': unindexed if unindexed is not None else [{'project': 'Alpha', 'file': 'docs/gates.md', **u} for u in skipped],
            'closed': closed if closed is not None else {'Alpha': 1}}
    (tmp / 'reporting' / 'questions').mkdir(parents=True)
    qi.dump(tmp / 'reporting' / 'questions' / 'sources.json', sources)
    qi.dump(tmp / 'reporting' / 'questions' / 'data.json', data)
    (tmp / 'reporting' / 'QUESTIONS_INDEX.md').write_text(qi.render(sources, data), encoding='utf-8')
    return sources, data


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.sources, self.data = sample_root(self.tmp)
        self.text = qi.render(self.sources, self.data)

    def test_rendering_is_deterministic(self):
        self.assertEqual(self.text, qi.render(copy.deepcopy(self.sources), copy.deepcopy(self.data)))

    def test_each_id_links_to_its_source_row_at_the_pinned_revision(self):
        self.assertIn(f'[PL-D01](https://github.com/o/alpha/blob/{REF}/docs/gates.md#L5)', self.text)

    def test_a_pipe_in_a_cell_cannot_break_the_table(self):
        row = next(line for line in self.text.split('\n') if 'PL-D04' in line)
        self.assertIn('Pick a \\| b or c?', row)
        self.assertEqual(len(qi.split_row(row)), 8)

    def test_long_cells_are_shortened_with_an_ellipsis_but_the_data_keeps_the_text(self):
        self.assertTrue(qi.cell('word ' * 80).endswith('…'))
        self.assertEqual(qi.cell(''), '—')

    def test_unindexed_lines_are_listed_so_nothing_is_dropped(self):
        self.assertIn('## Not indexed', self.text)
        self.assertIn('docs/gates.md:14', self.text)

    def test_the_sources_table_counts_open_and_closed_rows_per_project(self):
        row = next(line for line in self.text.split('\n') if line.startswith('| Alpha |'))
        self.assertEqual([c.strip() for c in qi.split_row(row)][-2:], ['3', '1'])

    def test_the_index_does_not_claim_to_cover_every_project(self):
        self.assertNotIn('all projects', self.text.split('\n')[0])
        self.assertIn('Only the projects in the Sources table are covered', self.text)


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.sources, self.data = sample_root(self.tmp)

    def rewrite(self, data=None, sources=None, index=True):
        data = self.data if data is None else data
        sources = self.sources if sources is None else sources
        qi.dump(self.tmp / 'reporting' / 'questions' / 'data.json', data)
        qi.dump(self.tmp / 'reporting' / 'questions' / 'sources.json', sources)
        if index:
            (self.tmp / 'reporting' / 'QUESTIONS_INDEX.md').write_text(qi.render(sources, data), encoding='utf-8')

    def problems(self):
        return qi.check(self.tmp)

    def test_a_fresh_index_passes(self):
        self.assertEqual(self.problems(), [])

    def test_a_stale_rendered_index_fails(self):
        (self.tmp / 'reporting' / 'QUESTIONS_INDEX.md').write_text('hand edited\n', encoding='utf-8')
        self.assertTrue(any('stale' in p for p in self.problems()))

    def test_data_that_changed_without_a_render_fails(self):
        data = copy.deepcopy(self.data)
        data['decisions'][0]['question'] = 'A different question?'
        self.rewrite(data, index=False)
        self.assertTrue(any('stale' in p for p in self.problems()))

    def test_a_duplicate_id_fails(self):
        data = copy.deepcopy(self.data)
        data['decisions'].append(dict(data['decisions'][0]))
        self.rewrite(data)
        self.assertTrue(any('duplicate ID' in p for p in self.problems()))

    def test_an_unregistered_project_fails(self):
        data = copy.deepcopy(self.data)
        data['decisions'][0]['project'] = 'Ghost'
        self.rewrite(data, index=False)
        self.assertTrue(any('not in the registry' in p for p in self.problems()))

    def test_an_empty_question_or_markup_in_it_fails(self):
        for bad in ('', 'A **bold** question?'):
            data = copy.deepcopy(self.data)
            data['decisions'][0]['question'] = bad
            self.rewrite(data)
            self.assertTrue(any('Question is empty or carries markup' in p for p in self.problems()), bad)

    def test_a_decision_with_no_recommended_answer_fails_instead_of_showing_a_dash(self):
        data = copy.deepcopy(self.data)
        data['decisions'][0]['recommended'] = ''
        self.rewrite(data)
        self.assertTrue(any('no recommended answer was read' in p for p in self.problems()))

    def test_a_closed_state_is_not_an_open_decision(self):
        data = copy.deepcopy(self.data)
        data['decisions'][0]['state'] = 'Resolved'
        self.rewrite(data)
        self.assertTrue(any('not an open decision' in p for p in self.problems()))

    def test_a_ref_that_is_not_a_commit_sha_fails(self):
        sources = copy.deepcopy(self.sources)
        sources['projects'][0]['ref'] = 'main'
        self.rewrite(sources=sources)
        self.assertTrue(any('40-character commit SHA' in p for p in self.problems()))

    def test_a_source_file_that_is_not_registered_fails(self):
        data = copy.deepcopy(self.data)
        data['decisions'][0]['file'] = 'docs/other.md'
        self.rewrite(data)
        self.assertTrue(any('not a registered source' in p for p in self.problems()))

    def test_a_project_with_no_decisions_fails_so_a_parser_break_is_loud(self):
        self.rewrite(data={'decisions': [], 'unindexed': [], 'closed': {'Alpha': 0}})
        self.assertTrue(any('no decisions parsed' in p for p in self.problems()))

    def test_a_markdown_link_in_a_decision_fails(self):
        for field in ('question', 'recommended', 'blocks', 'depends_on', 'state'):
            data = copy.deepcopy(self.data)
            data['decisions'][0][field] = 'see [the plan](../plans/P.md)' if field != 'question' else 'Use [the plan](../p.md)?'
            self.rewrite(data)
            self.assertTrue(any(f'{field} carries a markdown link' in p for p in self.problems()), field)

    def test_a_markdown_link_in_an_unindexed_entry_fails(self):
        data = copy.deepcopy(self.data)
        data['unindexed'][0]['text'] = 'see [the plan](../plans/P.md)'
        self.rewrite(data)
        self.assertTrue(any('carries a markdown link' in p for p in self.problems()))

    def test_an_unindexed_entry_that_points_at_no_registered_source_fails(self):
        data = copy.deepcopy(self.data)
        data['unindexed'][0]['file'] = 'docs/elsewhere.md'
        self.rewrite(data)
        self.assertTrue(any('points at no registered source' in p for p in self.problems()))

    def test_the_closed_counts_must_cover_every_registered_project_with_a_non_negative_integer(self):
        for bad in (None, {}, {'Alpha': -1}, {'Alpha': True}, {'Alpha': 1.5}, {'Alpha': 1, 'Ghost': 0}, [1]):
            data = copy.deepcopy(self.data)
            if bad is None:
                del data['closed']
            else:
                data['closed'] = bad
            self.rewrite(data, index=False)
            self.assertTrue(any('data.closed' in p for p in self.problems()), bad)

    def test_unreadable_data_is_a_problem_not_a_crash(self):
        (self.tmp / 'reporting' / 'questions' / 'data.json').write_text('{not json', encoding='utf-8')
        self.assertTrue(any('cannot read' in p for p in self.problems()))

    def test_data_that_is_not_an_object_is_a_problem_not_a_crash(self):
        (self.tmp / 'reporting' / 'questions' / 'data.json').write_text('[1, 2]', encoding='utf-8')
        self.assertTrue(any('must each be a JSON object' in p for p in self.problems()))


class RenderIndexTests(unittest.TestCase):
    """`--render` is the recovery command for a stale index, so it must not crash on the data that made it stale."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.sources, self.data = sample_root(self.tmp)
        self.index = self.tmp / 'reporting' / 'QUESTIONS_INDEX.md'

    def test_it_repairs_a_stale_index(self):
        self.index.write_text('stale\n', encoding='utf-8')
        self.assertEqual(qi.render_index(self.tmp), [])
        self.assertEqual(qi.check(self.tmp), [])

    def test_it_refuses_data_for_a_project_that_left_the_registry_and_writes_nothing(self):
        data = copy.deepcopy(self.data)
        data['decisions'][0]['project'] = 'Ghost'
        data['unindexed'][0]['project'] = 'Ghost'
        qi.dump(self.tmp / 'reporting' / 'questions' / 'data.json', data)
        self.index.write_text('keep me\n', encoding='utf-8')
        problems = qi.render_index(self.tmp)
        self.assertTrue(any('not in the registry' in p for p in problems))
        self.assertEqual(self.index.read_text(encoding='utf-8'), 'keep me\n')

    def test_it_reports_unreadable_data(self):
        (self.tmp / 'reporting' / 'questions' / 'data.json').write_text('{not json', encoding='utf-8')
        self.assertTrue(any('cannot read' in p for p in qi.render_index(self.tmp)))


def run_main(argv, root):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = qi.main(argv, root)
    return code, out.getvalue()


class MainTests(Offline):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        sample_root(self.tmp)

    def test_check_exits_zero_when_fresh_and_one_when_stale(self):
        self.assertEqual(run_main(['--check'], self.tmp)[0], 0)
        (self.tmp / 'reporting' / 'QUESTIONS_INDEX.md').write_text('x\n', encoding='utf-8')
        code, out = run_main(['--check'], self.tmp)
        self.assertEqual(code, 1)
        self.assertIn('FAIL:', out)

    def test_render_exits_zero_and_repairs_a_stale_index(self):
        (self.tmp / 'reporting' / 'QUESTIONS_INDEX.md').write_text('x\n', encoding='utf-8')
        self.assertEqual(run_main(['--render'], self.tmp)[0], 0)
        self.assertEqual(run_main(['--check'], self.tmp)[0], 0)

    def test_render_refuses_data_it_cannot_render_with_a_failure_exit_and_a_message(self):
        path = self.tmp / 'reporting' / 'questions' / 'data.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        data['decisions'][0]['project'] = 'Ghost'
        qi.dump(path, data)
        code, out = run_main(['--render'], self.tmp)
        self.assertEqual(code, 1)
        self.assertIn('nothing was rendered', out)

    def test_no_arguments_prints_the_usage_and_exits_two(self):
        code, out = run_main([], self.tmp)
        self.assertEqual(code, 2)
        self.assertIn('--refresh', out)

    def test_a_malformed_local_argument_is_a_message_and_a_failure_not_a_traceback_or_a_network_read(self):
        self.patched(fetch_text=mock.Mock(side_effect=AssertionError('read a source')))
        for argv in (['--refresh', '--local'], ['--refresh', '--local', 'Alpha'], ['--refresh', '--local', 'Ghost=/tmp'], ['--refresh', '--local', f'Alpha={self.tmp}']):
            code, out = run_main(argv, self.tmp)
            self.assertEqual(code, 1, argv)
            self.assertIn('FAIL: --local', out)

    def test_refresh_through_main_prints_the_counts(self):
        self.patched(fetch_text=lambda repo, path, ref, local: TABLE)
        code, out = run_main(['--refresh'], self.tmp)
        self.assertEqual(code, 0)
        self.assertIn('refreshed: 3 open decisions, 1 closed rows left out, 2 not indexed', out)


class LocalArgumentTests(unittest.TestCase):
    def setUp(self):
        self.clone = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.clone)
        (self.clone / '.git').mkdir()

    def test_a_valid_argument_names_a_registered_project_and_a_clone(self):
        self.assertEqual(qi.parse_local(['--refresh', '--local', f'Alpha={self.clone}'], {'Alpha'}), {'Alpha': self.clone})

    def test_the_argument_can_be_repeated(self):
        argv = ['--local', f'Alpha={self.clone}', '--local', f'Beta={self.clone}']
        self.assertEqual(set(qi.parse_local(argv, {'Alpha', 'Beta'})), {'Alpha', 'Beta'})

    def test_every_malformed_value_is_refused_with_a_message(self):
        cases = {
            'a missing value': (['--refresh', '--local'], 'needs a value'),
            'no equals sign': (['--local', 'Alpha'], 'expects'),
            'an empty path': (['--local', 'Alpha='], 'expects'),
            'an empty name': (['--local', f'={self.clone}'], 'expects'),
            'a flag where the value belongs': (['--local', '--advance'], 'expects'),
            'an unregistered project': (['--local', f'Ghost={self.clone}'], 'not in the registry'),
            'a directory that is not a clone': (['--local', f'Alpha={self.clone / "nowhere"}'], 'not a git clone'),
        }
        for name, (argv, message) in cases.items():
            with self.assertRaises(ValueError, msg=name) as caught:
                qi.parse_local(argv, {'Alpha'})
            self.assertIn(message, str(caught.exception), name)


class FetchTests(Offline):
    def test_the_online_read_asks_for_the_raw_file_so_a_large_file_is_not_returned_empty(self):
        calls = []
        self.patched(gh=lambda *args: calls.append(args) or 'the file\n')
        self.assertEqual(qi.fetch_text('o/r', 'docs/g.md', REF, None), 'the file\n')
        self.assertEqual(calls, [('-H', 'Accept: application/vnd.github.raw+json', f'repos/o/r/contents/docs/g.md?ref={REF}')])

    def test_an_empty_online_answer_is_an_error_not_an_empty_file(self):
        self.patched(gh=lambda *args: '  \n')
        with self.assertRaises(RuntimeError):
            qi.fetch_text('o/r', 'docs/g.md', REF, None)


class LocalCloneTests(unittest.TestCase):
    """A real throwaway repository: the file is read from the commit, never from the working tree."""

    def git(self, *args):
        subprocess.run(['git', '-C', str(self.repo), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'commit.gpgsign=false', *args],
                       check=True, capture_output=True, text=True)

    def head(self):
        return subprocess.run(['git', '-C', str(self.repo), 'rev-parse', 'HEAD'], check=True, capture_output=True, text=True).stdout.strip()

    def setUp(self):
        self.repo = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.repo)
        self.git('init', '-q')
        (self.repo / 'docs').mkdir()
        gates = self.repo / 'docs' / 'g.md'
        gates.write_text('committed one — §\n', encoding='utf-8')
        self.git('add', '.')
        self.git('commit', '-q', '--no-verify', '-m', 'one')
        self.first = self.head()
        gates.write_text('committed two\n', encoding='utf-8')
        self.git('commit', '-q', '--no-verify', '-am', 'two')
        self.second = self.head()
        gates.write_text('uncommitted edit\n', encoding='utf-8')

    def test_the_file_is_read_at_the_requested_commit_and_not_from_the_dirty_working_tree(self):
        self.assertEqual(qi.fetch_text('o/r', 'docs/g.md', self.first, self.repo), 'committed one — §\n')
        self.assertEqual(qi.fetch_text('o/r', 'docs/g.md', self.second, self.repo), 'committed two\n')

    def test_the_latest_revision_of_a_clone_is_its_head_commit(self):
        self.assertEqual(qi.latest_ref('o/r', self.repo), self.second)

    def test_the_clone_can_say_whether_it_holds_a_revision(self):
        self.assertTrue(qi.has_revision(self.repo, self.first))
        self.assertFalse(qi.has_revision(self.repo, 'f' * 40))

    def test_a_missing_file_is_an_error(self):
        with self.assertRaises(RuntimeError):
            qi.fetch_text('o/r', 'docs/missing.md', self.second, self.repo)


class RefreshTests(Offline):
    """The network and the clone are replaced, so these run offline and read nothing outside a temporary directory."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        sample_root(self.tmp, decisions=[], unindexed=[], closed={'Alpha': 0})

    def sources_ref(self):
        return json.loads((self.tmp / 'reporting' / 'questions' / 'sources.json').read_text())['projects'][0]['ref']

    def test_refresh_reads_the_sources_and_leaves_a_fresh_index(self):
        self.patched(fetch_text=lambda repo, path, ref, local: TABLE)
        data = qi.refresh(self.tmp)
        self.assertEqual(sorted(d['id'] for d in data['decisions']), ['PL-D01', 'PL-D02', 'PL-D04'])
        self.assertEqual(qi.check(self.tmp), [])

    def test_refresh_counts_the_closed_rows_it_leaves_out(self):
        self.patched(fetch_text=lambda repo, path, ref, local: TABLE)
        data = qi.refresh(self.tmp)
        self.assertEqual(data['closed'], {'Alpha': 1})
        self.assertFalse(any('closed' in d for d in data['decisions']))

    def test_refresh_keeps_the_lines_it_could_not_read_with_their_project_and_file(self):
        self.patched(fetch_text=lambda repo, path, ref, local: TABLE)
        data = qi.refresh(self.tmp)
        self.assertEqual([(u['project'], u['file'], u['line']) for u in data['unindexed']],
                         [('Alpha', 'docs/gates.md', 10), ('Alpha', 'docs/gates.md', 14)])
        self.assertIn('docs/gates.md:14', (self.tmp / 'reporting' / 'QUESTIONS_INDEX.md').read_text(encoding='utf-8'))

    def test_without_advance_the_pinned_ref_is_used_and_kept(self):
        seen = []
        self.patched(fetch_text=lambda repo, path, ref, local: seen.append(ref) or TABLE)
        qi.refresh(self.tmp)
        self.assertEqual(seen, [REF])
        self.assertEqual(self.sources_ref(), REF)

    def test_advance_moves_the_pinned_ref_and_reads_at_the_new_one(self):
        seen = []
        self.patched(fetch_text=lambda repo, path, ref, local: seen.append(ref) or TABLE, latest_ref=lambda repo, local: 'b' * 40)
        qi.refresh(self.tmp, advance=True)
        self.assertEqual(seen, ['b' * 40])
        self.assertEqual(self.sources_ref(), 'b' * 40)

    def test_a_local_clone_that_lacks_the_pinned_revision_is_refused(self):
        self.patched(fetch_text=lambda repo, path, ref, local: TABLE, has_revision=lambda local, ref: False)
        with self.assertRaises(RuntimeError) as caught:
            qi.refresh(self.tmp, advance=False, local={'Alpha': self.tmp})
        self.assertIn('not in', str(caught.exception))

    def test_a_local_clone_that_holds_the_pinned_revision_is_read_from_the_clone_wherever_its_head_is(self):
        where = []
        self.patched(fetch_text=lambda repo, path, ref, local: where.append(local) or TABLE, has_revision=lambda local, ref: True,
                     latest_ref=mock.Mock(side_effect=AssertionError('the head must not be consulted without --advance')))
        qi.refresh(self.tmp, advance=False, local={'Alpha': self.tmp})
        self.assertEqual(where, [self.tmp])

    def test_a_refresh_that_would_write_an_invalid_index_writes_nothing(self):
        names = ('QUESTIONS_INDEX.md', 'questions/data.json', 'questions/sources.json')
        before = {name: (self.tmp / 'reporting' / name).read_bytes() for name in names}
        self.patched(fetch_text=lambda repo, path, ref, local: '# no tables here\n')   # the source changed shape: no decision parses
        with self.assertRaises(RuntimeError) as caught:
            qi.refresh(self.tmp)
        self.assertIn('nothing was written', str(caught.exception))
        self.assertEqual(before, {name: (self.tmp / 'reporting' / name).read_bytes() for name in names})


# ── the two-tier rule, third shape: a question and one to three suggested words, and the section Reasoning for <ID> ────────

LINE = "**Question:** Keep the repository private for now? **Suggested:** Keep private"
OPTION_DEFAULTS = {
    "What it is": "Do this thing now.",
    "Unlocks": "The next step becomes possible.",
    "Blocks": "A later rewrite.",
    "Risks": "Low, and easy to undo.",
    "Effort": "About an hour (estimate).",
    "Money": "None — no new service.",
    "Incompatible with": "None — it stands alone.",
    "Needs first": "None — it can start now.",
}


def option(letter, name, edits=None, suggested=False):
    """One option block; an edit of None leaves that line out."""
    lines = {**OPTION_DEFAULTS, **(edits or {})}
    return f"#### Option {letter}: {name}" + (" (Suggested)" if suggested else "") + "\n\n" + "\n".join(f"- **{label}:** {text}" for label, text in lines.items() if text is not None) + "\n\n"


def full_section(gate="G-1", names=("Keep private", "Go public"), suggested=0, edits=None, context="Why this is asked now."):
    letters = "ABCDEF"[:len(names)]
    head = f"### Reasoning for {gate}\n\n- **Context:** {context}\n- **Prerequisites:** None — nothing else is needed first.\n\n"
    columns = " | ".join(letter + (" (Suggested)" if i == suggested else "") for i, letter in enumerate(letters))
    matrix = (f"#### Trade-offs\n\n| Axis | {columns} |\n|{'---|' * (len(letters) + 1)}\n| Cost | {' | '.join('Low' for _ in letters)} |\n"
              f"| Speed | {' | '.join('Fast' for _ in letters)} |\n\n")
    tail = ("- **Downstream impact:**\n  - **Changes:** One file changes.\n  - **Unblocks:** The release can go ahead.\n"
            "- **Cost of deferring:** Nothing blocks while it waits.\n- **Worst case:** The wrong choice costs an afternoon to undo.\n")
    return head + "".join(option(letter, name, (edits or {}).get(letter), i == suggested) for i, (letter, name) in enumerate(zip(letters, names))) + matrix + tail


def gate_doc(line=LINE, section=None, gate="G-1", default="Keep it private"):
    body = full_section(gate) if section is None else section
    return (f"# Proposal\n\n| ID | Decision | Source | Default if unanswered | State |\n|---|---|---|---|---|\n"
            f"| {gate} | {line} | P-1 | {default} | open |\n\n{body}")


def tiers_of(doc):
    return {d["id"]: (d["simple"], d["reasoning"]) for d in qi.parse_tables(doc)[0]}


class SimpleLineTests(unittest.TestCase):
    """Tier 1: one plain question and one to three suggested words, nothing else."""

    def check(self, line):
        return qi.simple_check(line)

    def test_a_good_line_is_ok_and_its_suggested_words_are_read(self):
        self.assertEqual(self.check(LINE), ("ok", "Keep private"))
        self.assertEqual(self.check(LINE + "."), ("ok", "Keep private"))
        self.assertEqual(self.check(LINE + "  ")[0], "ok")

    def test_one_to_three_words_in_any_of_the_owners_shapes(self):
        for words in ("Yes", "No", "Option B", "Force-push", "Keep private", "90-day re-check", "Keep it private", "Later"):
            self.assertEqual(self.check(f"**Question:** Ship it now? **Suggested:** {words}"), ("ok", words), words)

    def test_the_suggested_words_are_a_name_not_a_sentence(self):
        for bad in ("Keep it all private", "", "Yes, because", "Yes; later", "Yes?", "Yes: now", "`Yes`", "[Yes](x.md)", "**Yes**", "Yes **Suggested:** No", "P-12", "notes.md", "Yes https://x.invalid", "www.example.org"):
            status = self.check(f"**Question:** Ship it now? **Suggested:** {bad}")[0]
            self.assertTrue(status.startswith("invalid: "), repr(bad))

    def test_nothing_comes_before_the_question(self):
        for before in ("An explanation first.", "**Pet character** — name and look", "Gate G-1:", "Long jargon P-067 README.md context."):
            status = self.check(before + " " + LINE)[0]
            self.assertTrue(status.startswith("invalid: "), before)
            self.assertIn("text before the question", status, before)
        self.assertEqual(self.check("<!-- a note -->  " + LINE)[0], "ok", "a comment is not text")
        self.assertEqual(self.check("\n  " + LINE + "\n")[0], "ok", "space around the line is not text")

    def test_the_question_cannot_hold_the_markers_that_make_the_line(self):
        status = self.check("**Question:** Is **Suggested:** a bad label? **Suggested:** Yes")[0]
        self.assertIn("holds a `**Suggested:**` or `**Question:**` marker", status)
        self.assertIn("marker", self.check("**Question:** Is **Question:** a bad label? **Suggested:** Yes")[0])

    def test_quotes_and_a_full_stop_around_the_suggested_words_are_not_part_of_them(self):
        for written in ('"Yes"', '"Yes."', '“Yes”', '"Yes".', ' "Yes" ', "Yes."):
            self.assertEqual(self.check(f"**Question:** Ship it now? **Suggested:** {written}"), ("ok", "Yes"), written)
        self.assertEqual(self.check('**Question:** Ship it now? **Suggested:** "Keep private"'), ("ok", "Keep private"))
        self.assertEqual(self.check("**Question:** Ship it now? **Suggested:** Don't export"), ("ok", "Don't export"))

    def test_nothing_else_belongs_on_the_line(self):
        for bad in (LINE + " Reasoning: [below](#reasoning-for-g-1)", LINE + " and then some more", "**Question:** Ship it now? A (Recommended): yes. B: no.",
                    "**Question:** Ship it now? (yes / no) **Suggested:** Yes", "**Question:** Ship it now?", "**Suggested:** Yes", "No question here"):
            self.assertTrue(self.check(bad)[0].startswith("invalid: "), bad[:70])
        self.assertIn("no `**Suggested:**` line", self.check("**Question:** Ship it now? (yes / no)")[0])
        self.assertEqual(self.check("No question here")[0], "invalid: it has no question")

    def test_one_question_mark_a_capital_and_at_most_25_words(self):
        self.assertIn("more than one question mark", self.check("**Question:** Is it? Really? **Suggested:** Yes")[0])
        self.assertIn("start with a capital", self.check("**Question:** ship it now? **Suggested:** Yes")[0])
        self.assertEqual(self.check("**Question:** iPhone support first? **Suggested:** Yes")[0], "ok")
        words25 = (" ".join(["word"] * 24) + " end?").capitalize()
        self.assertEqual(self.check(f"**Question:** {words25} **Suggested:** Yes")[0], "ok")
        words26 = (" ".join(["word"] * 25) + " end?").capitalize()
        self.assertIn("26 words, the limit is 25", self.check(f"**Question:** {words26} **Suggested:** Yes")[0])

    def test_plain_words_no_identifiers_files_code_or_links_in_the_question(self):
        for bad, why in (("Ship P-067 now?", "identifier"), ("Ship OSS-D04 now?", "identifier"), ("Ship CT-D01 now?", "identifier"), ("Edit README.md now?", "file"),
                         ("Run `make` now?", "code span"), ("Open [the plan](docs/p.md) now?", "link"), ("See https://example.invalid now?", "link"), ("Pick a | b now?", "table pipe")):
            self.assertIn(why, self.check(f"**Question:** {bad} **Suggested:** Yes")[0], bad)
        for fine in ("Move to GPT-5 now?", "Switch the export to UTF-8?", "Apply for the H-1B route?", "Certify against ISO-27001?", "Run it on Node.js?", "iPhone support first?", "eBay first?"):
            self.assertEqual(self.check(f"**Question:** {fine} **Suggested:** Yes")[0], "ok", fine)

    def test_a_leftover_placeholder_is_refused(self):
        self.assertIn("placeholder", self.check("**Question:** [[the question]]? **Suggested:** Yes")[0])
        self.assertIn("placeholder", self.check("**Question:** Ship it now? **Suggested:** [[one to three words]]")[0])

    def test_an_html_comment_hides_nothing_and_adds_nothing(self):
        self.assertEqual(self.check("**Question:** Ship it now? <!-- **Suggested:** No --> **Suggested:** Yes"), ("ok", "Yes"))
        self.assertEqual(self.check(LINE + " <!-- more words here -->")[0], "ok")

    def test_the_status_names_every_problem_it_found(self):
        status = self.check("**Question:** ship P-1? **Suggested:** Yes, because it is")[0]
        for part in ("start with a capital", "identifier", "words, it must be one to 3", "plain words"):
            self.assertIn(part, status)


class SectionTests(unittest.TestCase):
    """Tier 2: the section Reasoning for <ID>, in full."""

    def status(self, section=None, line=LINE, default="Keep it private"):
        return tiers_of(gate_doc(line, section, default=default))["G-1"]

    def test_a_complete_gate_is_ok_on_both_tiers(self):
        self.assertEqual(self.status(), ("ok", "ok"))
        three = full_section("G-1", names=("Keep private", "Go public", "Wait a month"), suggested=2)
        self.assertEqual(self.status(three, LINE.replace("Keep private", "Wait a month")), ("ok", "ok"))
        four = full_section("G-1", names=("Keep private", "Go public", "Wait", "Ask"), suggested=3)
        self.assertEqual(self.status(four, LINE.replace("Keep private", "Ask")), ("ok", "ok"))

    def test_the_suggested_words_name_one_option_by_letter_or_by_name(self):
        for words in ("Keep private", "keep private", "Keep private.", "Option A", "option a"):
            self.assertEqual(self.status(line=LINE.replace("Keep private", words, 1) if False else f"**Question:** Keep it? **Suggested:** {words}"), ("ok", "ok"), words)
        second = full_section("G-1", suggested=1)
        for words in ("Go public", "Option B"):
            self.assertEqual(self.status(second, f"**Question:** Keep it? **Suggested:** {words}"), ("ok", "ok"), words)
        for words in ("Keep it", "Option C", "Yes", "B", "Both"):
            self.assertIn("must name exactly one option", self.status(line=f"**Question:** Keep it? **Suggested:** {words}")[1], words)
        clash = full_section("G-1", names=("Option B", "Go public"))
        self.assertIn("must name exactly one option", self.status(clash, "**Question:** Keep it? **Suggested:** Option B")[1])
        twin = full_section("G-1", names=("Same", "Same"))
        self.assertIn("must name exactly one option", self.status(twin, "**Question:** Keep it? **Suggested:** Same")[1])

    def test_only_the_suggested_option_carries_the_mark_in_its_heading_and_its_column(self):
        unmarked = full_section().replace(" (Suggested)", "")
        self.assertIn("only the suggested option's heading carries (Suggested)", self.status(unmarked)[1])
        both = full_section().replace("#### Option B: Go public", "#### Option B: Go public (Suggested)")
        self.assertIn("Option B's is wrong", self.status(both)[1])
        wrong = full_section(suggested=1)
        self.assertIn("Option A's is wrong", self.status(wrong)[1])
        header = full_section().replace("| Axis | A (Suggested) | B |", "| Axis | A | B |")
        self.assertIn("only the suggested option's Trade-offs column", self.status(header)[1])
        header = full_section().replace("| Axis | A (Suggested) | B |", "| Axis | A (Suggested) | B (Suggested) |")
        self.assertIn("only the suggested option's Trade-offs column", self.status(header)[1])
        header = full_section().replace("| Axis | A (Suggested) | B |", "| Axis | A | B (Suggested) |")
        self.assertIn("only the suggested option's Trade-offs column", self.status(header)[1])

    def test_options_run_from_a_without_gaps_two_to_four_each_with_a_short_name(self):
        gap = full_section().replace("#### Option B: Go public", "#### Option C: Go public")
        self.assertIn("must run from A without gaps", self.status(gap)[1])
        self.assertIn("must run from A without gaps", self.status(full_section(names=("Keep private",)))[1])
        five = full_section(names=("One", "Two", "Three", "Four", "Five"))
        self.assertIn("must run from A without gaps", self.status(five, "**Question:** Keep it? **Suggested:** One")[1])
        self.assertIn("name is not one to three words", self.status(full_section(names=("Keep the repository private for now", "Go public")), "**Question:** Keep it? **Suggested:** Option A")[1])
        self.assertIn("name is not one to three words", self.status(full_section(names=("Keep the repo private", "Go public")), "**Question:** Keep it? **Suggested:** Option A")[1])
        self.assertEqual(self.status(full_section(names=("Keep the repo", "Go public")), "**Question:** Keep it? **Suggested:** Option A"), ("ok", "ok"))
        no_colon = full_section().replace("#### Option A: Keep private", "#### Option A Keep private")
        self.assertIn("must run from A without gaps", self.status(no_colon)[1])

    def test_context_and_prerequisites_are_required_in_order(self):
        for label in ("Context", "Prerequisites"):
            section = "\n".join(line for line in full_section().split("\n") if not line.startswith(f"- **{label}:**"))
            self.assertIn(f"{label} is missing", self.status(section)[1], label)
        swapped = full_section().replace("- **Context:** Why this is asked now.\n- **Prerequisites:** None — nothing else is needed first.", "- **Prerequisites:** None — nothing else is needed first.\n- **Context:** Why this is asked now.")
        self.assertIn("out of order", self.status(swapped)[1])

    def test_every_option_line_is_required_and_named_when_missing(self):
        for label in qi.OPTION_LINES:
            section = full_section(edits={"B": {label: None}})
            self.assertIn(f"Option B: {label} is missing", self.status(section)[1], label)
        swapped = full_section().replace("- **Unlocks:** The next step becomes possible.\n- **Blocks:** A later rewrite.", "- **Blocks:** A later rewrite.\n- **Unlocks:** The next step becomes possible.", 1)
        self.assertIn("Option A: Blocks is missing or out of order", self.status(swapped)[1])

    def test_every_option_line_must_hold_an_answer_not_a_placeholder_word(self):
        for label in qi.OPTION_LINES:
            for thin in ("", "None", "n/a", "TBD", "Nothing", "Unknown", "None — ok", "Unknown — x", "[[what it is]]"):
                self.assertNotEqual(self.status(full_section(edits={"A": {label: thin}}))[1], "ok", (label, thin))
            for fine in ("None — no spend at all.", "Unknown — needs a vendor quote.", "About two days of work (estimate)."):
                self.assertEqual(self.status(full_section(edits={"A": {label: fine}}))[1], "ok", (label, fine))
        for phrase in ("See above.", "see below", "Same as above", "same as Option A.", "To be decided", "To be determined.", "Not applicable"):
            self.assertIn("too thin", self.status(full_section(edits={"B": {"Risks": phrase}}))[1], phrase)

    def test_none_and_unknown_are_answers_only_with_a_reason(self):
        self.assertIn("without a reason", self.status(full_section(edits={"A": {"Money": "None"}}))[1])
        self.assertIn("without a reason", self.status(full_section(edits={"A": {"Money": "Unknown"}}))[1])
        self.assertEqual(self.status(full_section(edits={"A": {"Money": "None of the listed services is needed."}}))[1], "ok")
        for separator in ("—", "-", ":", ","):
            self.assertEqual(self.status(full_section(edits={"A": {"Money": f"Unknown {separator} a quote would settle it."}}))[1], "ok", separator)

    def test_a_single_figure_is_an_answer_only_for_money_and_effort(self):
        for label in ("Money", "Effort"):
            for figure in ("$0.", "$40/month", "3", "3.5"):
                self.assertEqual(self.status(full_section(edits={"A": {label: figure}}))[1], "ok", (label, figure))
        for label in ("What it is", "Unlocks", "Blocks", "Risks", "Incompatible with", "Needs first"):
            for figure in ("0", "2", "3.5"):
                self.assertIn("too thin", self.status(full_section(edits={"A": {label: figure}}))[1], (label, figure))

    def test_a_wrapped_line_counts_as_one_answer(self):
        wrapped = full_section().replace("- **Risks:** Low, and easy to undo.", "- **Risks:** Low,\n  and easy to undo.")
        self.assertEqual(self.status(wrapped)[1], "ok")
        only_continuation = full_section().replace("- **Risks:** Low, and easy to undo.", "- **Risks:**\n  Low, and easy to undo.")
        self.assertEqual(self.status(only_continuation)[1], "ok")

    def test_the_trade_offs_table_is_required_with_a_column_per_option(self):
        self.assertIn("Trade-offs sub-heading is missing", self.status(full_section().replace("#### Trade-offs", "#### Comparison"))[1])
        no_table = full_section().replace("| Axis | A (Suggested) | B |\n|---|---|---|\n| Cost | Low | Low |\n| Speed | Fast | Fast |\n", "Option A is cheaper.\n")
        self.assertIn("Trade-offs has no table", self.status(no_table)[1])
        self.assertIn("columns (A, C) do not match the options (A, B)", self.status(full_section().replace("| Axis | A (Suggested) | B |", "| Axis | A (Suggested) | C |"))[1])
        self.assertIn("at least two axes", self.status(full_section().replace("| Speed | Fast | Fast |\n", ""))[1])
        self.assertIn("every cell filled", self.status(full_section().replace("| Speed | Fast | Fast |", "| Speed | Fast |  |"))[1])
        self.assertIn("every cell filled", self.status(full_section().replace("| Speed | Fast | Fast |", "| Speed | Fast |"))[1])
        dashes = full_section().replace("| Cost | Low | Low |", "| Cost | — | — |").replace("| Speed | Fast | Fast |", "| Speed | — | — |")
        self.assertIn("every cell filled", self.status(dashes)[1])

    def test_downstream_impact_needs_changes_and_unblocks(self):
        for label in ("Changes", "Unblocks", "Cost of deferring", "Worst case"):
            section = "\n".join(line for line in full_section().split("\n") if f"**{label}:**" not in line)
            self.assertIn(f"{label} is missing", self.status(section)[1], label)
        out_of_order = full_section().replace("- **Cost of deferring:** Nothing blocks while it waits.\n- **Worst case:** The wrong choice costs an afternoon to undo.",
                                              "- **Worst case:** The wrong choice costs an afternoon to undo.\n- **Cost of deferring:** Nothing blocks while it waits.")
        self.assertIn("Worst case is missing or out of order", self.status(out_of_order)[1])
        self.assertIn("Changes says None without a reason", self.status(full_section().replace("**Changes:** One file changes.", "**Changes:** None"))[1])

    def test_the_first_versions_four_parts_are_an_older_shape(self):
        v1 = "### Reasoning for G-1\n\n- **Context:** why now\n- **Trade-offs:** A is fast, B is safe\n- **Downstream impact:** one file changes\n- **Cost of deferring:** nothing blocks\n"
        self.assertEqual(self.status(v1), ("ok", "legacy"))
        self.assertEqual(self.status(v1.replace("- **Cost of deferring:** nothing blocks\n", ""))[1].split(":")[0], "incomplete")

    def test_a_section_is_missing_unresolved_or_ignored_in_comments_and_fences(self):
        self.assertEqual(self.status(section="no section here\n")[1], "missing")
        self.assertEqual(self.status(section=full_section("G-9"))[1], "missing")
        self.assertEqual(self.status(section="<!--\n" + full_section() + "-->\n")[1], "missing")
        fenced = "```markdown\n" + full_section() + "```\n"
        self.assertEqual(self.status(section=fenced)[1], "missing")
        self.assertEqual(self.status(section=fenced + "\n" + full_section())[1], "ok")
        self.assertIn("Option B: Money", self.status(full_section(edits={"B": {"Money": "<!-- None — hidden text here -->"}}))[1])

    def test_two_gates_cannot_share_one_section_even_when_their_anchors_collide(self):
        doc = ("| ID | Decision | Source | Default if unanswered | State |\n|---|---|---|---|---|\n"
               f"| D-12 | {LINE} | P | A | open |\n| D-1.2 | {LINE} | P | A | open |\n\n" + full_section("D-12"))
        found = {d["id"]: d["reasoning"] for d in qi.parse_tables(doc)[0]}
        self.assertEqual(found, {"D-12": "ok", "D-1.2": "unresolved"})
        first = ("| ID | Decision | Source | Default if unanswered | State |\n|---|---|---|---|---|\n"
                 f"| D-12 | {LINE} | P | A | open |\n| D-1.2 | {LINE} | P | A | open |\n\n" + full_section("D-1.2") + "\n" + full_section("D-12"))
        found = {d["id"]: d["reasoning"] for d in qi.parse_tables(first)[0]}
        self.assertEqual(found, {"D-12": "unresolved", "D-1.2": "ok"}, "GitHub gives the second heading the anchor -1")

    def test_a_section_ends_at_the_next_heading_of_the_same_or_higher_level_but_keeps_its_sub_headings(self):
        two = gate_doc() + "\n" + full_section("G-2")
        self.assertEqual(tiers_of(two)["G-1"][1], "ok")
        borrowed = gate_doc(section=full_section().replace("#### Trade-offs", "### Reasoning for G-2\n\n#### Trade-offs"))
        self.assertIn("Trade-offs", tiers_of(borrowed)["G-1"][1])

    def test_a_comment_line_in_a_code_fence_inside_an_option_does_not_split_it(self):
        with_fence = full_section().replace("- **Unlocks:** The next step becomes possible.\n", "- **Unlocks:** The next step becomes possible.\n\n```sh\n# a comment, not a heading\nmake\n```\n\n", 1)
        self.assertEqual(self.status(with_fence)[1], "ok")
        fenced_line = full_section(edits={"B": {"Money": None}}).replace("- **Incompatible with:** None — it stands alone.\n", "```\n- **Money:** None — fenced text here\n```\n- **Incompatible with:** None — it stands alone.\n", 2)
        self.assertIn("Money is missing", self.status(fenced_line)[1])

    def test_a_heading_that_only_starts_like_an_option_is_not_an_option(self):
        notes = full_section().replace("#### Trade-offs", "#### Option A/B notes\n\nSome notes for the reader.\n\n#### Trade-offs")
        self.assertEqual(self.status(notes)[1], "ok")

    def test_a_leftover_placeholder_anywhere_in_the_section_is_refused(self):
        self.assertIn("placeholder", self.status(full_section().replace("- **Context:** Why this is asked now.", "- **Context:** [[why now]]"))[1])
        self.assertIn("placeholder", self.status(full_section(edits={"B": {"Risks": "[[...]]"}}))[1])

    def test_a_long_list_of_problems_is_shortened_but_counted(self):
        section = full_section()
        for gone in ("- **Context:** Why this is asked now.\n", "- **Prerequisites:** None — nothing else is needed first.\n",
                     "- **Cost of deferring:** Nothing blocks while it waits.\n", "- **Worst case:** The wrong choice costs an afternoon to undo.\n"):
            section = section.replace(gone, "")
        status = self.status(section)[1]
        self.assertTrue(status.startswith("incomplete: "))
        self.assertEqual(status.count(";"), 3)
        self.assertTrue(status.endswith("and 1 more"))

    def test_the_context_names_the_author_when_the_row_records_no_default(self):
        for default in ("None — needs you", "None stated", "none", "None. The model was decided earlier.", "None, ask the owner", "", "—", "n/a", "TBD", "unknown"):
            self.assertIn("Context must say", self.status(default=default)[1], repr(default))
            author = full_section(context="The source records no recommendation, so the suggestion is the author's.")
            self.assertEqual(self.status(author, default=default), ("ok", "ok"), repr(default))
        for default in ("Keep it as it is", "Nothing is approved", "Nonetheless keep it", "None of the above, keep it", "None needed", "A shared pet"):
            self.assertEqual(self.status(default=default), ("ok", "ok"), default)

    def test_the_author_word_must_be_a_word_not_the_start_of_authorization(self):
        for context in ("Nothing needs authorization.", "The authorities have not said.", "An authored draft exists."):
            self.assertIn("Context must say", self.status(full_section(context=context), default="None — needs you")[1], context)
        for context in ("The suggestion is the author's.", "The author suggests this.", "The source has no recommendation; the Author's view is below.", "The authors suggest this."):
            self.assertEqual(self.status(full_section(context=context), default="None — needs you"), ("ok", "ok"), context)

    def test_a_row_default_that_names_another_option_than_the_suggested_words_is_refused(self):
        for default in ("Go public", "go public.", "B", "Option B", "option b", "B — go public", "Go public: yes", "B (Recommended): yes", '"Go public"', "**B** — keep it open", "B - go public", "Go public - yes"):
            status = self.status(default=default)[1]
            self.assertTrue(status.startswith("incomplete: "), default)
            self.assertIn("the row's default says", status, default)
            self.assertIn("which names Option B, but the suggested words name Option A", status, default)
        for default in ("Keep private", "keep private.", "A", "Option A", "option a", "A — keep it", "Keep private: yes", "A (Recommended): yes", '"Keep private"', "**A** — keep it open", "Keep private — until the audit", "A - keep", "Keep private - until the audit"):
            self.assertEqual(self.status(default=default), ("ok", "ok"), default)

    def test_a_row_default_that_names_no_option_is_free_text_and_left_alone(self):
        for default in ("Keep it private", "Nothing is approved", "A shared pet", "Alternatively keep it", "Banana", "Go publicly later", "Keep privately", "Yes-ish"):
            self.assertEqual(self.status(default=default), ("ok", "ok"), default)

    def test_the_default_check_follows_the_option_names_the_section_really_has(self):
        yes_no = full_section(names=("Yes", "No"))
        yes_line = "**Question:** Ship it now? **Suggested:** Yes"
        self.assertEqual(self.status(yes_no, yes_line, default="Yes — ship it"), ("ok", "ok"))
        self.assertEqual(self.status(yes_no, yes_line, default="A"), ("ok", "ok"))
        for default in ("No", "B", "No — wait", "Option B: no"):
            self.assertIn("names Option B, but the suggested words name Option A", self.status(yes_no, yes_line, default=default)[1], default)
        by_letter = "**Question:** Ship it now? **Suggested:** Option B"
        three = full_section(names=("Keep private", "Go public", "Wait a month"), suggested=1)
        self.assertEqual(self.status(three, by_letter, default="Go public"), ("ok", "ok"))
        self.assertIn("names Option C, but the suggested words name Option B", self.status(three, by_letter, default="Wait a month")[1])
        self.assertEqual(self.status(three, by_letter, default="Wait for it"), ("ok", "ok"), "free text is left alone")

    def test_the_helpers_read_quotes_markup_and_case_the_same_way_on_their_own(self):
        options = [("A", "Keep private"), ("B", "Go public")]
        for written in ('"Keep private"', "“keep private.”", " Option A ", "option a."):
            self.assertEqual(qi.named_options(written, options), ["A"], written)
        for written in ("**B** — go public", '"Go public"', "OPTION B: yes", "go public - yes", "[B](x) (Recommended)"):
            self.assertEqual(qi.default_letters(written, options), ["B"], written)
        for written in ("Banana", "A shared pet", "", "Go publicly", "Keep privately", "Option", "A+"):
            self.assertEqual(qi.default_letters(written, options), [], written)

    def test_a_default_that_says_none_is_not_an_option_even_when_an_option_is_named_none(self):
        names = ("None", "Rewrite")
        line = "**Question:** Rewrite it now? **Suggested:** Rewrite"
        author = full_section(names=names, suggested=1, context="The source records no recommendation, so the suggestion is the author's.")
        self.assertEqual(self.status(author, line, default="None — needs you"), ("ok", "ok"))
        self.assertEqual(self.status(author, line, default=""), ("ok", "ok"))
        recorded = full_section(names=names, suggested=1)
        self.assertIn("names Option A, but the suggested words name Option B", self.status(recorded, line, default="Option A — leave it")[1])

    def test_a_default_applied_column_records_a_default_like_the_default_column(self):
        def reasoning(default, section):
            doc = f"| ID | Decision | Source | Default applied | State |\n|---|---|---|---|---|\n| G-1 | {LINE} | P-1 | {default} | open |\n\n" + section
            return qi.parse_tables(doc)[0][0]["reasoning"]
        self.assertEqual(reasoning("Keep private", full_section()), "ok", "a recorded default needs no author note")
        self.assertIn("names Option B, but the suggested words name Option A", reasoning("Go public", full_section()))

    def test_a_default_that_records_no_recommendation_is_not_compared(self):
        for default in ("None — needs you", "", "—", "n/a"):
            author = full_section(context="The source records no recommendation, so the suggestion is the author's.")
            self.assertEqual(self.status(author, default=default), ("ok", "ok"), repr(default))

    def test_an_option_heading_with_the_mark_before_the_colon_is_named_as_such(self):
        wrong = full_section().replace("#### Option A: Keep private (Suggested)", "#### Option A (Suggested): Keep private")
        status = self.status(wrong)[1]
        self.assertIn("must be written `Option A: name`, with (Suggested) after the name", status)
        dashed = full_section().replace("#### Option B: Go public", "#### Option B - Go public")
        self.assertIn("must be written `Option A: name`", self.status(dashed)[1])
        for heading in ("Option notes", "Options considered", "Option A/B notes", "Option analysis"):
            self.assertEqual(self.status(full_section().replace("#### Trade-offs", f"#### {heading}\n\nA word.\n\n#### Trade-offs")), ("ok", "ok"), heading)

    def test_a_suggestion_on_an_invalid_line_is_not_held_against_the_section(self):
        status = self.status(line="**Question:** ship P-1 now? **Suggested:** Banana")
        self.assertEqual(status[0].split(":")[0], "invalid")
        self.assertEqual(status[1], "ok")

    def test_an_invalid_simple_tier_leaves_the_section_to_agree_with_itself(self):
        status = self.status(line="**Question:** Keep it? (yes / no) **Suggested:** Keep private")
        self.assertEqual(status[0].split(":")[0], "invalid")
        self.assertEqual(status[1], "ok")
        unmarked = full_section().replace(" (Suggested)", "")
        self.assertIn("exactly one option heading must carry (Suggested)", self.status(unmarked, "**Question:** Keep it? (yes / no) **Suggested:** x")[1])


class TwoTierIndexTests(unittest.TestCase):
    """The baseline, the data checks and the rendering for both tiers."""

    def data(self, **docs):
        doc = "# Proposal\n\n| ID | Decision | Source | Default if unanswered | State |\n|---|---|---|---|---|\n"
        for gate, (line, section) in docs.items():
            doc += f"| {gate} | {line} | P-1 | Keep it private | open |\n"
        doc += "\n" + "\n".join(section for _, (_, section) in docs.items())
        found, _ = qi.parse_tables(doc)
        sources = {'projects': [{'project': 'Alpha', 'repo': 'o/alpha', 'visibility': 'private', 'ref': REF, 'files': ['docs/gates.md']}]}
        return sources, {'decisions': [{'project': 'Alpha', 'file': 'docs/gates.md', **d} for d in found], 'unindexed': [], 'closed': {'Alpha': 0}}

    def mixed(self):
        return self.data(**{
            "G-1": (LINE, full_section("G-1")),
            "G-2": (LINE, "### Reasoning for G-2\n\n- **Context:** why now\n"),
            "G-3": ("**Question:** Keep it? (yes / no)", full_section("G-3")),
            "G-4": ("**Question:** Which one?", ""),
            "G-5": ("**Question:** Ship P-1 now? **Suggested:** Yes", full_section("G-5", names=("Yes", "No"))),
        })

    def test_without_a_baseline_the_rule_is_not_enforced(self):
        self.assertEqual(qi.structure_problems(*self.mixed()), [])

    def test_a_gate_missing_either_tier_is_a_problem_unless_it_is_in_the_baseline(self):
        text = "\n".join(qi.structure_problems(*self.mixed(), baseline={"Alpha/G-4"}))
        self.assertIn("Alpha/G-2: not in the two-tier shape (reasoning incomplete:", text)
        self.assertIn("Alpha/G-3: not in the two-tier shape (simple line invalid:", text)
        self.assertIn("Alpha/G-5: not in the two-tier shape (simple line invalid:", text)
        self.assertNotIn("Alpha/G-4", text)
        self.assertNotIn("Alpha/G-1", text)
        self.assertIn("**Suggested:** <one to three words>", text)
        self.assertIn("templates/DECISION_GATE.md", text)

    def test_the_older_four_part_shape_is_not_enough_for_a_gate_outside_the_baseline(self):
        sources, data = self.data(**{"G-1": (LINE, "### Reasoning for G-1\n\n- **Context:** a plain one\n- **Trade-offs:** b is safe\n- **Downstream impact:** c changes\n- **Cost of deferring:** d waits\n")})
        self.assertEqual(data["decisions"][0]["reasoning"], "legacy")
        self.assertTrue(any("reasoning legacy" in p for p in qi.structure_problems(sources, data, baseline=set())))
        self.assertEqual(qi.structure_problems(sources, data, baseline={"Alpha/G-1"}), [])

    def test_a_baseline_entry_that_is_now_complete_must_be_removed(self):
        problems = qi.structure_problems(*self.mixed(), baseline={"Alpha/G-1", "Alpha/G-2", "Alpha/G-3", "Alpha/G-4", "Alpha/G-5"})
        self.assertEqual([p for p in problems if "remove it from" in p],
                         ["Alpha/G-1: it is now in the two-tier shape, so remove it from reporting/questions/reasoning_baseline.json (the baseline only shrinks)"])

    def test_data_without_the_simple_status_or_with_an_unknown_one_is_refused(self):
        sources, data = self.mixed()
        del data["decisions"][0]["simple"]
        self.assertTrue(any("simple-line status None is not recognised; run --refresh" in p for p in qi.structure_problems(sources, data)))
        sources, data = self.mixed()
        data["decisions"][0]["simple"] = "fine"
        self.assertTrue(any("is not recognised" in p for p in qi.structure_problems(sources, data)))
        sources, data = self.mixed()
        data["decisions"][0]["reasoning"] = "external"
        self.assertTrue(any("reasoning status 'external' is not recognised" in p for p in qi.structure_problems(sources, data)))
        sources, data = self.mixed()
        data["decisions"][0]["reasoning"] = "incomplete: something specific"
        self.assertEqual([p for p in qi.structure_problems(sources, data) if "not recognised" in p], [])

    def test_the_answer_is_data_without_markup_or_links(self):
        sources, data = self.mixed()
        self.assertEqual(data["decisions"][0]["answer"], "Suggested: Keep private")
        self.assertEqual(data["decisions"][2]["answer"], "")
        self.assertEqual(data["decisions"][4]["answer"], "", "a suggestion that fails its rules is not shown as an answer")
        data["decisions"][0]["answer"] = "Suggested: [x](y)"
        self.assertTrue(any("answer carries a markdown link" in p for p in qi.structure_problems(sources, data)))

    def test_the_recommendation_column_keeps_a_recorded_default_and_a_suggestion_never_poses_as_one(self):
        def recommended_for(default, with_column=True):
            header = "| ID | Decision | Source | Default if unanswered | State |\n|---|---|---|---|---|\n" if with_column else "| ID | Decision | Source | State |\n|---|---|---|---|\n"
            row = f"| G-1 | {LINE} | P-1 | {default} | open |\n" if with_column else f"| G-1 | {LINE} | P-1 | open |\n"
            return qi.parse_tables(header + row + "\n" + full_section(context="The source records no recommendation, so the suggestion is the author's."))[0][0]["recommended"]
        self.assertEqual(recommended_for("Keep it private"), "Keep it private")
        self.assertEqual(recommended_for("", with_column=False), "None recorded; the author suggests: Keep private")
        for nothing in ("", "—", "–", "-", "n/a", "N/A", "TBD", "unknown", "Unknown.", "..."):
            self.assertEqual(recommended_for(nothing), "None recorded; the author suggests: Keep private", repr(nothing))
        for says_none in ("None", "None — needs you", "none", "None stated", "None. The model was decided earlier.", "None, ask the owner", "None: needs the owner"):
            self.assertEqual(recommended_for(says_none), "None recorded; the author suggests: Keep private", repr(says_none))
        for recorded in ("Keep it private", "Nothing is approved", "Nonetheless keep it", "A shared pet", "Go publicly later"):
            self.assertEqual(recommended_for(recorded), recorded, "a recorded default is shown as the source wrote it")

    def test_a_table_with_no_recommendation_column_is_a_row_with_no_recommendation(self):
        header, row = "| ID | Decision | Source | State |\n|---|---|---|---|\n", f"| G-1 | {LINE} | P-1 | open |\n\n"
        plain_context = qi.parse_tables(header + row + full_section())[0][0]
        self.assertIn("Context must say", plain_context["reasoning"])
        author = qi.parse_tables(header + row + full_section(context="The source records no recommendation, so the suggestion is the author's."))[0][0]
        self.assertEqual((author["simple"], author["reasoning"]), ("ok", "ok"))
        self.assertEqual(author["recommended"], "None recorded; the author suggests: Keep private")
        self.assertEqual(author["answer"], "Suggested: Keep private")

    def test_a_default_applied_column_is_checked_like_the_default_column(self):
        doc = (f"| ID | Decision | Source | Default applied | State |\n|---|---|---|---|---|\n| G-1 | {LINE} | P-1 | None | open |\n\n" + full_section())
        self.assertIn("Context must say", qi.parse_tables(doc)[0][0]["reasoning"])

    def test_the_index_shows_the_question_and_the_suggestion_a_reasoning_link_and_which_tier_is_missing(self):
        text = qi.render(*self.mixed())
        self.assertIn("| State | Two tiers | Reasoning |", text)
        self.assertIn("1 are in the two-tier shape and 4 are not yet.", text)
        rows = {line.split("]")[0].lstrip("| ["): line for line in text.split("\n") if line.startswith("| [G-")}
        self.assertIn("Keep the repository private for now? Suggested: Keep private", rows["G-1"])
        self.assertTrue(rows["G-1"].endswith("| yes | [section](https://github.com/o/alpha/blob/" + REF + "/docs/gates.md#reasoning-for-g-1) |"))
        self.assertTrue(rows["G-2"].endswith("| no (reasoning) | [section](https://github.com/o/alpha/blob/" + REF + "/docs/gates.md#reasoning-for-g-2) |"))
        self.assertTrue(rows["G-3"].endswith("| no (simple line) | [section](https://github.com/o/alpha/blob/" + REF + "/docs/gates.md#reasoning-for-g-3) |"))
        self.assertTrue(rows["G-4"].endswith("| no (both) | — |"))
        self.assertNotIn("Suggested:", rows["G-3"])
        self.assertNotIn("Suggested:", rows["G-5"])

    def test_the_legend_describes_the_third_shape(self):
        text = qi.render(*self.mixed())
        for phrase in ("one to three words, nothing else", "headed `Reasoning for <ID>`", "eight lines for every option", "the worst case", "may only shrink", "links that section"):
            self.assertIn(phrase, text)
        for gone in ("(Recommended)", "(Suggested) when", "pointer"):
            self.assertNotIn(gone, text)

    def test_check_enforces_through_the_baseline_file(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        sources, data = self.mixed()
        (tmp / 'reporting' / 'questions').mkdir(parents=True)
        qi.dump(tmp / 'reporting' / 'questions' / 'sources.json', sources)
        qi.dump(tmp / 'reporting' / 'questions' / 'data.json', data)
        (tmp / 'reporting' / 'QUESTIONS_INDEX.md').write_text(qi.render(sources, data), encoding='utf-8')
        self.assertEqual(qi.check(tmp), [])
        qi.dump(qi.baseline_path(tmp), {'legacy_missing': ['Alpha/G-4']})
        self.assertTrue(any('Alpha/G-2' in p for p in qi.check(tmp)))


class RefreshBaselineTests(Offline):
    """A refresh shrinks the baseline on its own, and only when the whole refresh succeeds."""

    DOC = ("| ID | Decision | Source | Default if unanswered | State |\n|---|---|---|---|---|\n"
           f"| G-1 | {LINE} | P-1 | Keep it private | open |\n"
           f"| G-2 | **Question:** Which one? | P-1 | Keep it private | open |\n\n" + full_section("G-1"))

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        sample_root(self.tmp, decisions=[], unindexed=[], closed={'Alpha': 0})
        self.patched(fetch_text=lambda repo, path, ref, local: self.doc)
        self.doc = self.DOC

    def baseline(self):
        return json.loads(qi.baseline_path(self.tmp).read_text(encoding='utf-8'))['legacy_missing']

    def test_a_gate_that_is_now_complete_and_a_gate_that_is_gone_leave_the_baseline_on_their_own(self):
        qi.dump(qi.baseline_path(self.tmp), {'note': 'n', 'legacy_missing': ['Alpha/G-1', 'Alpha/G-2', 'Alpha/G-GONE']})
        qi.refresh(self.tmp)
        self.assertEqual(self.baseline(), ['Alpha/G-2'])
        self.assertEqual(qi.check(self.tmp), [])

    def test_a_refresh_that_fails_leaves_the_baseline_as_it_was(self):
        qi.dump(qi.baseline_path(self.tmp), {'note': 'n', 'legacy_missing': ['Alpha/G-1', 'Alpha/G-GONE']})
        before = qi.baseline_path(self.tmp).read_bytes()
        names = ('QUESTIONS_INDEX.md', 'questions/data.json')
        written = {name: (self.tmp / 'reporting' / name).read_bytes() for name in names}
        with self.assertRaises(RuntimeError) as caught:
            qi.refresh(self.tmp)   # G-2 is incomplete and not in the baseline
        self.assertIn('Alpha/G-2: not in the two-tier shape', str(caught.exception))
        self.assertEqual(qi.baseline_path(self.tmp).read_bytes(), before)
        self.assertEqual(written, {name: (self.tmp / 'reporting' / name).read_bytes() for name in names})

    def test_without_a_baseline_file_a_refresh_writes_none(self):
        self.assertFalse(qi.baseline_path(self.tmp).exists())
        qi.refresh(self.tmp)
        self.assertFalse(qi.baseline_path(self.tmp).exists())


class ReasoningTests(unittest.TestCase):
    """Anchors and the baseline file."""

    def test_a_heading_slug_matches_the_anchor_github_makes(self):
        self.assertEqual(qi.slug('Reasoning for AW-D09'), 'reasoning-for-aw-d09')
        self.assertEqual(qi.slug('Trade-offs & `code`!'), 'trade-offs--code')

    def test_an_id_with_an_underscore_resolves_like_github_anchors_it(self):
        doc = gate_doc(gate="G_7", section=full_section("G_7"))
        self.assertEqual(tiers_of(doc)["G_7"], ("ok", "ok"))

    def test_a_baseline_entry_for_a_gate_that_is_not_open_is_stale(self):
        sources, data = TwoTierIndexTests().data(**{"G-1": (LINE, full_section("G-1"))})
        problems = qi.structure_problems(sources, data, baseline={'Alpha/G-99'})
        self.assertEqual([p for p in problems if 'matches no open gate' in p], ['baseline entry Alpha/G-99 matches no open gate; delete it from reporting/questions/reasoning_baseline.json'])

    def test_writing_the_baseline_keeps_its_note_and_sorts_the_keys(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        (tmp / 'reporting' / 'questions').mkdir(parents=True)
        qi.dump(qi.baseline_path(tmp), {'note': 'keep me', 'legacy_missing': ['B/2', 'A/1']})
        qi.write_baseline(tmp, {'B/2', 'A/3'})
        saved = json.loads(qi.baseline_path(tmp).read_text(encoding='utf-8'))
        self.assertEqual(saved, {'note': 'keep me', 'legacy_missing': ['A/3', 'B/2']})


# The 54 gates written before the rule (2026-11-13). The committed baseline must stay a subset of them.
FROZEN_BASELINE = frozenset([
    "Example Creator/CT-A02",
    "Example Creator/CT-A03",
    "Example Creator/CT-A04",
    "Example Creator/CT-A05",
    "Example Creator/CT-D01",
    "Example Creator/CT-D02",
    "Example Creator/CT-D03",
    "Example Creator/CT-D04",
    "Example Creator/CT-D05",
    "Example Creator/CT-D06",
    "Example Creator/CT-D07",
    "Example Creator/CT-D08",
    "Example Creator/CT-D10",
    "Example Creator/CT-D11",
    "Example Creator/CT-D12",
    "Example Creator/CT-D13",
    "Example Creator/CT-D14",
    "Example Creator/CT-D15",
    "Example Creator/CT-D16",
    "Example Creator/CT-D17",
    "Example Creator/CT-D18",
    "Example Creator/CT-D19",
    "Example Creator/PL-D01",
    "Example Creator/PL-D02",
    "Example Creator/PL-D05",
    "Example Creator/PL-D06",
    "Example Creator/PL-D07",
    "Example Creator/PL-D09",
    "Example Creator/PL-D10",
    "Example Creator/PL-D11",
    "Example Creator/PL-D12",
    "Example Creator/PL-D13",
    "Example Creator/PL-D14",
    "Example Creator/PL-D15",
    "Example Creator/PL-D16",
    "Example Creator/PL-D17",
    "Example Creator/ST-D01",
    "Example Creator/ST-D02",
    "Example Creator/ST-D03",
    "Example Creator/ST-D04",
    "Example Creator/ST-D05",
    "Example Creator/ST-D06",
    "Example Creator/ST-D07",
    "Example Creator/ST-D08",
    "Example Creator/ST-D09",
    "Example Creator/ST-D10",
    "Example Creator/ST-D11",
    "Example Creator/ST-D12",
    "Example Creator/ST-D13",
    "Example Creator/ST-D14",
    "Example Creator/ST-D15",
    "Example Creator/ST-D16",
    "Example Creator/ST-D17",
    "Example Creator/ST-D18"
])


class CommittedIndexTests(unittest.TestCase):
    def test_the_committed_registry_data_and_index_agree(self):
        self.assertEqual(qi.check(REPO), [])

    def test_the_committed_baseline_exists_and_may_only_shrink(self):
        baseline = qi.load_baseline(REPO)
        self.assertIsNotNone(baseline, 'without the baseline file the two-tier rule is unenforced')
        self.assertLessEqual(baseline, FROZEN_BASELINE, 'the baseline may only shrink: give the gate the two-tier shape instead of adding an entry')

    def test_the_committed_index_says_it_is_generated(self):
        self.assertIn('Do not edit by hand', (REPO / 'reporting' / 'QUESTIONS_INDEX.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
