"""``code-atlas-wiki``: one subcommand per deterministic step of the wiki standard.

``wiki.config.json`` is checked before any command runs, so a bad config fails every command;
then the hidden-keys file (``exclusion.py``), so a missing one fails every command too.
``rules`` reads a curated wiki, which needs neither (540).
``config`` prints the resolved config; each other command names the ticket that builds it.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import time
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from code_atlas import gitutil
from code_atlas.build_info import package_version
from wiki_kit import (
    answer,
    ask,
    before,
    browse,
    exclusion,
    feedback,
    lint,
    redact,
    rules,
    rules_changed,
    rules_check,
    rules_on,
    state,
)
from wiki_kit.anchor import AnchorError, anchor
from wiki_kit.briefing import build as briefing
from wiki_kit.briefing.index import Index
from wiki_kit.briefing.measure import measure
from wiki_kit.briefing.page import Ask, compose
from wiki_kit.briefing.page import fit as fitted
from wiki_kit.briefing.repo import BriefingError
from wiki_kit.briefing.settings import settings
from wiki_kit.config import CONFIG_NAME, ConfigError, WikiConfig, load_config
from wiki_kit.exclusion import ExclusionError
from wiki_kit.harvest import FETCHERS, harvest, require_clean
from wiki_kit.records import RecordsError, records
from wiki_kit.report import ReportError, fit, weekly
from wiki_kit.stale import StaleError, stale
from wiki_kit.ticket import HarvestError

OK = 0
BAD_CONFIG = 1
NOT_BUILT = 3
HARVEST_FAILED = 4
ANCHOR_FAILED = 5
EXCLUSION_FAILED = 6
RECORDS_FAILED = 7
STALE_FAILED = 8
REPORT_FAILED = 9
BROWSE_FAILED = 10
LINT_FAILED = 11
ANSWER_REFUSED = 12
BRIEF_FAILED = 13
CHECK_FAILED = 14

# How each reader of the shards fails when the config changed since the last harvest (512, 513).
_READS_HARVEST = {
    "anchor": ANCHOR_FAILED,
    "records": RECORDS_FAILED,
    "stale": STALE_FAILED,
    "lint": LINT_FAILED,
    "fit": REPORT_FAILED,
    "weekly": REPORT_FAILED,
    "show": BROWSE_FAILED,
    "retrieve": BROWSE_FAILED,
    "render": BROWSE_FAILED,
    "before-change": BROWSE_FAILED,
    "check-answer": BROWSE_FAILED,
}
# The ones whose numbers are about the harvested scope; the others only need its redaction mode.
_COUNTS_SCOPE = frozenset({"anchor", "records", "fit", "weekly"})

_ARGUMENT = {
    "show": "module",
    "retrieve": "subject",
    "render": "subject",
    "before-change": "subject",
    "brief-measure": "--at",
}

# Each step of docs/wiki-standard/README.md "Who writes what", with the ticket that builds it.
COMMANDS: dict[str, tuple[str, int]] = {
    "harvest": ("read tickets from the tracker into tickets/ (read-only)", 468),
    "anchor": ("tie tickets to commits, files, symbols and tables; compute tiers A-D", 470),
    "records": ("write records/tickets.jsonl for the code-atlas index (407)", 471),
    "stale": ("flag stale pages from symbol fingerprints; write capabilities.toml", 472),
    "lint": ("check citations, verbatim quotes, excluded keys and coverage", 473),
    "show": ("print one module page", 474),
    "retrieve": ("list the records and fragments a question touches", 474),
    "render": ("render an answer: explanation, before-change, evidence", 474),
    "before-change": ("list what a change to a symbol must respect", 475),
    "check-answer": ("refuse an answer with an unresolved or excluded reference", 475),
    "fit": ("quote ticket count, link rate, tier mix and token cost", 476),
    "weekly": ("report what the wiki gained and lost this week", 476),
    "brief-build": ("gather what earlier tickets left on record, for brief", 530),
    "brief": ("print where to start on a ticket, from its title", 530),
    "brief-measure": ("count how often a page names what later fixes changed", 531),
    "rules": ("read the curated wiki by domain, topic, word, or the code it stands on", 540),
    "rules-check": ("check the curated wiki, or renew the fingerprints of lines by id", 541),
    "rules-changed": ("list the curated lines whose code this change touched or names", 543),
    "ask": ("ask the curated wiki about the code of a change, and record what it showed", 549),
    "feedback": ("print the pull request section on what the wiki was asked and showed", 551),
}


# Commands that run; every other one exits NOT_BUILT naming its ticket.
BUILT = frozenset(
    {
        "harvest",
        "anchor",
        "records",
        "stale",
        "lint",
        "show",
        "retrieve",
        "render",
        "before-change",
        "check-answer",
        "fit",
        "weekly",
        "brief-build",
        "brief",
        "brief-measure",
        "rules",
        "rules-check",
        "rules-changed",
        "ask",
        "feedback",
    }
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="code-atlas-wiki",
        description="Build and read a cited domain wiki from a ticket tracker and the code graph.",
        epilog=f"exit: {OK} ok · {BAD_CONFIG} bad {CONFIG_NAME} · 2 bad arguments · "
        f"{NOT_BUILT} command not built yet · {HARVEST_FAILED} the tracker could not be read · "
        f"{ANCHOR_FAILED} no anchor could be computed · {EXCLUSION_FAILED} the hidden-keys file is "
        f"missing, tracked or not gitignored · {RECORDS_FAILED} no record could be written · "
        f"{STALE_FAILED} no stale flag could be computed · "
        f"{REPORT_FAILED} no quote or report could be read · "
        f"{BROWSE_FAILED} no page, record or fragment could be read · "
        f"{LINT_FAILED} lint found a problem or could not read its input · "
        f"{ANSWER_REFUSED} check-answer refused the answer · "
        f"{BRIEF_FAILED} no briefing could be built or printed · "
        f"{CHECK_FAILED} rules-check found an error or could not renew a line · "
        f"{ask.UNREADABLE} the record of ask could not be read",
    )
    parser.add_argument(
        "--repo", type=Path, default=Path("."), help="consumer repo root (default: .)"
    )
    parser.add_argument(
        "--version", action="version", version=f"code-atlas-wiki {package_version()}"
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    commands.add_parser("config", help=f"check {CONFIG_NAME} and print it with defaults filled")
    for name, (summary, ticket) in COMMANDS.items():
        commands.add_parser(name, help=f"{summary} [ticket {ticket}]")
    commands.choices["weekly"].add_argument(
        "--since", type=_day, help="YYYY-MM-DD, UTC (default: 7 days before today)"
    )
    commands.choices["lint"].add_argument(
        "--retest", type=_range, metavar="A..B", help="check only pages whose cited files changed"
    )
    commands.choices["show"].add_argument(
        "module", nargs="?", type=_subject, help="a module with a page"
    )
    for name in ("retrieve", "render", "before-change"):
        commands.choices[name].add_argument(
            "subject", nargs="*", type=_subject, help="a module, qname, path or ticket id"
        )
    brief = commands.choices["brief"]
    brief.add_argument(
        "title", nargs="*", type=_subject, help="the ticket's title; optional with --on"
    )
    brief.add_argument(
        "--on", action="append", default=[], type=_subject, metavar="TARGET",
        help="a file, file::method, table or SQL object about to change; repeat for more",
    )  # fmt: skip
    brief.add_argument("--region", default="", help="a region the config names")
    brief.add_argument(
        "--refuses", action="store_true", help="the change can refuse someone: ask who loses access"
    )
    brief.add_argument(
        "--skip", action="append", default=[], metavar="KEY", help="leave out what this ticket left"
    )
    for name in ("brief-build", "brief"):
        commands.choices[name].add_argument(
            "--at", type=_commit, metavar="COMMIT",
            help="as known at this commit (a full id), in data of its own",
        )  # fmt: skip
    commands.choices["brief-measure"].add_argument(
        "--at", type=_commit, metavar="COMMIT",
        help="measure the pages as known at this commit (a full id) on the fixes made after it",
    )  # fmt: skip
    ask.add_arguments(commands.choices["ask"])
    commands.choices["feedback"].add_argument(
        "--repo", type=Path, default=argparse.SUPPRESS, help="the checkout the work is in"
    )
    curated = commands.choices["rules"]
    curated.add_argument(
        "place", nargs="*", type=_subject, metavar="DOMAIN [TOPIC]",
        help="a domain for its topics, and a topic for its lines; none lists the domains",
    )  # fmt: skip
    curated.add_argument(
        "--word", nargs="+", action="extend", default=[], metavar="WORD",
        help="the lines that hold every one of these words, in any field",
    )  # fmt: skip
    curated.add_argument(
        "--on", action="append", default=[], type=_subject, metavar="TARGET",
        help="the lines on a file, file::method, symbol, SQL object or table; repeat for more",
    )  # fmt: skip
    curated.add_argument(
        "--limit", type=_size, default=rules.LIMIT, metavar="CHARACTERS",
        help=f"the most an answer may hold (default: {rules.LIMIT})",
    )  # fmt: skip
    commands.choices["rules-check"].add_argument(
        "--stamp", type=_ids, metavar="ID[,ID]",
        help="renew the fingerprints of these lines only, after a person read them again",
    )  # fmt: skip
    touched = commands.choices["rules-changed"]
    touched.add_argument(
        "--base", default="", metavar="REF",
        help="compare with the commit this branch left REF at (default: the main branch)",
    )  # fmt: skip
    touched.add_argument(
        "--quiet", action="store_true", help="print nothing when there is nothing to read again"
    )
    touched.add_argument(
        "--names", action="store_true", help="print every name that was looked for in the change"
    )
    return parser


def _ids(text: str) -> list[str]:
    ids = [part.strip() for part in text.split(",") if part.strip()]
    if not ids:
        raise argparse.ArgumentTypeError("needs the id of at least one line")
    return list(dict.fromkeys(ids))


def _size(text: str) -> int:
    if not text.isdecimal() or int(text) < rules.LEAST:
        raise argparse.ArgumentTypeError(f"needs a whole number from {rules.LEAST}")
    return int(text)


def _commit(text: str) -> str:
    if not gitutil.is_object_id(text):
        raise argparse.ArgumentTypeError("needs a full commit id")
    return text


def _subject(text: str) -> str:
    if not text.strip() or not text.isprintable() or "`" in text:
        raise argparse.ArgumentTypeError("must be one printable line with no backtick")
    return text


def _range(text: str) -> tuple[str, str]:
    try:
        return lint.parse_range(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def _day(text: str) -> date:
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a date like 2026-03-04") from None


def _changed(root: Path, base: str, quiet: bool, names: bool) -> int:
    """The end-of-change list. It exits 0 on any failure: a hook runs it before a push (543)."""
    try:
        said = rules_changed.changed(root, base, quiet, names)
        if said:
            print(said, flush=True)
    except Exception as error:  # noqa: BLE001 — a list to read never stops the user's work
        kind = type(error).__name__  # its message may hold text of a hidden line
        print(f"code-atlas-wiki rules-changed: no list, it failed: {kind}", file=sys.stderr)
    return OK


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args, extra = parser.parse_known_args(argv)
    if extra:
        if args.command != "ask":
            parser.error(f"unrecognized arguments: {' '.join(extra)}")
        if any(word.startswith("-") for word in extra):
            return ask.wrong()
        args.target += extra  # a target after an option is a target too
    today = datetime.now(UTC).date()
    since = getattr(args, "since", None) or today - timedelta(days=7)
    if since > today:
        parser.error(f"--since {since.isoformat()} is in the future")
    root = args.repo.resolve()
    if args.command == "ask":
        return ask.run(root, args)
    if args.command == "feedback":
        print(feedback.section(root), flush=True)
        return OK
    if args.command == "rules":
        if args.on and (args.place or args.word):
            parser.error("--on takes no domain, topic or --word")
        said = (
            rules_on.answer(root, args.on, args.limit) if args.on
            else rules.answer(root, args.place, args.word, args.limit)
        )  # fmt: skip
        print(said, flush=True)
        ask.opened(root, said)
        return OK
    if args.command == "rules-check":
        done = rules_check.stamp(root, args.stamp) if args.stamp else rules_check.check(root)
        print(done.text)
        return OK if done.ok else CHECK_FAILED
    if args.command == "rules-changed":
        return _changed(root, args.base, args.quiet, args.names)
    if args.command == "before-change" or (args.command == "brief" and not args.at):
        on = args.subject if args.command == "before-change" else args.on
        written = rules_on.short(root, on) if on else ""
        if written:
            print(written, flush=True)
            if not (root / CONFIG_NAME).is_file():
                return OK  # these lines need no harvest; without them the config is missed (542)
            print()
    try:
        config = load_config(root)
    except ConfigError as error:
        print(f"code-atlas-wiki: {error.path} is invalid:", file=sys.stderr)
        for problem in error.problems:
            print(f"  {problem}", file=sys.stderr)
        return BAD_CONFIG
    try:
        keys = exclusion.load(config)
        redact.load(config)  # a terms file that is missing or in git stops every command too
    except ExclusionError as error:
        print(f"code-atlas-wiki {args.command}: {error}", file=sys.stderr)
        return EXCLUSION_FAILED
    if args.command == "config":
        print(json.dumps(config.as_dict(), indent=2, sort_keys=True))
        return OK
    if args.command in _READS_HARVEST:
        try:
            state.require_current(config, scope=args.command in _COUNTS_SCOPE)
            require_clean(config, keys)
        except state.StateError as error:
            print(f"code-atlas-wiki {args.command}: {error}", file=sys.stderr)
            return _READS_HARVEST[args.command]
    if args.command == "anchor":
        return _purged(config, keys, "anchor") or _anchor(config, keys)
    if args.command == "records":
        return _purged(config, keys, "records") or _records(config, keys)
    if args.command == "stale":
        return _purged(config, keys, "stale") or _stale(config, keys)
    if args.command == "lint":
        return _lint(config, keys, args.retest)
    if args.command in ("fit", "weekly"):
        return _report(config, keys, args.command, since)
    if args.command in ("show", "retrieve", "render"):
        # Required here, not in argparse, so a bad config or hidden-keys file still comes first.
        if not (args.module if args.command == "show" else args.subject):
            parser.error("the following arguments are required: " + _ARGUMENT[args.command])
        return _browse(config, keys, args)
    if args.command == "before-change":
        if not args.subject:
            parser.error("the following arguments are required: " + _ARGUMENT[args.command])
        return _before(config, keys, args.subject)
    if args.command == "check-answer":
        return _check_answer(config, keys)
    if args.command == "brief-build":
        return _purged(config, keys, "brief-build") or _brief_build(config, keys, args.at or "")
    if args.command == "brief":
        if not args.title and not args.on:
            parser.error("the following arguments are required: title or --on")
        return _brief(config, keys, args)
    if args.command == "brief-measure":
        if not args.at:
            parser.error("the following arguments are required: " + _ARGUMENT[args.command])
        return _brief_measure(config, keys, args.at)
    if args.command == "harvest":
        return _purged(config, keys, "harvest") or _harvest(config, keys)
    ticket = COMMANDS[args.command][1]
    print(f"code-atlas-wiki {args.command}: not built yet (ticket {ticket})", file=sys.stderr)
    return NOT_BUILT


def _purged(config: WikiConfig, keys: frozenset[str], command: str) -> int:
    """Purge hidden rows before a writing command: ``OK``, or the gate's exit code."""
    try:
        exclusion.purge(config, keys)
        briefing.forget_stale(config)
    except (ExclusionError, OSError, ValueError) as error:
        print(f"code-atlas-wiki {command}: {error}", file=sys.stderr)
        return EXCLUSION_FAILED
    return OK


def _brief_build(config: WikiConfig, keys: frozenset[str], commit: str) -> int:
    start = time.monotonic()

    def say(step: str) -> None:
        print(f"[{time.monotonic() - start:.0f} s] {step}", file=sys.stderr, flush=True)

    try:
        done = briefing.build(config, keys, commit, say)
    except BriefingError as error:
        print(f"code-atlas-wiki brief-build: {error}", file=sys.stderr)
        return BRIEF_FAILED
    say("done")
    print(
        f"built at {done.revision[:12]}: {done.rows} text(s), {done.changes} change(s), "
        f"{done.requests} pull request(s), {done.objects} SQL object(s)"
    )
    if done.left_out:
        print(f"left out {done.left_out} text(s) about security")
    return OK


def _brief(config: WikiConfig, keys: frozenset[str], args: argparse.Namespace) -> int:
    try:
        made = settings(config)
        names = [name for name, _ in made.regions]
        if args.region and args.region not in names:
            raise BriefingError(f"--region takes one of: {', '.join(names) or 'none configured'}")
        commit = args.at or ""
        made = replace(made, data=briefing.folder_of(made, commit))
        briefing.require_current(config, made.data)
        ask = Ask(
            title=" ".join(args.title),
            targets=tuple(args.on),
            region=args.region,
            refuses=args.refuses,
            commit=commit,
            skip=tuple(args.skip),
            hidden=keys,
        )
        index = Index.open(made)
        try:
            print(fitted(compose(made, index, ask), made.limits.page_characters))
        finally:
            index.close()
    except BriefingError as error:
        print(f"code-atlas-wiki brief: {error}", file=sys.stderr)
        return BRIEF_FAILED
    return OK


def _brief_measure(config: WikiConfig, keys: frozenset[str], commit: str) -> int:
    try:
        found = measure(config, commit, keys)
    except BriefingError as error:
        print(f"code-atlas-wiki brief-measure: {error}", file=sys.stderr)
        return BRIEF_FAILED
    for half in found.halves:
        print(f"{half.name}:")
        print(f"  a file the fix changed is named: {half.files}")
        print(f"  an SQL object the fix changed is named: {half.objects}")
        print(
            f"  an earlier ticket on the same code is described: {half.by_title} from the title, "
            f"{half.by_code} once the code is known"
        )
    print(f"left out, no ticket title: {found.no_title}")
    print(f"median time of a page: {found.seconds:.1f} s")
    print("This counts what a page shows, not whether it makes a fix better.")
    return OK


def _harvest(config: WikiConfig, keys: frozenset[str]) -> int:
    try:
        done = harvest(config, FETCHERS[config.tracker_kind], keys)
    except HarvestError as error:
        print(f"code-atlas-wiki harvest: {error}", file=sys.stderr)
        return HARVEST_FAILED
    print(f"harvested {sum(done.months.values())} ticket(s) into {len(done.months)} shard(s)")
    if config.scope is not None:
        print(f"scope: {config.scope}")
    if config.redaction_mode != "off":
        print(f"redaction: {config.redaction_mode}")
    if done.redacted is not None:
        print(f"redacted: {done.redacted}")
    for note in done.notes:
        print(f"note: {note}")
    return OK


def _anchor(config: WikiConfig, keys: frozenset[str]) -> int:
    try:
        counts = anchor(config, keys)
    except AnchorError as error:
        print(f"code-atlas-wiki anchor: {error}", file=sys.stderr)
        return ANCHOR_FAILED
    mix = " ".join(f"{tier}={n}" for tier, n in counts.items())
    print(f"anchored {sum(counts.values())} ticket(s): {mix}")
    return OK


def _records(config: WikiConfig, keys: frozenset[str]) -> int:
    try:
        counts = records(config, keys)
    except RecordsError as error:
        print(f"code-atlas-wiki records: {error}", file=sys.stderr)
        return RECORDS_FAILED
    mix = " ".join(f"{tier}={n}" for tier, n in counts.items())
    print(f"recorded {sum(counts.values())} ticket(s): {mix}")
    return OK


def _stale(config: WikiConfig, keys: frozenset[str]) -> int:
    try:
        outcome = stale(config, keys)
    except StaleError as error:
        print(f"code-atlas-wiki stale: {error}", file=sys.stderr)
        return STALE_FAILED
    mix = " ".join(f"{level}={n}" for level, n in outcome.counts.items())
    print(f"judged {sum(outcome.counts.values())} page(s): {mix}; snapshot {outcome.snapshot}")
    return OK


def _report(config: WikiConfig, keys: frozenset[str], command: str, since: date) -> int:
    try:
        lines = fit(config, keys) if command == "fit" else weekly(config, keys, since)
    except ReportError as error:
        print(f"code-atlas-wiki {command}: {error}", file=sys.stderr)
        return REPORT_FAILED
    print("\n".join(lines))
    return OK


def _lint(config: WikiConfig, keys: frozenset[str], retest: tuple[str, str] | None) -> int:
    try:
        result = lint.lint(config, keys, retest)
    except lint.LintError as error:
        print(f"code-atlas-wiki lint: {error}", file=sys.stderr)
        return LINT_FAILED
    shown = [*result.findings, result.coverage, *([result.lists] if result.lists else [])]
    print("\n".join(shown))
    if result.findings:
        print(f"code-atlas-wiki lint: {len(result.findings)} finding(s)", file=sys.stderr)
        return LINT_FAILED
    return OK


def _browse(config: WikiConfig, keys: frozenset[str], args: argparse.Namespace) -> int:
    try:
        if args.command == "show":
            text = browse.show(config, keys, args.module)
        elif args.command == "render":
            text = browse.render(config, keys, args.subject, _section_two(config, keys, args))
        else:
            got = browse.retrieve(config, keys, args.subject)
            text = json.dumps(got, indent=2, sort_keys=True, ensure_ascii=False)
    except browse.BrowseError as error:
        print(f"code-atlas-wiki {args.command}: {error}", file=sys.stderr)
        return BROWSE_FAILED
    print(text)
    return OK


def _section_two(
    config: WikiConfig, keys: frozenset[str], args: argparse.Namespace
) -> dict[str, Any] | None:
    """``before-change``'s result for render, or None (said on stderr) when the graph is silent."""
    try:
        return before.before_change(config, keys, args.subject, strict=False)
    except before.BeforeChangeError as error:
        print(f"code-atlas-wiki render: section 2 has no graph answer: {error}", file=sys.stderr)
        return None


def _before(config: WikiConfig, keys: frozenset[str], subjects: list[str]) -> int:
    try:
        result = before.before_change(config, keys, subjects, strict=True)
    except before.BeforeChangeError as error:
        print(f"code-atlas-wiki before-change: {error}", file=sys.stderr)
        return BROWSE_FAILED
    lines = [*browse.before_lines(result), "", f"- `{browse.before_command(subjects)}`"]
    print("\n".join(lines))
    return OK


def _check_answer(config: WikiConfig, keys: frozenset[str]) -> int:
    try:
        data = sys.stdin.buffer.read(answer.MAX_BYTES + 1)
        checked = answer.check_bytes(config, keys, data)
    except (OSError, ValueError, AttributeError) as error:
        print(f"code-atlas-wiki check-answer: the answer cannot be read: {error}", file=sys.stderr)
        return BROWSE_FAILED
    except answer.AnswerError as error:
        print(f"code-atlas-wiki check-answer: {error}", file=sys.stderr)
        return BROWSE_FAILED
    if checked.problems:
        for problem in checked.problems[:50]:
            print(problem, file=sys.stderr)
        print(f"code-atlas-wiki check-answer: {len(checked.problems)} problem(s)", file=sys.stderr)
        return ANSWER_REFUSED
    print("checked " + ", ".join(f"{n} {kind}" for kind, n in checked.counts.items()))
    return OK


def run() -> None:
    for stream in (sys.stdout, sys.stderr):  # a Windows pipe would refuse or garble a title (516)
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    sys.exit(main())
