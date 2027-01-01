"""``code-atlas query`` — ask the read tools from a shell, with no agent in the loop (task 382).

Each call goes through this repo's own server, in process, so a shell answer is the MCP payload for
the same arguments at the same revision. Shell calls bump no fit or cost counter: those count what
an agent asked (260, 379), and one batch would drown them. They do reach the adoption meter (487);
``--adoption`` prints it.

``--verify-claim`` / ``--verify-claims`` re-ask a signed claim's ``call`` at the current index and
answer ``holds``, ``changed`` (naming each key that moved) or ``unverifiable`` (task 383).
``--snapshot-symbols`` writes the per-symbol fingerprints a consumer keeps; ``--changed-since``
judges named qnames or paths against one — none means every file changed since the snapshot's
revision — (task 384, 492). ``--with-callers`` adds each symbol's RESOLVED callers to the snapshot,
so a verdict names who called a changed or removed symbol at base. Both read the index directly.
``--linked-files`` lists the files one link away from each named file, either way (task 534).
``--verify-refs`` states which references in agent-facing docs still resolve (task 438);
``--format patch`` prints the diffs that correct the moved ones, for ``git apply`` (task 439).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
from collections.abc import Iterable
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from code_atlas import adoption, doc_refs, symbol_changes, table_uses
from code_atlas.config import Config
from code_atlas.store import adoption_db_path
from code_atlas.tools import build_or_update_index, claim, generate_onboarding
from code_atlas.tools.schema_guard import SCHEMA_MISMATCH

if TYPE_CHECKING:  # fastmcp takes 1.5 s to import; only a mode that asks a tool pays it (545)
    from fastmcp import Client, FastMCP

    from code_atlas.store import GraphStore

OK = 0
FAILED = 1
USAGE = 2
# A verified claim that did not hold, so a lint step fails on it (383).
NOT_HELD = 3
# The reader closed stdout (`| head`): 128 + SIGPIPE, what a shell reports for git or cat (436).
PIPE_CLOSED = 141

HOLDS = "holds"
CHANGED = "changed"
UNVERIFIABLE = "unverifiable"

# Writers keep their own entry points and locking: code-atlas-build, the MCP tool.
REFUSED_TOOLS: frozenset[str] = frozenset({build_or_update_index.NAME, generate_onboarding.NAME})

Request = tuple[str, dict[str, object]]


class UsageError(Exception):
    """A request this command cannot ask; nothing for it reaches the index."""


def _say(message: str) -> None:
    print(f"code-atlas query: {message}", file=sys.stderr)


def _project_root() -> Path:
    raw = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    return Path(raw).resolve()


def _request(tool: object, args: object, served: tuple[str, ...], where: str) -> Request:
    if not isinstance(tool, str) or not tool:
        raise UsageError(f"{where}: `tool` must be a tool name")
    if tool in REFUSED_TOOLS:
        raise UsageError(f"{where}: {tool} writes the index; use its own entry point")
    if tool not in served:
        raise UsageError(f"{where}: unknown tool {tool!r} (served: {', '.join(served)})")
    if not isinstance(args, dict):
        raise UsageError(f"{where}: args must be a JSON object")
    return tool, args


def parse_batch(lines: Iterable[str], served: tuple[str, ...]) -> list[Request]:
    """Every line checked before any is asked, so a bad line 900 never leaves 899 half-answered."""
    requests: list[Request] = []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as error:
            raise UsageError(f"line {number}: not JSON ({error.msg})") from None
        if not isinstance(entry, dict):
            raise UsageError(f"line {number}: expected {{\"tool\": ..., \"args\": {{...}}}}")
        requests.append(
            _request(entry.get("tool"), entry.get("args", {}), served, f"line {number}")
        )
    return requests


class Rejected(Exception):
    """The tool refused the call's arguments — a usage error, or an unverifiable claim."""


async def _call(client: Client, tool: str, args: dict[str, object]) -> object:
    """One tool call; raises ``Rejected`` for a bad argument, ``RuntimeError`` for a failed read."""
    result = await client.call_tool(tool, args, raise_on_error=False)
    if result.is_error:
        text = " ".join(getattr(block, "text", "") for block in result.content).strip()
        # FastMCP reports a bad argument as a pydantic validation error; anything else
        # failed while reading the index.
        if "validation error" in text:
            raise Rejected(text)
        raise RuntimeError(text)
    return result.structured_content


async def _ask(server: FastMCP, root: Path, requests: list[Request]) -> int:
    """One client, one opened index, one payload per request in order; stops at a failed call."""
    from fastmcp import Client

    status = OK
    # The caller's checkout is this root, as a client's declared roots would say (366).
    async with Client(server, roots=[root.as_uri()]) as client:
        for number, (tool, args) in enumerate(requests, start=1):
            try:
                payload = await _call(client, tool, args)
            except Rejected as error:
                _say(f"request {number}: {tool} rejected its arguments: {error}")
                return USAGE
            except RuntimeError as error:
                _say(f"request {number}: {tool} could not read the index: {error}")
                return FAILED
            print(json.dumps(payload, ensure_ascii=False), flush=True)
            if isinstance(payload, dict) and payload.get("error") == SCHEMA_MISMATCH:
                status = FAILED
    return status


def _unverifiable(verdict: dict[str, object], reason: str, **detail: object) -> dict[str, object]:
    return {**verdict, "status": UNVERIFIABLE, "reason": reason, **detail}


async def _verify_one(
    client: Client, found: claim.FoundClaim, served: tuple[str, ...]
) -> dict[str, object]:
    """Re-ask one claim's ``call`` and compare what it asserts; never a ``holds`` it cannot see."""
    fields = found.fields
    tool = fields["tool"]
    then = claim.asserted(fields)
    verdict: dict[str, object] = {
        "tool": tool,
        "subject": fields.get("subject"),
        "then": then,
        "rev_then": fields.get("rev"),
    }
    if not then:
        return _unverifiable(verdict, "nothing_asserted")
    if found.schema != claim.CLAIM_SCHEMA:
        return _unverifiable(
            verdict, "claim_format", format=found.schema, verifies=claim.CLAIM_SCHEMA
        )
    if tool in REFUSED_TOOLS or tool not in served:
        return _unverifiable(verdict, "tool_not_served")
    try:
        args = json.loads(fields[claim.CALL_KEY])
    except (KeyError, json.JSONDecodeError):
        return _unverifiable(verdict, "call_unreadable")
    if not isinstance(args, dict):
        return _unverifiable(verdict, "call_unreadable")
    if any(name in args for name in claim.NOT_REPLAYED):
        # A hand-edited line could otherwise make a re-run write (``reset_fit_counts``).
        return _unverifiable(verdict, "call_rejected", detail="an argument a re-run never replays")
    try:
        payload = await _call(client, tool, {**args, "sign": True})
    except Rejected as error:
        return _unverifiable(verdict, "call_rejected", detail=str(error))
    if not isinstance(payload, dict):
        return _unverifiable(verdict, "call_unreadable")
    if "error" in payload:
        # A refusal (schema mismatch, a build holding the index) answers nothing about the claim.
        return _unverifiable(verdict, str(payload["error"]))
    line = payload.get(claim.CLAIM_KEY)
    signed = claim.find_claims(line) if isinstance(line, str) else []
    if signed:
        now_fields = signed[0].fields
        now = claim.asserted(now_fields)
        rev_now: object = now_fields.get("rev")
        index_now: object = now_fields.get("index")
    else:
        # The tool signs nothing once nothing answered — a lost subject; its reason says why.
        now = {"reason": str(payload["reason"])} if payload.get("reason") else {}
        commit = payload.get("last_commit")
        rev_now = str(commit)[: claim.REV_CHARS] if commit else None
        index_now = payload.get("staleness")
    moved = claim.moved_keys(then, now)
    status = CHANGED if moved else HOLDS
    # ``index_now: behind`` says the tree answered is older than HEAD — a holds about that tree.
    verdict.update(status=status, now=now, rev_now=rev_now, index_now=index_now)
    if moved:
        verdict["changed"] = moved
    return verdict


async def _verify(
    server: FastMCP,
    root: Path,
    claims: list[tuple[str | None, claim.FoundClaim]],
    served: tuple[str, ...],
) -> int:
    """One verdict line per claim, in order; ``NOT_HELD`` when any did not hold."""
    from fastmcp import Client

    status = OK
    async with Client(server, roots=[root.as_uri()]) as client:
        for source, found in claims:
            try:
                verdict = await _verify_one(client, found, served)
            except RuntimeError as error:
                _say(f"{found.fields['tool']} could not read the index: {error}")
                return FAILED
            if source is not None:
                verdict = {"source": f"{source}:{found.line}", **verdict}
            print(json.dumps(verdict, ensure_ascii=False), flush=True)
            if verdict["status"] != HOLDS:
                status = NOT_HELD
    return status


def _snapshot_symbols(config: Config, out: str, with_callers: bool = False) -> int:
    """Write the index's per-symbol fingerprints where the consumer says ("-" is stdout)."""
    from code_atlas.store import LAST_COMMIT_KEY, LAST_REF_KEY, GraphStore
    from code_atlas.tools.freshness import dirty_indexed_paths

    with GraphStore(config.db_path) as store:
        rows = list(store.iter_nodes())
        callers = None
        if with_callers:
            symbols = filter(None, map(symbol_changes.symbol_of, rows))
            callers = symbol_changes.resolved_callers(store, sorted({s.qname for s in symbols}))
        data = symbol_changes.snapshot(
            rows,
            rev=store.get_meta(LAST_COMMIT_KEY),
            ref=store.get_meta(LAST_REF_KEY),
            drifted=dirty_indexed_paths(store, config),
            callers=callers,
        )
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
    if out == "-":
        sys.stdout.write(text)
    else:
        Path(out).write_text(text, encoding="utf-8")
    return OK


def _verify_refs(config: Config, args: argparse.Namespace) -> int:
    """One answer: actionable counts and rows by default, every state behind a filter, or every
    row as JSONL; ``--fail-on`` makes it a lint over the actionable set (443)."""
    from code_atlas.store import GraphStore

    budget = args.history_budget or (
        doc_refs.EXPORT_BUDGET_S if args.format == "jsonl" else doc_refs.HISTORY_BUDGET_S
    )
    with GraphStore(config.db_path) as store:
        found = doc_refs.scan(
            config, store, globs=args.verify_refs, classes=args.doc_class, budget_s=budget
        )
    if args.format == "jsonl":
        written = 0
        for row in doc_refs.export_rows(found):
            sys.stdout.write(json.dumps(row, ensure_ascii=False, sort_keys=False) + "\n")
            written += 1
        actionable = sum(1 for row in found.rows if row.get("actionable"))
        _say(f"{written} rows (total_count {len(found.rows)}), {actionable} actionable")
        return _fail_on(found.rows, args.fail_on)
    explicit = bool(args.verify_refs or args.doc_class or args.state or args.strength)
    limit = args.limit or (doc_refs.DEFAULT_LIMIT if explicit else doc_refs.DEFAULT_ROWS)
    answer = doc_refs.summarize(found, states=args.state, strengths=args.strength, limit=limit,
                                actionable=not explicit)
    if args.format == "patch":
        # Every patch-ready row, never only the page; what could not be placed is said on stderr.
        made, skipped = doc_refs.patches(config, found.rows)
        sys.stdout.write("".join(patch.diff for patch in made))
        print(
            f"code-atlas: {sum(p.rows for p in made)} references patched in {len(made)} files; "
            f"{skipped} no longer stand on their line — apply from {config.root}",
            file=sys.stderr,
        )
    elif args.format == "md":
        sys.stdout.write(doc_refs.markdown(answer))
    else:
        print(json.dumps(answer, ensure_ascii=False), flush=True)
    return _fail_on(found.rows, args.fail_on)


ACTIONABLE = "actionable"
# `--fail-on any` with `--undocumented`: any undocumented export fails the run (461).
ANY = "any"


def _linked_files(config: Config, paths: list[str]) -> int:
    """One JSON line per asked file, in order; ``indexed`` false says the index never read it."""
    from code_atlas.store import GraphStore

    with GraphStore(config.db_path) as store:
        linked = store.linked_files(paths)
        for path in paths:
            row = {
                "path": path,
                "indexed": store.file_hash(path) is not None,
                "linked": linked[path],
            }
            sys.stdout.write(json.dumps(row, ensure_ascii=False) + "\n")
    return OK


def _table_uses(config: Config, names: list[str]) -> int:
    """One JSON line per asked name, in order (537)."""
    from code_atlas.store import GraphStore

    with GraphStore(config.db_path) as store:
        for row in table_uses.table_uses(store, names):
            sys.stdout.write(json.dumps(row, ensure_ascii=False) + "\n")
    return OK


def _is_pattern(text: str) -> bool:
    try:
        re.compile(text)
    except re.error:
        return False
    return True


def _curated_code(config: Config, base: str) -> int:
    """One JSON line per asked anchor or table, in order (541)."""
    from code_atlas import curated_code, gitutil

    if base and not gitutil.is_object_id(base):
        _say("--curated-base: a full commit id")
        return USAGE

    try:
        asks = [json.loads(line) for line in sys.stdin if line.strip()]
    except json.JSONDecodeError as error:
        _say(f"--curated-code: not JSON ({error.msg})")
        return USAGE
    if not all(isinstance(ask, dict) and len({*ask} - {"form"}) == 1
               and set(ask) <= {"at", "table", "qname", "form"}
               and all(isinstance(value, str) for value in ask.values())
               and _is_pattern(ask.get("form", "")) for ask in asks):
        _say('--curated-code: each line is {"at": ANCHOR}, {"table": NAME} or {"qname": NAME}')
        return USAGE
    try:
        answers = curated_code.places(config, asks, base)
    except Exception as error:  # noqa: BLE001 — e.g. an index file that is not a database
        _say(f"unreadable index: {type(error).__name__}: {error}")
        return FAILED
    for answer in answers:
        sys.stdout.write(json.dumps(answer, ensure_ascii=False) + "\n")
    return OK


def _undocumented(config: Config, args: argparse.Namespace) -> int:
    """Exports no doc names (461): every row as JSONL, or the capped answer as JSON or a table."""
    from code_atlas.store import GraphStore

    with GraphStore(config.db_path) as store:
        answer = doc_refs.undocumented(
            config, store, args.undocumented, docs=args.docs,
            limit=args.limit or doc_refs.DEFAULT_LIMIT, every=args.format == "jsonl",
        )
    if args.format == "jsonl":
        rows = answer["rows"]
        assert isinstance(rows, list)
        for row in rows:
            sys.stdout.write(json.dumps(row, ensure_ascii=False) + "\n")
        _say(f"{answer['total_count']} undocumented of {answer['candidates']} exports")
    elif args.format == "md":
        sys.stdout.write(doc_refs.undocumented_markdown(answer))
    else:
        sys.stdout.write(json.dumps(answer, ensure_ascii=False, indent=2) + "\n")
    return NOT_HELD if ANY in args.fail_on.split(",") and answer["total_count"] else OK


def _fail_on(rows: list[dict[str, object]], spec: str) -> int:
    """``NOT_HELD`` when an actionable row is in a named state (``actionable`` names both)."""
    failing = {state for state in spec.split(",") if state}
    if ACTIONABLE in failing:
        failing |= set(doc_refs.ACTIONABLE_STATES)
    hit = any(row.get("actionable") and row["state"] in failing for row in rows) or (
        doc_refs.PLANNED_BUT_EXISTS in failing
        and any(row.get("reason") == doc_refs.PLANNED_BUT_EXISTS for row in rows)
    )
    unknown = doc_refs.UNKNOWN in failing and any(
        doc_refs.is_unchecked(row) and row["state"] == doc_refs.UNKNOWN for row in rows
    )
    unchecked = sum(1 for row in rows if doc_refs.is_unchecked(row))
    if unchecked:
        _say(f"{unchecked} strong rows unchecked (unknown, ambiguous or never_existed — not ok)")
    return NOT_HELD if hit or unknown else OK


def _refs_diff(old: str, new: str) -> int:
    """Count what two exports say changed; reads only the two files named on the command line."""
    try:
        with open(old, encoding="utf-8") as before, open(new, encoding="utf-8") as after:
            result = doc_refs.diff_exports(
                (json.loads(line) for line in before if line.strip()),
                (json.loads(line) for line in after if line.strip()),
            )
    except (OSError, ValueError, AttributeError, TypeError) as error:
        _say(f"--refs-diff: {type(error).__name__}: {error}")
        return USAGE
    print(json.dumps(result), flush=True)
    return OK


def _changed_since(
    config: Config, base: tuple[dict[str, object], list[symbol_changes.Symbol]],
    qnames: list[str], paths: list[str],
) -> int:
    """One verdict line per symbol a subject names — with none, per symbol of every file changed
    between the snapshot's revision and the index's; ``NOT_HELD`` when any is not unchanged. The
    whole-diff form also names each changed symbol's base callers outside the diff (task 493), and
    ends with one change line: the candidate tests and the doc references the diff left (494)."""
    from code_atlas import candidate_tests, gitutil
    from code_atlas.store import INDEXED_SUFFIXES_KEY, LAST_COMMIT_KEY, GraphStore
    from code_atlas.tools.freshness import dirty_indexed_paths

    revision, symbols = base
    listed = revision.get("drifted")
    base_drifted = [str(path) for path in listed] if isinstance(listed, list) else []
    whole_diff = not qnames and not paths
    diff: set[str] = set()
    held_files: set[str] = set()
    claimed: tuple[str, ...] = ()
    refs: dict[str, object] = {}
    with GraphStore(config.db_path) as store:
        drifted = dirty_indexed_paths(store, config)
        rev_now = store.get_meta(LAST_COMMIT_KEY)
        if whole_diff:
            rev_base = revision.get("rev")
            if not isinstance(rev_base, str) or not rev_base:
                _say("--changed-since: the snapshot holds no revision, so there is no diff to list")
                return USAGE
            if not rev_now:
                _say("--changed-since: the index holds no last commit, so there is no diff to list")
                return USAGE
            changed = gitutil.changed_between(config.root, rev_base, rev_now)
            if changed is None:
                _say(f"--changed-since: git cannot diff {rev_base[:12]} to {rev_now[:12]}")
                return FAILED
            diff = set(changed) | set(drifted)
            paths = sorted(diff)
            if not paths:
                _say(f"--changed-since: no file changed between {rev_base[:12]} and {rev_now[:12]}")
        verdicts = symbol_changes.compare(
            store,
            symbols,
            qnames=qnames,
            paths=paths,
            drifted=drifted,
            base_drifted=base_drifted,
        )
        callers = revision.get("callers")
        held = callers if isinstance(callers, dict) else None
        judged = symbol_changes.attach_callers(verdicts, held)
        if whole_diff:
            judged = symbol_changes.outside_diff(store, judged, diff)
            held_files = set(store.file_paths())
            claimed = tuple(s for s in (store.get_meta(INDEXED_SUFFIXES_KEY) or "").split(",") if s)
            refs = _refs_left(config, store, judged, diff)
    status = OK
    for verdict in judged:
        line = {**verdict, "rev_base": revision["rev"], "rev_now": rev_now}
        print(json.dumps(line, ensure_ascii=False), flush=True)
        if verdict["status"] != symbol_changes.UNCHANGED:
            status = NOT_HELD
    if whole_diff:
        # A path no adapter claims (a doc) is no unindexed source; with no claim on record, all are.
        unheld = [
            p for p in sorted(diff - held_files) if not claimed or p.lower().endswith(claimed)
        ]
        report = candidate_tests.build_candidate_test_report(
            config, changed_indexed=sorted(diff & held_files), dirty_unindexed=unheld
        )
        change = {"report": "change", "rev_base": revision["rev"], "rev_now": rev_now,
                  "candidate_tests": candidate_tests.report_as_dict(report), "doc_refs": refs}
        print(json.dumps(change, ensure_ascii=False), flush=True)
    return status


def _holds_a_file(folder: Path) -> bool:
    return folder.is_dir() and any(entry.is_file() for entry in folder.rglob("*"))


# A doc reference is in scope when it names what the change removed, moved or re-signed (494).
_REF_TARGET_STATUSES = frozenset(
    {symbol_changes.REMOVED, symbol_changes.MOVED, symbol_changes.SIGNATURE_CHANGED}
)


def _refs_left(
    config: Config, store: GraphStore, judged: list[dict[str, object]], diff: set[str]
) -> dict[str, object]:
    """The doc references whose target the change removed, moved or re-signed, or whose path it
    deleted."""
    qnames = sorted(
        {str(v["qname"]) for v in judged if v.get("status") in _REF_TARGET_STATUSES}
    )
    gone = {p for p in diff if not (config.root / p).exists()}
    # A folder the change emptied is a target too: a doc names `src/pkg/` more often than its files.
    folders = {str(up) for p in gone for up in PurePosixPath(p).parents if str(up) != "."}
    paths = sorted(gone | {f for f in folders if not _holds_a_file(config.root / f)})
    if not qnames and not paths:
        return {"targets": [], "docs_scanned": 0, "rows": []}
    found = doc_refs.scan(config, store, names=doc_refs.target_names(qnames, paths))
    rows = [row for row in found.rows if doc_refs.in_scope(row, qnames, paths)]
    return {"targets": [*qnames, *paths], "docs_scanned": len(found.corpus.files), "rows": rows}


def _claims_in(text: str, source: str | None) -> list[tuple[str | None, claim.FoundClaim]]:
    return [(source, found) for found in claim.find_claims(text)]


def main(argv: list[str] | None = None) -> int:
    """``code-atlas query <tool> --args '<json>'`` or ``code-atlas query --batch <file.jsonl>``."""
    parser = argparse.ArgumentParser(
        prog="code-atlas query",
        description="Ask code-atlas's read tools from a shell; one JSON payload per line out.",
        epilog=(
            f"exit: {OK} answered (an empty answer with its reason included), every claim held · "
            f"{NOT_HELD} a claim changed or is unverifiable · "
            f"{USAGE} usage error · {FAILED} no readable index"
        ),
    )
    parser.add_argument("tool", nargs="?", help="the tool to ask (any served read tool)")
    parser.add_argument("--args", default="{}", help="the tool's arguments as a JSON object")
    parser.add_argument(
        "--batch",
        metavar="FILE",
        help='one {"tool": ..., "args": {...}} per line ("-" reads stdin), answered in order',
    )
    parser.add_argument(
        "--verify-claim",
        metavar="LINE",
        help="re-run one signed claim line: holds | changed | unverifiable",
    )
    parser.add_argument(
        "--verify-claims",
        metavar="FILE",
        help='verify every claim line in a text file ("-" reads stdin); prose is skipped',
    )
    parser.add_argument(
        "--snapshot-symbols",
        metavar="OUT",
        help='write every symbol\'s fingerprint to OUT ("-" is stdout), for --changed-since later',
    )
    parser.add_argument(
        "--with-callers",
        action="store_true",
        help="--snapshot-symbols: write format code-atlas-symbols/2 with each symbol's RESOLVED "
        "callers, so --changed-since names who called a changed or removed symbol at base",
    )
    parser.add_argument(
        "--changed-since",
        metavar="SNAPSHOT",
        help="judge each --qname / --path against a --snapshot-symbols file; with none, every "
        "file changed between the snapshot's revision and the index's last commit",
    )
    parser.add_argument(
        "--linked-files", action="append", metavar="PATH",
        help="the files one link away from this one, either way; repeat it for more files",
    )
    parser.add_argument(
        "--table-uses", action="append", metavar="QNAME",
        help="a table: every object that writes it, once, with the file that runs; a trigger or "
        "procedure: the tables it writes and reads. Repeat it for more names",
    )
    parser.add_argument(
        "--curated-code", action="store_const", const=True, default=None,
        help='where a curated line\'s code stands now: one {"at": ANCHOR}, {"table": NAME} '
        'or {"qname": NAME} per line on stdin, answered in order',
    )
    parser.add_argument(
        "--curated-base", metavar="COMMIT",
        help="with --curated-code: also answer each anchor as it was at this full commit id",
    )
    parser.add_argument(
        "--verify-refs",
        nargs="*",
        metavar="GLOB",
        help="which references in agent docs still resolve; GLOBs narrow the corpus",
    )
    parser.add_argument(
        "--undocumented", nargs="+", metavar="GLOB",
        help="top-level symbols under these path GLOBs that no doc names (the other direction)",
    )
    parser.add_argument(
        "--docs", nargs="+", default=[], metavar="GLOB",
        help="--undocumented: the docs to read (default: the --verify-refs corpus)",
    )
    parser.add_argument(
        "--class", dest="doc_class", action="append", default=[], choices=doc_refs.CLASSES,
        help="--verify-refs: only these priority classes",
    )
    parser.add_argument(
        "--state",
        action="append",
        default=[],
        choices=doc_refs.ALL_STATES,
        help="--verify-refs: only rows in these states (summaries still count every row)",
    )
    parser.add_argument(
        "--strength", action="append", default=[], choices=doc_refs.STRENGTHS,
        help="--verify-refs: strong or weak rows only (reference docs: strong by default)",
    )
    parser.add_argument(
        "--format",
        choices=("json", "md", "patch", "jsonl"),
        default="json",
        help="--verify-refs; patch prints diffs for `git apply`; jsonl streams every row, uncapped",
    )
    parser.add_argument(
        "--fail-on", default="", metavar="STATES",
        help=f"--verify-refs: exit {NOT_HELD} on an actionable row (moved,gone or actionable), "
        "an unchecked one (unknown) or a planned marker whose target exists (planned_but_exists)",
    )
    parser.add_argument("--limit", type=int, default=None, help="--verify-refs")
    parser.add_argument(
        "--history-budget", type=float, default=None, metavar="SECONDS",
        help=f"--verify-refs: git time per run (default {doc_refs.HISTORY_BUDGET_S:g}; "
        f"jsonl {doc_refs.EXPORT_BUDGET_S:g}); past it rows are unknown",
    )
    parser.add_argument(
        "--refs-diff", nargs=2, metavar=("OLD", "NEW"),
        help="fixed / new / unchanged actionable rows between two --format jsonl exports",
    )
    parser.add_argument(
        "--adoption", action="store_const", const=True, default=None,
        help="print the local adoption meter: use per tool and session, never sent anywhere",
    )
    parser.add_argument("--qname", action="append", default=[], help="a symbol to judge")
    parser.add_argument("--path", action="append", default=[], help="a file whose symbols to judge")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    modes = (
        args.tool, args.batch, args.verify_claim, args.verify_claims,
        args.snapshot_symbols, args.changed_since, args.verify_refs, args.refs_diff,
        args.undocumented, args.adoption, args.linked_files, args.table_uses,
        args.curated_code,
    )
    if sum(mode is not None for mode in modes) != 1:
        parser.error(
            "name exactly one of a tool, --batch, --verify-claim, --verify-claims, "
            "--snapshot-symbols, --changed-since, --linked-files, --table-uses, --curated-code, "
            "--verify-refs, --undocumented, --adoption or --refs-diff"
        )
    if args.limit is not None and not 1 <= args.limit <= doc_refs.MAX_LIMIT:
        parser.error(f"--limit: 1..{doc_refs.MAX_LIMIT}")
    fail_on = {state for state in args.fail_on.split(",") if state}
    if args.undocumented is not None and fail_on - {ANY}:
        parser.error(f"--fail-on with --undocumented: {ANY}")
    if args.undocumented is not None and args.format == "patch":
        parser.error("--undocumented: --format json, md or jsonl")
    refs_fail_on = {*doc_refs.ACTIONABLE_STATES, ACTIONABLE, doc_refs.UNKNOWN,
                    doc_refs.PLANNED_BUT_EXISTS}
    if args.undocumented is None and fail_on - refs_fail_on:
        parser.error(f"--fail-on: {', '.join(doc_refs.ACTIONABLE_STATES)}, unknown, "
                     f"{doc_refs.PLANNED_BUT_EXISTS} or {ACTIONABLE}")
    if args.refs_diff is not None:
        return _refs_diff(*args.refs_diff)
    if (args.qname or args.path) and args.changed_since is None:
        parser.error("--qname and --path belong to --changed-since")
    if args.curated_base is not None and args.curated_code is None:
        parser.error("--curated-base belongs to --curated-code")
    if args.with_callers and args.snapshot_symbols is None:
        parser.error("--with-callers belongs to --snapshot-symbols")

    try:
        from code_atlas.config import load_config
        from code_atlas.served_tools import allowed_tools

        config = load_config(_project_root())
        served = allowed_tools(config.tools)
    except Exception as error:  # noqa: BLE001 — a broken config is an exit code, never a traceback
        _say(f"failed: {type(error).__name__}: {error}")
        return FAILED

    if args.curated_code is not None:  # before the index check: it answers without one
        return _curated_code(config, args.curated_base or "")

    claims: list[tuple[str | None, claim.FoundClaim]] | None = None
    base: tuple[dict[str, object], list[symbol_changes.Symbol]] | None = None
    requests: list[Request] = []
    try:
        if args.changed_since is not None:
            try:
                with open(args.changed_since, encoding="utf-8") as handle:
                    base = symbol_changes.read_snapshot(json.load(handle))
            except (json.JSONDecodeError, ValueError) as error:
                raise UsageError(f"--changed-since: {error}") from None
        elif (
            args.snapshot_symbols is not None or args.verify_refs is not None
            or args.undocumented is not None or args.adoption is not None
            or args.linked_files is not None or args.table_uses is not None
        ):
            pass
        elif args.verify_claim is not None:
            claims = _claims_in(args.verify_claim, None)
            if not claims:
                raise UsageError("--verify-claim: no claim line found")
        elif args.verify_claims == "-":
            claims = _claims_in(sys.stdin.read(), "-")
        elif args.verify_claims is not None:
            with open(args.verify_claims, encoding="utf-8") as handle:
                claims = _claims_in(handle.read(), args.verify_claims)
        elif args.batch is None:
            try:
                tool_args = json.loads(args.args)
            except json.JSONDecodeError as error:
                raise UsageError(f"--args: not JSON ({error.msg})") from None
            requests = [_request(args.tool, tool_args, served, args.tool)]
        elif args.batch == "-":
            requests = parse_batch(sys.stdin, served)
        else:
            with open(args.batch, encoding="utf-8") as handle:
                requests = parse_batch(handle, served)
    except UsageError as error:
        _say(str(error))
        return USAGE
    except (OSError, UnicodeDecodeError) as error:
        flag = "--changed-since" if args.changed_since else "--verify-claims"
        _say(f"{flag if args.changed_since or args.verify_claims else '--batch'}: {error}")
        return USAGE

    if not config.db_path.is_file():
        _say(f"no index at {config.db_path} — build one with code-atlas-build")
        return FAILED
    try:
        code = _run(config, args, base, claims, served, requests)
        sys.stdout.flush()  # a closed pipe raises here, not in the shutdown flush
        return code
    except BrokenPipeError:
        return _pipe_closed()
    except Exception as error:  # noqa: BLE001 — e.g. a file that is not a database
        _say(f"unreadable index at {config.db_path}: {type(error).__name__}: {error}")
        return FAILED


def _run(
    config: Config,
    args: argparse.Namespace,
    base: tuple[dict[str, object], list[symbol_changes.Symbol]] | None,
    claims: list[tuple[str | None, claim.FoundClaim]] | None,
    served: tuple[str, ...],
    requests: list[Request],
) -> int:
    """The mode the arguments named, on an index that exists."""
    if args.adoption is not None:
        report = adoption.report(adoption_db_path(config.db_path))
        print(json.dumps(report, ensure_ascii=False, sort_keys=True), flush=True)
        return OK
    if args.snapshot_symbols is not None:
        adoption.record(config, adoption.SHELL, "snapshot-symbols")
        return _snapshot_symbols(config, args.snapshot_symbols, args.with_callers)
    if args.linked_files is not None:
        adoption.record(config, adoption.SHELL, "linked-files")
        return _linked_files(config, args.linked_files)
    if args.table_uses is not None:
        adoption.record(config, adoption.SHELL, "table-uses")
        return _table_uses(config, args.table_uses)
    if args.verify_refs is not None:
        adoption.record(config, adoption.SHELL, "verify-refs")
        return _verify_refs(config, args)
    if args.undocumented is not None:
        adoption.record(config, adoption.SHELL, "undocumented")
        return _undocumented(config, args)
    if base is not None:
        adoption.record(config, adoption.SHELL, "changed-since")
        return _changed_since(config, base, args.qname, args.path)
    from code_atlas.main import build_server

    server = build_server(config, count=False, channel=adoption.SHELL)
    if claims is not None:
        return asyncio.run(_verify(server, config.root, claims, served))
    return asyncio.run(_ask(server, config.root, requests))


def _pipe_closed() -> int:
    """Point stdout at devnull so the shutdown flush cannot fail again (Python's SIGPIPE note)."""
    try:
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        os.close(devnull)
    except (OSError, ValueError):  # stdout is not a real descriptor; nothing left to flush
        pass
    return PIPE_CLOSED


if __name__ == "__main__":
    raise SystemExit(main())
