"""Request a standup or relay an owner answer to an installed T3 coordinator."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def select_project(projects, name=None, cwd=None):
    if name:
        key = ''.join(c for c in name.casefold() if c.isalnum())
        found = [p for p in projects if ''.join(c for c in p['name'].casefold() if c.isalnum()) == key]
    else:
        here = Path(cwd or Path.cwd()).resolve()
        found = [p for p in projects if any(here == Path(p[k]).resolve() or
                 Path(p[k]).resolve() in here.parents for k in ['source', 'target'])]
    if len(found) != 1:
        raise ValueError('Choose an installed project by name, or use --all.')
    return found[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', nargs='?')
    parser.add_argument('--all', action='store_true', help='One combined standup, at most three questions total')
    parser.add_argument('--message', help='Relay this exact owner message; delivery is queued')
    parser.add_argument('--request-only', action='store_true', help='Return the receipt without waiting')
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args()
    root = Path.home()/'.t3/agent-module'
    projects = json.loads((root/'installation.json').read_text())
    if args.list:
        for project in projects:
            print(project['name'])
        return 0
    if args.all and (args.project or args.message):
        parser.error('--all cannot be combined with a project or owner message')
    if args.all:
        selected = select_project(projects, 'ExampleApp')
        prompt = ('Portfolio standup. Read the installed project/coordinator manifest at '+str(root/'installation.json')+
            ' and the hourly receipt state at '+str(root/'hourly-state.json')+'. Read the actual coordinator threads; '
            'do not start new runs in them. Give one compact live portfolio standup with at most three simple '
            'steering questions TOTAL, qualifying every question by project and existing decision ID. '
            'Keep other unanswered questions pending. Distinguish unavailable state, pending/uncertain hourly '
            'deliveries and actual completed work. Do not implement tasks, edit files, merge or approve anything.')
    else:
        selected = select_project(projects, args.project)
        prompt = args.message or ('Read '+selected['guideAbsolute']+'. Standup. Pair up to three simple '
            'steering questions with current progress. Read '+str(root/'hourly-state.json')+
            ' for pending/uncertain hourly deliveries. Carry unanswered questions; do not approve them yourself.')
    command = [str(Path.home()/'.local/bin/t3'),'thread','send',selected['coordinatorThreadId'],prompt]
    if args.request_only:
        command += ['--json']
    else:
        command += ['--wait']
    return subprocess.run(command, check=False).returncode


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, OSError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
