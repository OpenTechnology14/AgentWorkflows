"""One index of the open owner decisions in the indexed projects, derived from each project's own gate tables.

Each project keeps its decisions in its own repository as table rows that carry a `**Question:**` line (the owner's
decision-question format). This script reads those tables at a pinned revision, keeps the open rows, and renders one
index. The sources stay the authority: nothing here is edited by hand, and a refresh re-reads them.

    python3 scripts/questions_index.py --check          # offline: registry, data and the rendered index agree
    python3 scripts/questions_index.py --render         # offline: re-render the index from the committed data
    python3 scripts/questions_index.py --refresh [--advance] [--local "Project=/path/to/clone"]
                                                        # re-read the sources: gh api, or a clone's git objects

`--refresh` reads each source at its pinned revision, so it also re-parses after a parser change. `--advance` moves the
pin to the source's latest commit: the default-branch tip through gh, or HEAD of the clone with `--local` (check out the
revision you mean to pin first). `--local` reads `git show <revision>:<file>`, never the working tree, so an uncommitted
edit cannot leak into an index that links to a commit.

A row is closed when the first word of its State is one of CLOSED (the sources write `open`, `blocked by …`,
`decided <date>`, `**Resolved** — …`; Example Creator's own guard treats resolved, decided, done and dropped as closed). Closed rows are left out but counted, so a changed vocabulary shows up as a changed count in the
Sources table rather than as rows that quietly vanish. Every Question line is accounted for as a decision, a closed row
or a "Not indexed" entry; none is dropped.

Every gate must carry both tiers of workflows/DECISIONS.md (AgentWorkflows library): a simple tier (`**Question:** <plain
question?> **Suggested:** <one to three words>` and nothing else) and, in the same document, a section headed exactly
`Reasoning for <ID>` (context, prerequisites, two to four options with eight lines each, a trade-offs table, downstream impact,
cost of deferring, worst case). The suggested words name one option, by `Option <letter>` or by its name. A gate that lacks either tier fails the check
unless reporting/questions/reasoning_baseline.json lists it as written before the rule; that list may only shrink. What a machine
cannot judge, whether a stranger could answer the line and whether the figures are honest, is the reviewer's check.

Files: reporting/questions/sources.json (the registry), reporting/questions/data.json (parsed rows),
reporting/QUESTIONS_INDEX.md (the rendered index). Standard library only.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CLOSED = {"resolved", "decided", "answered", "closed", "done", "dropped", "applied", "retired", "superseded", "withdrawn"}
RECOMMENDED = ("Default if unanswered", "Default", "Recommended", "If accepted as written", "Default applied")
NOTHING = {"n/a", "na", "tbd", "tba", "todo", "unknown"}  # a default cell that says nothing; a bare dash or an empty cell is nothing too
BLOCKS = ("Blocks", "Unblocks", "Unblocked")
SEPARATOR = re.compile(r"^\|[\s:|-]+\|\s*$")
ID_CELL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
QUESTION = re.compile(r"\*\*Question:\*\*\s*(.+)", re.S)
SHA = re.compile(r"^[0-9a-f]{40}$")
LINK = re.compile(r"!?\[([^\]\n]*)\]\((?:<[^>\n]*>|[^)\n]*)\)")
CELL_LIMIT = 150


def paths(root: Path) -> tuple[Path, Path, Path]:
    return root / "reporting" / "questions" / "sources.json", root / "reporting" / "questions" / "data.json", root / "reporting" / "QUESTIONS_INDEX.md"


# ── parsing ────────────────────────────────────────────────────────────────────────────────────────────────────────

def split_row(line: str) -> list[str]:
    cells = re.split(r"(?<!\\)\|", line.strip())
    if cells and cells[0].strip() == "":
        cells = cells[1:]
    if cells and cells[-1].strip() == "":
        cells = cells[:-1]
    return [c.strip().replace("\\|", "|") for c in cells]


def plain(text: str) -> str:
    """Cell text with its markup flattened. A link becomes its label: a relative link written for the source repository
    would be broken here, and the ID already links to the source row, where the full text and its links live."""
    return re.sub(r"\s+", " ", re.sub(r"\*\*|__", "", LINK.sub(r"\1", text))).strip()


def has_question(text: str) -> bool:
    """A `**Question:**` marker outside inline code, so a document that describes the format is not read as a decision."""
    return "**Question:**" in re.sub(r"`[^`\n]*`", "", text)


def question_of(cell: str) -> str:
    """The first sentence after `**Question:**` (up to its question mark), plus a trailing parenthetical of options."""
    match = QUESTION.search(cell)
    if not match:
        return ""
    text = plain(match.group(1))
    sentence = re.match(r"^(.*?\?)(\s*\([^()]*\))?", text)
    return plain(sentence.group(0)) if sentence else text


def first_sentence(text: str, limit: int = 110) -> str:
    text = plain(text)
    cut = re.split(r"(?<=[.!?])\s|\s—\s", text, maxsplit=1)[0]
    return cut if len(cut) <= limit else cut[: limit - 1].rstrip() + "…"


def state_is_closed(state: str) -> bool:
    word = re.split(r"[\s—:.,;(]", plain(state).lower(), maxsplit=1)[0]
    return word in CLOSED


# ── the two-tier rule (workflows/DECISIONS.md in the AgentWorkflows library, third shape) ─────────────────────────────
#
# Tier 1 is the gate's Question cell: `**Question:** <one plain question?> **Suggested:** <one to three words>` and nothing
# else. The suggested words name exactly one option of tier 2, by `Option <letter>` or by the option's name. Tier 2 is the
# section headed exactly `Reasoning for <ID>` in the same document, found by that title (the row carries no pointer): context,
# prerequisites, two to four options with eight lines each, a comparison table, downstream impact, cost of deferring and the
# worst case. A machine can check that every part exists and holds something; whether the question is clear to a stranger
# and the figures are honest is the reviewer's check.

V1_LABELS = ("Context", "Trade-offs", "Downstream impact", "Cost of deferring")  # the first version of the rule: an older shape
OPTION_LINES = ("What it is", "Unlocks", "Blocks", "Risks", "Effort", "Money", "Incompatible with", "Needs first")
QUESTION_WORDS = 25
SUGGESTED_WORDS = 3
GATE_LINE = re.compile(r"\*\*Question:\*\*\s*(?P<question>.*?\?)\s*\*\*Suggested:\*\*\s*(?P<suggested>.*)$", re.S)
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(?:```|~~~)")
BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s")
BULLET_LABEL = re.compile(r"^\s*(?:[-*+]\s+)?\*\*([^*\n]+?):\*\*[ \t]*(.*)$")
PLACEHOLDER = re.compile(r"\[\[[^\]\n]*\]\]")
OPTION_HEADING = re.compile(r"Option\s+([A-Z]):\s*(\S.*)$", re.I)  # "Option A/B notes" and "Option A" alone are not options
SUGGESTED_MARK = re.compile(r"\s*\(Suggested\)\s*$", re.I)
IDENTIFIER = re.compile(r"\b[A-Z][A-Z0-9]{0,7}-[A-Z]?\d+[A-Za-z]?\b")
NOT_AN_ID = {"GPT", "UTF", "ISO", "SHA", "AES", "RSA", "TLS", "SSL", "HTTP", "H", "MD", "COVID", "USB", "IPV", "DDR", "PCI", "MP"}  # GPT-5, UTF-8, H-1B, ISO-27001 are words
FILE_NAME = re.compile(r"\b[\w.-]+\.(?:md|py|json|ya?ml|toml|txt|html?|[jt]sx?|rs|sh|svelte|csv)\b", re.I)
NOT_A_FILE = {"node.js", "next.js", "vue.js", "nuxt.js", "three.js", "d3.js", "react.js", "express.js"}
COMMENT = re.compile(r"<!--.*?-->", re.S)
URL = re.compile(r"https?://|\bwww\.", re.I)
WORD = re.compile(r"[\w$%][\w$%.'/-]*")
BARE = {"see above", "see below", "same as above", "same as option a", "to be decided", "to be determined", "not applicable"}  # single words fail the two-word minimum
NO_DEFAULT = re.compile(r"none(?:\s*[—–:.,;-]|\s+stated\b|\s*$)", re.I)  # a default cell that says None: the row records no recommendation
STATUSES = ("ok", "legacy", "missing", "unresolved", "incomplete")
QUOTES = "\"“”"  # a suggested answer written in quotes names the same option as one written without
AUTHOR = re.compile(r"\bauthors?\b", re.I)  # "the author's suggestion" or "the authors suggest", not "authorization"
MARKERS = re.compile(r"\*\*(?:Question|Suggested):\*\*")
BAD_OPTION_HEADING = re.compile(r"Option\s+[A-Za-z]\s*[(\-–—]", re.I)  # `Option A (Suggested): name` and `Option A - name`: the mark and the colon are the wrong way round
DEFAULT_ENDS = r"(?=\s*$|\s*[—–:.,;(]|\s+-\s)"  # where an option's name or letter ends inside a row's default cell


def slug(heading: str) -> str:
    """GitHub's heading anchor: lower case, markup and punctuation dropped, spaces to hyphens."""
    text = re.sub(r"[`*]", "", heading.lower())
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", text).strip())


def strip_comments(text: str) -> str:
    """HTML comments render as nothing on GitHub, so they hold no part of a gate."""
    return COMMENT.sub("", text)


def first_identifier(text: str) -> str:
    return next((found.group(0) for found in IDENTIFIER.finditer(text) if found.group(0).split("-")[0] not in NOT_AN_ID), "")


def first_file(text: str) -> str:
    return next((found.group(0) for found in FILE_NAME.finditer(text) if found.group(0).lower() not in NOT_A_FILE), "")


def thin(text: str, figure_ok: bool = False) -> str:
    """Why a labelled line is not an answer, or an empty string when it has content. A line may say `None —` or `Unknown —`
    but must then give its reason or what would settle it, in at least two words; a bare none, n/a or tbd is not an answer.
    A single figure such as $0 is an answer only where a figure is what is asked for (money, effort)."""
    if PLACEHOLDER.search(text):
        return "still holds a template placeholder"
    flat = plain(text)
    lead = re.match(r"^(none|unknown)\b\s*[—–:,.-]*\s*(.*)$", flat, re.I | re.S)
    if lead:
        if len(WORD.findall(lead.group(2))) < 2:
            return f"says {lead.group(1)} without a reason of at least two words"
        return ""
    if flat.lower().strip(" .—–-:;") in BARE or (len(WORD.findall(flat)) < 2 and not (figure_ok and re.search(r"\d", flat))):
        return "is empty or too thin to be an answer"
    return ""


def clean_suggested(raw: str) -> str:
    """The suggested words as written, without the quotes around them, the full stop after them and the space either side."""
    return re.sub(rf"^[\s{QUOTES}]+|[\s{QUOTES}.]+$", "", raw)


def simple_check(cell: str) -> tuple[str, str]:
    """Tier 1 of a gate: ('ok' or 'invalid: why', the suggested words). The cell holds `**Question:** <question?> **Suggested:**
    <one to three words>` and nothing else: no label, no explanation, nothing before the question."""
    cell = strip_comments(cell).strip()
    found = GATE_LINE.search(cell)
    if not found:
        return ("invalid: it has no `**Suggested:**` line right after its question" if has_question(cell) else "invalid: it has no question"), ""
    question, suggested = found.group("question").strip(), clean_suggested(found.group("suggested"))
    problems: list[str] = []
    if found.start() > 0:
        problems.append("the cell has text before the question; the simple tier is the question and the suggested answer and nothing else, so that text belongs in the Context of the reasoning")
    if PLACEHOLDER.search(cell):
        problems.append("it still holds a template placeholder")
    if MARKERS.search(question):
        problems.append("the question holds a `**Suggested:**` or `**Question:**` marker")
    if "`" in question or "|" in question:
        problems.append("the question has a code span or a table pipe")
    if LINK.search(question) or URL.search(question):
        problems.append("the question has a link")
    flat = plain(question)
    if question.count("?") != 1:
        problems.append("the question has more than one question mark")
    if not (flat[:1].isupper() or re.match(r"[a-z]+[A-Z]", flat)):  # iPhone and eBay start with a capital word
        problems.append("the question does not start with a capital")
    if len(flat.split()) > QUESTION_WORDS:
        problems.append(f"the question is {len(flat.split())} words, the limit is {QUESTION_WORDS}")
    if first_identifier(flat):
        problems.append(f"the question names an identifier ({first_identifier(flat)}); write it in plain words")
    if first_file(flat):
        problems.append(f"the question names a file ({first_file(flat)}); write it in plain words")
    count = len(WORD.findall(suggested))
    if not 1 <= count <= SUGGESTED_WORDS:
        problems.append(f"the suggested answer is {count} words, it must be one to {SUGGESTED_WORDS}")
    if re.search(r"[?|`\[\],;:]|\*\*", suggested) or URL.search(suggested):
        problems.append("the suggested answer must be plain words: no commas, links, code or markup")
    if first_identifier(suggested) or first_file(suggested):
        problems.append("the suggested answer names an identifier or a file; write it in plain words")
    return ("ok" if not problems else "invalid: " + "; ".join(problems)), suggested


def headings_of(text: str) -> tuple[list[str], list[tuple[int, int, str]]]:
    """The lines of a document without its HTML comments, and its headings (line, level, text), none of them inside fenced code."""
    lines, fenced, headings = strip_comments(text).split("\n"), False, []
    for index, line in enumerate(lines):
        if FENCE.match(line):
            fenced = not fenced
        elif not fenced and HEADING.match(line):
            headings.append((index, len(HEADING.match(line).group(1)), HEADING.match(line).group(2)))
    return lines, headings


def section_lines(text: str, anchor: str, title: str | None = None) -> list[str] | None:
    """The body of the section whose heading has this anchor (and, when given, exactly this title, because two ids can make
    one anchor), up to the next heading of the same or a higher level. The first heading with the anchor decides, as on
    GitHub. A heading inside fenced code or an HTML comment is not a heading, so a document that shows an example does not
    borrow its sections."""
    lines, headings = headings_of(text)
    for n, (index, level, heading) in enumerate(headings):
        if slug(heading) != anchor:
            continue
        if title is not None and re.sub(r"[`*]", "", heading).strip().lower() != title.lower():
            return None  # the first heading with this anchor is another gate's, and GitHub sends the link there
        end = next((later for later, deeper, _ in headings[n + 1:] if deeper <= level), len(lines))
        return lines[index + 1:end]
    return None


def split_blocks(lines: list[str]) -> tuple[list[str], list[tuple[str, list[str]]]]:
    """A section body as its preamble and its sub-blocks [(heading text, lines)]; fenced code stays inside its block."""
    preamble: list[str] = []
    blocks: list[tuple[str, list[str]]] = []
    fenced = False
    for line in lines:
        if FENCE.match(line):
            fenced = not fenced
        heading = None if fenced else HEADING.match(line)
        if heading:
            blocks.append((heading.group(2), []))
        else:
            (blocks[-1][1] if blocks else preamble).append(line)
    return preamble, blocks


def labelled(lines: list[str]) -> list[tuple[str, str]]:
    """The `**Label:** text` parts of a block in order, each with its indented continuation lines joined on."""
    parts: list[list[str]] = []
    current: list[str] | None = None
    fenced = False
    for line in lines:
        if FENCE.match(line):
            fenced, current = not fenced, None
            continue
        if fenced:
            continue
        found = BULLET_LABEL.match(line)
        if found:
            current = [found.group(1).strip(), found.group(2).strip()]
            parts.append(current)
        elif current and line.strip() and line[0] in " \t" and not BULLET.match(line) and not line.lstrip().startswith("|"):
            current[1] = (current[1] + " " + line.strip()).strip()
        else:
            current = None
    return [(label, text) for label, text in parts]


def in_order(parts: list[tuple[str, str]], wanted: tuple[str, ...], need_text: tuple[str, ...] = (), where: str = "", figures: tuple[str, ...] = ()) -> list[str]:
    """Problems with the wanted labels: each must follow the one before it, and those in need_text must hold an answer."""
    problems, position = [], 0
    for label in wanted:
        at = next((i for i in range(position, len(parts)) if parts[i][0].lower() == label.lower()), None)
        if at is None:
            problems.append(f"{where}{label} is missing or out of order")
            continue
        position = at + 1
        if label in need_text:
            reason = thin(parts[at][1], label in figures)
            if reason:
                problems.append(f"{where}{label} {reason}")
    return problems


def read_table(lines: list[str]) -> tuple[list[str], list[list[str]]] | None:
    """The first table in the lines: its header cells and its body rows."""
    for i in range(len(lines) - 1):
        if lines[i].startswith("|") and SEPARATOR.match(lines[i + 1]):
            rows, j = [], i + 2
            while j < len(lines) and lines[j].startswith("|"):
                rows.append(split_row(lines[j]))
                j += 1
            return split_row(lines[i]), rows
    return None


def marked(text: str) -> bool:
    return bool(SUGGESTED_MARK.search(text.strip()))


def option_name(title: str) -> str:
    """The name in an option heading `Option A: Keep private (Suggested)`: the words after the colon, without the mark."""
    return SUGGESTED_MARK.sub("", OPTION_HEADING.match(title).group(2)).strip()


def named_options(suggested: str, options: list[tuple[str, str]]) -> list[str]:
    """The letters of the options the suggested words name: `Option <letter>`, or the option's exact name."""
    wanted = clean_suggested(suggested).lower()
    return sorted({letter for letter, name in options if wanted == f"option {letter}".lower() or wanted == name.lower()})


def default_letters(recorded: str, options: list[tuple[str, str]]) -> list[str]:
    """The letters of the options a row's default cell names at its start: `A`, `Option A` or the option's name, then the end of
    the cell or a dash, colon, comma, semicolon, full stop or bracket. Free text that names no option names none, and is left alone."""
    text = plain(recorded).strip().strip(QUOTES).strip().lower()
    found = {letter for letter, name in options
             if any(form and re.match(re.escape(form) + DEFAULT_ENDS, text) for form in (letter.lower(), f"option {letter}".lower(), name.lower()))}
    return sorted(found)


def section_problems(lines: list[str], suggested: str = "", author_required: bool = False, recorded: str = "") -> list[str]:
    """Everything the full reasoning lacks. `suggested` is the suggested answer of the gate's simple tier, which must name one
    option; without it (the simple tier is itself invalid) the section only has to agree with itself. `recorded` is the row's own
    default when it records one: if it names an option, it must be the option the suggested words name."""
    preamble, blocks = split_blocks(lines)
    context = labelled(preamble)
    problems = in_order(context, ("Context", "Prerequisites"), ("Context", "Prerequisites"))
    if author_required and not AUTHOR.search(next((text for label, text in context if label.lower() == "context"), "")):
        problems.append("Context must say that the source records no recommendation and the suggestion is the author's")
    options = [(m.group(1).upper(), title, body) for title, body in blocks for m in [OPTION_HEADING.match(title)] if m]
    problems += [f"the heading {plain(title)!r} must be written `Option A: name`, with (Suggested) after the name" for title, _ in blocks if BAD_OPTION_HEADING.match(title) and not OPTION_HEADING.match(title)]
    letters = [letter for letter, _, _ in options]
    if letters not in (list("AB"), list("ABC"), list("ABCD")):
        problems.append(f"the Option headings ({', '.join(letters) or 'none'}) must run from A without gaps, two to four of them, each written `Option A: name`")
    for letter, title, _ in options:
        if not 1 <= len(WORD.findall(plain(option_name(title)))) <= 3:
            problems.append(f"Option {letter}'s name is not one to three words")
    if suggested:
        named = named_options(suggested, [(letter, option_name(title)) for letter, title, _ in options])
        if len(named) != 1:
            problems.append(f"the suggested words {suggested!r} must name exactly one option, by 'Option <letter>' or by its name")
        elif recorded:
            said = default_letters(recorded, [(letter, option_name(title)) for letter, title, _ in options])
            if said and said != named:
                problems.append(f"the row's default says {plain(recorded)[:60]!r}, which names Option {', '.join(said)}, but the suggested words name Option {named[0]}")
    else:
        named = [letter for letter, title, _ in options if marked(title)]
        if len(named) != 1:
            problems.append("exactly one option heading must carry (Suggested)")
    for letter, title, body in options:
        if marked(title) != ([letter] == named):
            problems.append(f"only the suggested option's heading carries (Suggested); Option {letter}'s is wrong")
        problems += in_order(labelled(body), OPTION_LINES, OPTION_LINES, f"Option {letter}: ", figures=("Money", "Effort"))
    tail_at = next((i for i, (title, _) in enumerate(blocks) if slug(title).startswith("trade-offs")), None)
    if tail_at is None:
        problems.append("the Trade-offs sub-heading is missing")
        return problems
    tail = [line for _, body in blocks[tail_at:] for line in body]
    table = read_table(tail)
    if table is None:
        problems.append("Trade-offs has no table")
    else:
        header, rows = table
        columns = [m.group(1) if (m := re.match(r"([A-Z])\b", cell.strip())) else cell for cell in header[1:]]
        if columns != letters:
            problems.append(f"the Trade-offs columns ({', '.join(columns) or 'none'}) do not match the options ({', '.join(letters)})")
        elif [marked(cell) for cell in header[1:]] != [[letter] == named for letter in letters]:
            problems.append("only the suggested option's Trade-offs column carries (Suggested)")
        if len(rows) < 2 or any(len(row) != len(header) or not all(re.search(r"\w", plain(cell)) for cell in row) for row in rows):
            problems.append("Trade-offs needs at least two axes, every cell filled")
    problems += in_order(labelled(tail), ("Downstream impact", "Changes", "Unblocks", "Cost of deferring", "Worst case"), ("Changes", "Unblocks", "Cost of deferring", "Worst case"))
    return problems


def reasoning_status(text: str, gate: str, suggested: str = "", author_required: bool = False, recorded: str = "") -> str:
    """Tier 2 of a gate: the section headed exactly `Reasoning for <gate>` in this document. ok: it holds every part and the
    suggested words name one of its options. legacy: it has the first version's four parts and no options, an older shape
    accepted only for a gate the baseline lists. missing: no such section. unresolved: a heading with that anchor exists
    but is another gate's, so a link to it would open the wrong section. `incomplete: why` otherwise."""
    anchor = slug("Reasoning for " + gate)
    lines = section_lines(text, anchor, "Reasoning for " + gate)
    if lines is None:
        return "unresolved" if any(slug(heading) == anchor for _, _, heading in headings_of(text)[1]) else "missing"
    problems = section_problems(lines, suggested, author_required, recorded)
    if not problems:
        return "ok"
    if not any(OPTION_HEADING.match(title) for title, _ in split_blocks(lines)[1]) and not in_order(labelled(lines), V1_LABELS, V1_LABELS):
        return "legacy"
    shown = problems[:3] + ([f"and {len(problems) - 3} more"] if len(problems) > 3 else [])
    return "incomplete: " + "; ".join(shown)


def status_code(status: str) -> str:
    return str(status).split(":", 1)[0]


def complete(decision: dict) -> bool:
    """Both tiers are in the full shape."""
    return decision.get("simple") == "ok" and decision.get("reasoning") == "ok"


def baseline_path(root: Path) -> Path:
    return root / "reporting" / "questions" / "reasoning_baseline.json"


def load_baseline(root: Path) -> set[str] | None:
    """The gates written before the two-tier rule, as `Project/ID`. None (no file) leaves the rule unenforced, so a fixture
    without a baseline behaves as before; scripts/verify.py requires the file to exist in this repository."""
    path = baseline_path(root)
    if not path.exists():
        return None
    return set(json.loads(path.read_text(encoding="utf-8")).get("legacy_missing", []))


def write_baseline(root: Path, keys: set[str]) -> None:
    path = baseline_path(root)
    note = json.loads(path.read_text(encoding="utf-8")).get("note", "") if path.exists() else ""
    path.write_text(json.dumps({"note": note, "legacy_missing": sorted(keys)}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def parse_tables(text: str, closed_ok: bool = False) -> tuple[list[dict], list[dict]]:
    """Return (decisions, unindexed). A decision is a table row with an ID, a State and a `**Question:**` line. Closed rows
    are skipped, or kept and marked `closed` when closed_ok. Anything that carries a Question line but cannot be read as a
    decision is reported, never dropped."""
    lines = text.split("\n")
    decisions, unindexed = [], []
    header: list[str] | None = None
    claimed: set[int] = set()
    for number, line in enumerate(lines, start=1):
        if not line.startswith("|"):
            header = None
            continue
        if SEPARATOR.match(line):
            continue
        cells = split_row(line)
        if header is None:
            header = cells if ("ID" in cells and "State" in cells) else []
            continue
        if not header:
            continue
        if not has_question(line):
            continue
        if len(cells) != len(header):
            unindexed.append({"line": number, "reason": f"row has {len(cells)} cells, its table has {len(header)}", "text": plain(line)[:160]})
            claimed.add(number)
            continue
        row = dict(zip(header, cells))
        rid = re.sub(r"[`*]", "", row["ID"]).strip()
        question = question_of(next(c for c in cells if has_question(c)))
        if not ID_CELL.match(rid) or not question:
            unindexed.append({"line": number, "reason": "no usable ID or Question", "text": plain(line)[:160]})
            claimed.add(number)
            continue
        claimed.add(number)
        closed = state_is_closed(row["State"])
        if closed and not closed_ok:
            continue
        gate_cell = next(c for c in cells if has_question(c))
        simple, suggested = simple_check(gate_cell)
        column = next((row[k] for k in RECOMMENDED if k in row), None)  # None: the table has no recommendation column at all
        recommended = plain(column or "")
        bare = recommended.lower().strip(" .—–-:;")
        says_nothing = not bare or bare in NOTHING
        no_default = column is None or bool(NO_DEFAULT.match(recommended)) or says_nothing  # no column is no recorded recommendation either
        recorded = "" if no_default else recommended
        if simple == "ok" and no_default:
            # no recommendation column, or one that says None or records nothing: the line's own suggestion stands in, and says so
            recommended = f"None recorded; the author suggests: {suggested}"
        decision = {
            "id": rid,
            "question": question,
            "answer": f"Suggested: {suggested}" if simple == "ok" else "",
            "recommended": recommended,
            "blocks": plain(next((row[k] for k in BLOCKS if k in row), "")),
            "depends_on": plain(row.get("Source", "")),
            "state": first_sentence(row["State"]),
            "line": number,
            "simple": simple,
            "reasoning": reasoning_status(text, rid, suggested if simple == "ok" else "", no_default and simple == "ok", recorded),
        }
        if closed:
            decision["closed"] = True
        decisions.append(decision)
    for number, line in enumerate(lines, start=1):
        if has_question(line) and number not in claimed:
            unindexed.append({"line": number, "reason": "a Question line outside a table row with an ID", "text": plain(line)[:160]})
    return decisions, sorted(unindexed, key=lambda u: u["line"])


# ── rendering ──────────────────────────────────────────────────────────────────────────────────────────────────────

def cell(text: str, limit: int = CELL_LIMIT) -> str:
    text = plain(text)
    if len(text) > limit:
        text = text[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return text.replace("|", "\\|") or "—"


def tiers(decision: dict) -> str:
    """The Two tiers column: yes, or which tier is not in the full shape yet."""
    if complete(decision):
        return "yes"
    simple, reasoning = decision.get("simple") == "ok", decision.get("reasoning") == "ok"
    return "no (reasoning)" if simple else "no (simple line)" if reasoning else "no (both)"


def reasoning_link(repo: str, ref: str, decision: dict) -> str:
    """A link to the gate's reasoning section at the pinned revision, or a dash when the document has none."""
    if str(decision.get("reasoning", "missing")).split(":", 1)[0] not in ("ok", "legacy", "incomplete"):
        return "—"
    return f"[section](https://github.com/{repo}/blob/{ref}/{decision['file']}#{slug('Reasoning for ' + decision['id'])})"


def link(repo: str, ref: str, path: str, line: int, label: str) -> str:
    return f"[{label}](https://github.com/{repo}/blob/{ref}/{path}#L{line})"


def render(sources: dict, data: dict) -> str:
    projects = {p["project"]: p for p in sources["projects"]}
    closed = data.get("closed", {})
    by_project: dict[str, list[dict]] = {}
    for d in data["decisions"]:
        by_project.setdefault(d["project"], []).append(d)
    lines = [
        "# Open owner decisions, indexed projects",
        "",
        "> **Status:** Generated index. **Do not edit by hand.** Derived from each project's own gate tables at the revisions below; the sources stay the authority.",
        "> Refresh with `python3 scripts/questions_index.py --refresh --advance` (needs network and `gh`, or `--local \"Project=/path\"`). `scripts/verify.py` fails if this file, the data or the registry disagree.",
        "",
        "Only the projects in the Sources table are covered; a project that is not listed is not empty, its decisions are still in its own tables. "
        "Each row is one open decision, with the Question as its source wrote it. The ID links to the source row at the pinned revision. "
        "Cells are shortened here, and a link in a cell is reduced to its label; the source row has the full text. A dash means the source table has no such column or its cell is empty. "
        "A row whose State starts with a closed word (Resolved, Answered, Done, …) is left out and counted. "
        "A gate in the two-tier shape (workflows/DECISIONS.md in the AgentWorkflows library) shows its question and its suggested answer here, one to three words, nothing else. "
        "The Two tiers column is `yes` when the question and the suggested answer are in that shape and the same document has a section headed `Reasoning for <ID>` that names the suggested option and holds the context, the prerequisites, eight lines for every option, the trade-offs table, the downstream impact, the cost of deferring and the worst case; otherwise it says which tier is not there yet. The Reasoning column links that section at the pinned revision. "
        "Gates written before the rule are listed in reporting/questions/reasoning_baseline.json, which may only shrink. "
        "The hand-written short list of what to ask next stays in [QUESTIONS.md](QUESTIONS.md).",
        "",
        "## Sources",
        "",
        "| Project | Repository | Revision | Files | Open decisions | Closed rows left out |",
        "|---|---|---|---|---|---|",
    ]
    for p in sources["projects"]:
        n = len(by_project.get(p["project"], []))
        lines.append(f"| {p['project']} | `{p['repo']}` ({p['visibility']}) | `{p['ref'][:10]}` | {', '.join('`' + f + '`' for f in p['files'])} | {n} | {closed.get(p['project'], 0)} |")
    total = sum(len(v) for v in by_project.values())
    checked = sum(1 for v in by_project.values() for d in v if complete(d))
    lines += ["", f"**{total} open decisions** across {len(sources['projects'])} indexed project(s). {checked} are in the two-tier shape and {total - checked} are not yet.", ""]
    for p in sources["projects"]:
        rows = by_project.get(p["project"], [])
        lines += [f"## {p['project']} ({len(rows)})", "", "| ID | Question | Recommended (default if unanswered) | What waits on it | Depends on | State | Two tiers | Reasoning |", "|---|---|---|---|---|---|---|---|"]
        for d in rows:
            lines.append("| " + " | ".join([
                link(p["repo"], p["ref"], d["file"], d["line"], d["id"]),
                cell(d["question"] + (" " + d["answer"] if d.get("answer") else ""), 440), cell(d["recommended"]), cell(d["blocks"]), cell(d["depends_on"], 80), cell(d["state"], 100),
                tiers(d), reasoning_link(p["repo"], p["ref"], d),
            ]) + " |")
        lines.append("")
    skipped = [(u, projects[u["project"]]) for u in data.get("unindexed", [])]
    lines += ["## Not indexed", ""]
    if not skipped:
        lines += ["Nothing: every Question line in an indexed source was read as a decision or as a closed row.", ""]
    else:
        lines += ["Question lines the parser could not read as a decision. They are listed so nothing is silently dropped; fix the source or extend the parser.", "",
                  "| Project | Source line | Why | Text |", "|---|---|---|---|"]
        for u, p in skipped:
            lines.append(f"| {u['project']} | {link(p['repo'], p['ref'], u['file'], u['line'], u['file'] + ':' + str(u['line']))} | {cell(u['reason'])} | {cell(u['text'], 120)} |")
        lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"


# ── data, registry, check ──────────────────────────────────────────────────────────────────────────────────────────

def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def structure_problems(sources: dict, data: dict, baseline: set[str] | None = None) -> list[str]:
    """Problems in the registry and the parsed data themselves, before any rendering. Empty means the data can be rendered."""
    if not isinstance(sources, dict) or not isinstance(data, dict):
        return ["the registry and the data must each be a JSON object"]
    problems: list[str] = []
    registry = {}
    for p in sources.get("projects", []):
        for key in ("project", "repo", "visibility", "ref", "files"):
            if key not in p:
                problems.append(f"registry entry {p.get('project', '?')} lacks {key}")
        if "ref" in p and not SHA.match(p["ref"]):
            problems.append(f"{p.get('project')}: ref {p['ref']!r} is not a 40-character commit SHA")
        if p.get("visibility") not in ("private", "public"):
            problems.append(f"{p.get('project')}: visibility must be private or public")
        registry[p.get("project")] = p
    seen: set[tuple[str, str]] = set()
    counts = {name: 0 for name in registry}
    for d in data.get("decisions", []):
        where = f"{d.get('project')}/{d.get('id')}"
        if d.get("project") not in registry:
            problems.append(f"{where}: its project is not in the registry")
            continue
        counts[d["project"]] += 1
        if (d["project"], d.get("id")) in seen:
            problems.append(f"{where}: duplicate ID")
        seen.add((d["project"], d.get("id")))
        if not d.get("question") or "**" in d["question"]:
            problems.append(f"{where}: the Question is empty or carries markup")
        for field in ("question", "answer", "recommended", "blocks", "depends_on", "state"):
            if LINK.search(str(d.get(field, ""))):
                problems.append(f"{where}: {field} carries a markdown link; the parser reduces links to their labels")
        if not d.get("recommended"):
            problems.append(f"{where}: no recommended answer was read; the source table has no recognised recommendation column, or its cell is empty")
        if d.get("file") not in registry[d["project"]].get("files", []):
            problems.append(f"{where}: file {d.get('file')!r} is not a registered source")
        if not isinstance(d.get("line"), int) or d["line"] < 1:
            problems.append(f"{where}: no source line")
        if not d.get("state") or state_is_closed(d["state"]):
            problems.append(f"{where}: the state is empty or closed, so it is not an open decision")
        simple, status = d.get("simple"), d.get("reasoning", "missing")
        if not isinstance(simple, str) or not (simple == "ok" or simple.startswith("invalid: ")):
            problems.append(f"{where}: the simple-line status {simple!r} is not recognised; run --refresh")
        elif status_code(status) not in STATUSES:
            problems.append(f"{where}: reasoning status {status!r} is not recognised")
        elif baseline is not None:
            lacking = [f"simple line {simple}" if simple != "ok" else "", f"reasoning {status}" if status != "ok" else ""]
            if not complete(d) and where not in baseline:
                problems.append(f"{where}: not in the two-tier shape ({'; '.join(x for x in lacking if x)}). Start from templates/DECISION_GATE.md in the AgentWorkflows "
                                f"library: `**Question:** ...? **Suggested:** <one to three words>` in the row, and a section headed `Reasoning for <id>` in the same document (workflows/DECISIONS.md)")
            if complete(d) and where in baseline:
                problems.append(f"{where}: it is now in the two-tier shape, so remove it from reporting/questions/reasoning_baseline.json (the baseline only shrinks)")
    if baseline is not None:
        open_keys = {f"{d.get('project')}/{d.get('id')}" for d in data.get("decisions", [])}
        for stale in sorted(baseline - open_keys):
            problems.append(f"baseline entry {stale} matches no open gate; delete it from reporting/questions/reasoning_baseline.json")
    for name, n in counts.items():
        if n == 0:
            problems.append(f"{name}: no decisions parsed; the source or the parser changed")
    closed = data.get("closed")
    if not isinstance(closed, dict) or set(closed) != set(registry) or any(not isinstance(v, int) or isinstance(v, bool) or v < 0 for v in closed.values()):
        problems.append("data.closed must give each registered project a non-negative count of closed rows left out; run --refresh")
    for u in data.get("unindexed", []):
        if u.get("project") not in registry or u.get("file") not in registry[u["project"]].get("files", []):
            problems.append(f"unindexed entry {u.get('project')}:{u.get('file')}:{u.get('line')} points at no registered source")
        if LINK.search(str(u.get("text", ""))) or LINK.search(str(u.get("reason", ""))):
            problems.append(f"unindexed entry {u.get('project')}:{u.get('file')}:{u.get('line')} carries a markdown link")
    return problems


def check(root: Path = ROOT) -> list[str]:
    """Offline problems: the registry, the parsed data and the rendered index must agree. Empty list means fresh. This proves
    the committed files are consistent with each other; that they match the sources is what --refresh is for."""
    sources_path, data_path, index_path = paths(root)
    try:
        sources, data = load(sources_path), load(data_path)
    except (OSError, ValueError) as error:
        return [f"cannot read the registry or the data: {error}"]
    problems = structure_problems(sources, data, load_baseline(root))
    if not problems:
        actual = index_path.read_text(encoding="utf-8") if index_path.exists() else ""
        if actual != render(sources, data):
            problems.append("reporting/QUESTIONS_INDEX.md is stale: run `python3 scripts/questions_index.py --render`")
    return problems


def render_index(root: Path = ROOT) -> list[str]:
    """Re-render the index from the committed data. Refuses, with the problems, when the data cannot be rendered."""
    sources_path, data_path, index_path = paths(root)
    try:
        sources, data = load(sources_path), load(data_path)
    except (OSError, ValueError) as error:
        return [f"cannot read the registry or the data: {error}"]
    problems = structure_problems(sources, data, load_baseline(root))
    if not problems:
        index_path.write_text(render(sources, data), encoding="utf-8")
    return problems


# ── fetching and refreshing ────────────────────────────────────────────────────────────────────────────────────────

def gh(*args: str) -> str:
    result = subprocess.run(["gh", "api", *args], capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        raise RuntimeError(f"gh api {' '.join(args)} failed: {result.stderr.strip()[:200]}")
    return result.stdout


def git(local: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(local), *args], capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed in {local}: {result.stderr.strip()[:200]}")
    return result.stdout


def has_revision(local: Path, ref: str) -> bool:
    try:
        git(local, "cat-file", "-e", f"{ref}^{{commit}}")
        return True
    except RuntimeError:
        return False


def fetch_text(repo: str, path: str, ref: str, local: Path | None) -> str:
    """The file at the revision: from the clone's git objects, or raw through gh (the contents API returns an empty body,
    not an error, for a file over 1 MB unless the raw media type is asked for)."""
    if local is not None:
        return git(local, "show", f"{ref}:{path}")
    text = gh("-H", "Accept: application/vnd.github.raw+json", f"repos/{repo}/contents/{path}?ref={ref}")
    if not text.strip():
        raise RuntimeError(f"{repo}:{path} at {ref[:10]} came back empty")
    return text


def latest_ref(repo: str, local: Path | None) -> str:
    if local is not None:
        return git(local, "rev-parse", "HEAD").strip()
    branch = gh(f"repos/{repo}", "--jq", ".default_branch").strip()
    return gh(f"repos/{repo}/commits/{branch}", "--jq", ".sha").strip()


def refresh(root: Path = ROOT, advance: bool = False, local: dict[str, Path] | None = None) -> dict:
    sources_path, data_path, index_path = paths(root)
    sources = load(sources_path)
    decisions, unindexed, closed = [], [], {}
    for p in sources["projects"]:
        here = (local or {}).get(p["project"])
        if advance:
            p["ref"] = latest_ref(p["repo"], here)
        elif here is not None and not has_revision(here, p["ref"]):
            raise RuntimeError(f"{p['project']}: the pinned revision {p['ref'][:10]} is not in {here}; fetch it, or pass --advance to pin the clone's HEAD")
        closed[p["project"]] = 0
        for path in p["files"]:
            found, skipped = parse_tables(fetch_text(p["repo"], path, p["ref"], here), closed_ok=True)
            for d in found:
                if d.pop("closed", False):
                    closed[p["project"]] += 1
                else:
                    decisions.append({"project": p["project"], "file": path, **d})
            unindexed += [{"project": p["project"], "file": path, **u} for u in skipped]
    data = {"decisions": decisions, "unindexed": unindexed, "closed": closed}
    baseline = load_baseline(root)
    pruned = baseline
    if baseline is not None:
        # the baseline only shrinks: a gate that is closed, or now in the two-tier shape, leaves it on its own
        pruned = {f"{d['project']}/{d['id']}" for d in decisions if not complete(d)} & baseline
    problems = structure_problems(sources, data, pruned)
    if problems:
        raise RuntimeError("the re-read sources do not make a valid index, so nothing was written:\n  " + "\n  ".join(problems))
    dump(sources_path, sources)
    dump(data_path, data)
    index_path.write_text(render(sources, data), encoding="utf-8")
    if baseline is not None and pruned != baseline:
        write_baseline(root, pruned)
    return data


def parse_local(argv: list[str], known: set[str]) -> dict[str, Path]:
    """`--local "Project=/path/to/clone"`, repeatable. Strict, so a malformed value can never fall back to the network or to
    the current directory."""
    local: dict[str, Path] = {}
    for i, arg in enumerate(argv):
        if arg != "--local":
            continue
        if i + 1 >= len(argv):
            raise ValueError('--local needs a value: --local "Project=/path/to/clone"')
        name, separator, path = argv[i + 1].partition("=")
        if not separator or not name or not path:
            raise ValueError(f'--local expects "Project=/path/to/clone", got {argv[i + 1]!r}')
        if name not in known:
            raise ValueError(f"--local names {name!r}, which is not in the registry ({', '.join(sorted(known))})")
        clone = Path(path).expanduser()
        if not (clone / ".git").exists():
            raise ValueError(f"--local {name}: {clone} is not a git clone")
        local[name] = clone
    return local


def main(argv: list[str], root: Path = ROOT) -> int:
    try:
        if "--check" in argv:
            problems = check(root)
            for problem in problems:
                print(f"FAIL: {problem}")
            print("PASS: the Questions index is fresh" if not problems else f"{len(problems)} problem(s)")
            return 1 if problems else 0
        if "--render" in argv:
            problems = render_index(root)
            for problem in problems:
                print(f"FAIL: {problem}")
            print("rendered reporting/QUESTIONS_INDEX.md" if not problems else f"{len(problems)} problem(s); nothing was rendered")
            return 1 if problems else 0
        if "--refresh" in argv:
            known = {p["project"] for p in load(paths(root)[0])["projects"]}
            data = refresh(root, advance="--advance" in argv, local=parse_local(argv, known))
            print(f"refreshed: {len(data['decisions'])} open decisions, {sum(data['closed'].values())} closed rows left out, {len(data['unindexed'])} not indexed")
            return 0
    except (ValueError, RuntimeError, OSError) as error:
        print(f"FAIL: {error}")
        return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
