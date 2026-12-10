from pathlib import Path
import unittest
from standup import select_project

PROJECTS = [{'name':'AlphaProject','source':'/work/alpha','target':'/worktrees/alpha'},
            {'name':'Beta','source':'/work/beta','target':'/worktrees/beta'}]


class ProjectSelectionTests(unittest.TestCase):
    def test_owner_named_project_is_case_and_separator_tolerant(self):
        self.assertEqual(select_project(PROJECTS,'alpha-project')['name'],'AlphaProject')

    def test_prepared_worktree_resolves_to_its_existing_coordinator(self):
        self.assertEqual(select_project(PROJECTS,cwd='/worktrees/beta/docs')['name'],'Beta')

    def test_unknown_project_cannot_dispatch_into_an_unrelated_project(self):
        with self.assertRaises(ValueError):
            select_project(PROJECTS,'unknown')
        with self.assertRaises(ValueError):
            select_project(PROJECTS,cwd='/unrelated')


if __name__=='__main__':unittest.main()
