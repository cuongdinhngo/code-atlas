"""``redaction.mode: redact`` (514): sensitive values leave a ticket before anything is written.

The unit tables pin each category and every token that must survive; the CLI tests run the real
commands over 470's synthetic repo and index. Every name, number and secret is invented (R2.4).
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.test_wiki_anchor import World, _ticket, build_repo
from tests.test_wiki_code_only import _rows, _run, _written
from tests.wiki_scope_jira import FakeJira, issue
from tests.wiki_trackers import HIDDEN_KEYS, hide, jira_config
from wiki_kit import cli, github, harvest, jira, redact
from wiki_kit.anchor import tokens
from wiki_kit.config import CONFIG_NAME, ConfigError, WikiConfig, load_config
from wiki_kit.exclusion import ExclusionError
from wiki_kit.redact import Rules, _add_terms
from wiki_kit.shards import write_shard
from wiki_kit.ticket import HarvestError, ticket_problems

TERMS_FILE = "wiki/.sensitive-terms"
TERMS = (
    "# who and what\n\nperson: Zebulon Quill | Zeb\ncustomer: Acme Care\nsite: Hill House\n"
    "person: Jos\u00e9 N\u00fa\u00f1ez\nperson: \u7530\u4e2d\n"
)
HEALTH = {"name": "health-number", "regex": r"\b[A-Z]{3}[0-9]{4}\b"}


def _rules(terms: str = TERMS) -> Rules:
    pattern = (("health-number", re.compile(HEALTH["regex"])),)
    rules = Rules(re.compile(r"FIELD-[0-9]+"), pattern, has_terms=True)
    for number, line in enumerate(terms.splitlines(), start=1):
        if line and not line.startswith("#"):
            _add_terms(rules, line, f"line {number}")
    return rules


def _body(text: str, *people: str, source: str = "jira") -> str:
    row = _ticket("1", "t", text) | {"source": source}
    out = _rules().ticket(row, people).row
    again = _rules().ticket(out, people).row
    assert again == out, "a second pass over a redacted ticket changes nothing"
    assert redact.clean(_rules(), [out])
    return str(out["body"])


# --------------------------------------------------------------------------- each category

SECRET = "ghp_" + "Ab1" * 8
JWT = "eyJ" + "hbGciOiJI" + ".eyJzdWIi.c2ln"
KEY = "-----BEGIN " + "PRIVATE KEY-----\nAAAA\n-----END " + "PRIVATE KEY-----"

REPLACED = {
    "email": ("mail o'neil+x@example.org now", "mail [email] now"),
    "email in a url": ("?to=zq%40example.org", "?to=[email]"),
    "phone, international": ("call +44 20 7946 0000.", "call [phone]."),
    "phone, area code": ("(020) 7946 0000", "[phone]"),
    "phone after its word": ("mobile: 7946 0000", "mobile: [phone]"),
    "birth, slashes": ("DOB: 1/2/1950", "DOB: [date-of-birth]"),
    "birth, words": ("born on 3 March 1951", "born on [date-of-birth]"),
    "birth, field": ("date_of_birth=1950-01-02", "date_of_birth=[date-of-birth]"),
    "address": ("at 12 McAdam Street, Springfield 12345.", "at [address]."),
    "address, box": ("PO Box 12", "[address]"),
    "password": ("password: hunter, ok", "password: [credential], ok"),
    "password, said": ("the password is hunter22", "the password is [credential]"),
    "api key": ("api_key='zzz'", "api_key='[credential]'"),
    "bearer": ("Authorization: Bearer abcdefghijkl", "Authorization: Bearer [credential]"),
    "url login": ("https://zq:pw@example.org/x", "https://[credential]@example.org/x"),
    "email after a cut value": ("pwd=ab'zq@example.org", "pwd=[email]"),
    "known token": (f"use {SECRET}", "use [credential]"),
    "jwt": (f"use {JWT}", "use [credential]"),
    "private key": (f"{KEY} end", "[credential] end"),
    "title": ("Dr McAdam called. McAdam left", "Dr Person A called. Person A left"),
    "role word": ("Patient Mary Bell cannot. Bell's", "Patient Person A cannot. Person A's"),
    "role label": ("resident name: Bob Li; Li paid", "resident name: Person A; Person A paid"),
    "two people": ("Mr Bell and Mrs Fox, Mr Bell", "Mr Person A and Mrs Person B, Mr Person A"),
    "own pattern": ("ABC1234 and `ABC1234`", "[health-number] and `[health-number]`"),
    "term, by one word": ("Zebulon Quill left. Quill", "Person A left. Person A"),
    "term, any case": ("ZEBULON QUILL, zeb", "Person A, Person A"),
    "term, joined": ("ZebulonQuill zebulon.quill", "Person A Person A"),
    "term, accents": ("Jose\u0301 Nu\u0301n\u0303ez", "Person A"),
    "term, no spaces": ("\u7530\u4e2d\u3055\u3093", "Person A\u3055\u3093"),
    "term in a path": ("see src/acme_care/Orders.php ok", "see Customer A ok"),
    "term in a class": ("AcmeCareSync fails", "Customer A fails"),
    "term in a url": ("(https://x.test/hill-house/1)", "(Site A)"),
    "term over a word": ("Zebra zebulonite", "Zebra zebulonite"),
    "a raw placeholder": ("Person A met Zeb", "Person A met Person B"),
}


@pytest.mark.parametrize("name", sorted(REPLACED))
def test_a_sensitive_value_is_replaced(name: str) -> None:
    text, want = REPLACED[name]
    assert _body(text) == want


CODE = [
    "src/Mail/Patient.php:12-30 calls \\App\\Orders::place and $this->getToken()",
    "FIELD-0400123456 FIELD-12 0a1b2c3d4e 3f786850e387550fdab836ed7e6dc881de23001b",
    "v1.2.3 10.0.26200.1234 lodash@4.17.21 git@example.org:o/r.git",
    "2026-03-04 04-03-2026 12345678 550e8400-e29b-41d4-a716-446655440000",
    "Client OrderService fails for patient_id; Client Portal, client ID, Resident Details",
    "`Order` and `patient_name`; token: src/Auth.php; $token = $this->getToken()",
    "password is wrong; `@Inject`; 200 ms Delay; DR Site; MS SQL",
]


@pytest.mark.parametrize("text", CODE)
def test_code_and_plain_words_come_through(text: str) -> None:
    assert _body(text) == text
    assert _body(text, source="github") == text


def test_people_the_tracker_names_are_found_in_the_text() -> None:
    assert _body("@Mary Bell (She) said Bell; bell", "@Mary Bell") == (
        "@Person A (She) said Person A; bell"
    )
    said = "ping @mbell-1 and @fox. mbell-1 said `@fox` @scope/pkg"
    want = "ping @Person A and @Person B. Person A said `@fox` @scope/pkg"
    assert _body(said, "mbell-1", source="github") == want


def test_a_mention_by_name_and_a_listed_term_are_one_person() -> None:
    assert _body("Zeb, then Mr Quill, then Zebulon Quill") == (
        "Person A, then Mr Person A, then Person A"
    )


def test_one_value_has_one_placeholder_in_every_field() -> None:
    row = _ticket("1", "Zeb cannot pay", "Mr Bell asked Zeb")
    row |= {
        "labels": ["acme-care", "zeb"],
        "comments": [{"created": row["created"], "body": "Bell and Zeb"}],
        "changelog": [{"at": row["created"], "field": "title", "from": "Bell", "to": "Zeb"}],
        "type": "Hill House",
        "state": "With Zeb, password: x",
    }
    out = _rules().ticket(row).row
    assert (out["title"], out["body"]) == ("Person A cannot pay", "Mr Person B asked Person A")
    assert out["comments"][0]["body"] == "Person B and Person A"
    assert out["labels"] == ["Customer A", "Person A"]
    assert (out["changelog"][0]["from"], out["changelog"][0]["to"]) == ("Person B", "Person A")
    assert (out["type"], out["state"]) == ("Site A", "With Person A, password: x"), "terms only"
    assert all(out[name] == row[name] for name in ("id", "url", "created"))
    assert ticket_problems(out) == []


def test_past_26_people_a_number_follows() -> None:
    names = [f"Q{chr(97 + n // 26)}{chr(97 + n % 26)}zy" for n in range(28)]
    said = _body(" ".join(f"Mr {name}." for name in names))
    assert said.endswith("Mr Person Z. Mr Person 27. Mr Person 28.")


def test_long_text_is_read_in_linear_time() -> None:
    pieces = ("a", "1 ", "a-", "a'", "Aa ", "a_", "a/", "0 ", "a\\", "eyJ.", "a@", "Mr Bell ")
    for piece in pieces:
        _rules().ticket(_ticket("1", "t", piece * (30_000 // len(piece))))


# --------------------------------------------------------------------------- through the CLI

TEXT = (
    "Dr McAdam (zq@example.org, +44 20 7946 0000) says `cancel` fails for Zebulon Quill, "
    "number ABC1234, see src/legacy.php"
)
RAW = ("mcadam", "zq@example", "7946", "zebulon", "quill", "abc1234", "acme")


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> World:
    return build_repo(tmp_path_factory.mktemp("redact") / "repo")


@pytest.fixture
def world(built: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    root = tmp_path / "repo"
    subprocess.run(["cp", "-a", str(built.root), str(root)], check=True)
    rows = [_ticket("1", "Acme Care orders", TEXT), _ticket("6", "Other", "`place` is slow")]
    rows[0]["comments"] = [{"created": rows[0]["created"], "body": "McAdam: Zebulon knows"}]
    monkeypatch.setitem(harvest.FETCHERS, "github", lambda config: [dict(r) for r in rows])
    return built._replace(root=root)


def _config(root: Path, mode: str = "redact", terms: str | None = TERMS, **rules: Any) -> None:
    rules = {"mode": mode, **rules}
    if mode == "redact":
        rules.setdefault("patterns", [HEALTH])
        if terms is not None:
            rules["terms_file"] = TERMS_FILE
    raw = {
        "schema_version": 2,
        "tracker": {"kind": "github", "project": "example-org/example-repo"}
        | {"key_pattern": "#([0-9]+)"},
        "redaction": rules,
    }
    (root / CONFIG_NAME).write_text(json.dumps(raw), encoding="utf-8")
    hide(root)
    if terms is not None:
        hide(root, path=TERMS_FILE)
        (root / TERMS_FILE).write_text(terms, encoding="utf-8")


def _held(root: Path) -> list[str]:
    """The raw values left in what the kit wrote; the terms file itself is the person's."""
    text = "\n".join(
        p.read_text(encoding="utf-8")
        for p in sorted((root / "wiki").rglob("*"))
        if p.is_file() and p != root / TERMS_FILE
    ).lower()
    return [value for value in RAW if value in text]


def _pipeline(root: Path) -> None:
    for command in ("harvest", "anchor", "records", "fit"):
        assert _run(root, command) == cli.OK, command


def test_no_raw_value_is_written_or_printed(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    _config(world.root)
    _pipeline(world.root)
    assert _held(world.root) == []
    printed = capsys.readouterr()
    assert not [v for v in RAW if v in (printed.out + printed.err).lower()]
    assert "redacted: customer 1, email 1, health-number 1, person 4, phone 1\n" in printed.out
    assert printed.out.count("does not guarantee removal") == 2, "harvest and fit state the limit"
    row = _rows(world.root, "tickets")["1"]
    assert row["title"] == "Customer A orders"
    assert set(tokens(row)) == {"cancel", "src/legacy.php"}, "what anchor reads is still there"
    assert _rows(world.root, "anchors")["1"]["named"] == ["\\App\\Orders::cancel", "src/legacy.php"]
    before = _written(world.root)
    _pipeline(world.root)
    assert _written(world.root) == before, "same input, same bytes"


def test_turning_it_on_cleans_what_older_runs_wrote(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    _config(world.root, mode="off", terms=None)
    _pipeline(world.root)
    base = {"schema_version": 1, "ticket": "1", "module": "src", "anchors": ["src/orders.php"]}
    good = base | {"id": "1/1", "fact": "McAdam reported it.", "quote": "for Zebulon Quill"}
    lost = base | {"id": "1/2", "fact": "f", "quote": "Zebulon Quill never said this"}
    shard = world.root / "wiki" / "fragments" / "2026-03.jsonl"
    write_shard(world.root, shard, [good, lost])
    assert {"zebulon", "acme", "mcadam"} <= set(_held(world.root))
    _config(world.root)
    capsys.readouterr()
    for command in ("anchor", "records", "fit", "lint"):
        assert _run(world.root, command) not in (cli.OK, cli.BAD_CONFIG)
        assert "run `code-atlas-wiki harvest` first" in capsys.readouterr().err
    assert _run(world.root, "harvest") == cli.OK
    out = capsys.readouterr().out
    assert _held(world.root) == [], "anchors, records and fragments, before they are rebuilt"
    assert "note: removed 1 fragment(s) whose quote is not in the redacted text" in out
    assert "note: earlier commits and an existing code-atlas index may still hold" in out
    kept = _rows(world.root, "fragments")["1/1"]
    assert (kept["fact"], kept["quote"]) == ("Person A reported it.", "for Person B")


@pytest.mark.parametrize("change", ["term", "pattern"])
def test_a_changed_rule_needs_a_new_harvest(
    world: World, change: str, capsys: pytest.CaptureFixture[str]
) -> None:
    _config(world.root, terms="site: Hill House\n")
    _pipeline(world.root)
    assert "acme" in _held(world.root)
    if change == "term":
        _config(world.root)
    else:
        _config(world.root, terms="site: Hill House\n", patterns=[HEALTH | {"name": "other"}])
    capsys.readouterr()
    for command in ("anchor", "records", "fit", "weekly", "lint", "stale"):
        assert _run(world.root, command) not in (cli.OK, cli.BAD_CONFIG)
        printed = capsys.readouterr()
        assert "run `code-atlas-wiki harvest` first" in printed.err
        assert "acme" not in (printed.out + printed.err).lower()
    assert _run(world.root, "harvest") == cli.OK
    assert ("acme" in _held(world.root)) is (change == "pattern")
    _pipeline(world.root)


def test_a_cut_harvest_leaves_nothing_to_trust(
    world: World, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _config(world.root)
    _pipeline(world.root)

    def cut(*args: Any) -> None:
        raise HarvestError("cut")

    monkeypatch.setattr(harvest, "_carry", cut)
    assert _run(world.root, "harvest") == cli.HARVEST_FAILED
    assert _run(world.root, "fit") == cli.REPORT_FAILED
    assert "harvest` first" in capsys.readouterr().err


def test_without_a_terms_file_it_runs_and_says_what_it_misses(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    _config(world.root, terms=None)
    assert _run(world.root, "harvest") == cli.OK
    assert f"note: {redact.NO_TERMS}" in capsys.readouterr().out


def test_lint_and_show_refuse_a_page_with_a_value(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    _config(world.root)
    _pipeline(world.root)
    page = world.root / "wiki" / "pages" / "src.md"
    page.parent.mkdir()
    front = f"---\nmodule: src\nrevision: {world.head}\ntickets: []\nkit: 0\n---\n"
    page.write_text(f"{front}Zeb asked, src/orders.php:2.\n", encoding="utf-8")
    capsys.readouterr()
    assert _run(world.root, "lint") == cli.LINT_FAILED
    assert "wiki/pages/src.md:7 sensitive" in capsys.readouterr().out.splitlines()
    assert _run(world.root, "show", "src") == cli.BROWSE_FAILED
    err = capsys.readouterr().err
    assert "holds a sensitive value" in err and "Zeb" not in err
    page.write_text(f"{front}Sync is in src/acme_care/sync.php:2.\n", encoding="utf-8")
    assert _run(world.root, "show", "src") == cli.OK, "a path is the code's own name"


# --------------------------------------------------------------------------- the terms file


def test_the_terms_file_is_held_to_the_hidden_keys_rule(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    root = world.root
    _config(root)
    exclude = root / ".git" / "info" / "exclude"
    rules = exclude.read_text(encoding="utf-8")
    exclude.write_text(rules.replace(f"/{TERMS_FILE}\n", ""), encoding="utf-8")
    assert _run(root, "config") == cli.EXCLUSION_FAILED
    assert "not gitignored" in capsys.readouterr().err
    exclude.write_text(rules, encoding="utf-8")
    subprocess.run(["git", "add", "-f", TERMS_FILE], cwd=root, check=True)
    assert _run(root, "harvest") == cli.EXCLUSION_FAILED
    assert "is tracked by git" in capsys.readouterr().err
    subprocess.run(["git", "rm", "-q", "--cached", TERMS_FILE], cwd=root, check=True)
    (root / TERMS_FILE).unlink()
    assert _run(root, "harvest") == cli.EXCLUSION_FAILED
    assert "no terms file" in capsys.readouterr().err
    assert not (root / "wiki" / "tickets").exists()


BAD_TERMS = {
    "no kind": ("Zebulon Quill", "line 1: expected"),
    "an unknown kind": ("# x\nplanet: Zebulon", "line 2: expected"),
    "one letter": ("person: Z", "line 1: a name needs"),
    "an empty name": ("person: Zebulon |", "line 1: a name needs"),
    "a placeholder": ("site: Site B", "line 1: a name reads like"),
    "the project": ("customer: Example-Org", "part of tracker.project"),
}


@pytest.mark.parametrize("name", sorted(BAD_TERMS))
def test_a_bad_term_is_refused_by_line_never_by_value(tmp_path: Path, name: str) -> None:
    text, want = BAD_TERMS[name]
    _config(tmp_path, terms=text)
    with pytest.raises(ExclusionError, match=re.escape(want)) as raised:
        redact.load(load_config(tmp_path))
    assert "Zebulon" not in str(raised.value) and "Site B" not in str(raised.value)


BAD_RULES: dict[str, tuple[dict[str, Any], str]] = {
    "terms with off": ({"mode": "off", "terms_file": "x"}, "terms_file: read only with mode"),
    "patterns with code-only": ({"mode": "code-only", "patterns": [HEALTH]}, "patterns: read only"),
    "a path outside": ({"mode": "redact", "terms_file": "../x"}, "terms_file: '../x' must be"),
    "one file for both": ({"mode": "redact", "terms_file": HIDDEN_KEYS}, "is paths.exclude_file"),
    "a taken name": ({"mode": "redact", "patterns": [HEALTH | {"name": "email"}]}, "is taken"),
    "a name twice": ({"mode": "redact", "patterns": [HEALTH, HEALTH]}, "is taken"),
    "a bad regex": ({"mode": "redact", "patterns": [HEALTH | {"regex": "("}]}, "not a regular"),
    "an empty match": ({"mode": "redact", "patterns": [HEALTH | {"regex": "x*"}]}, "empty text"),
}


@pytest.mark.parametrize("name", sorted(BAD_RULES))
def test_a_bad_rule_is_refused_with_the_config(tmp_path: Path, name: str) -> None:
    rules, want = BAD_RULES[name]
    _config(tmp_path, mode="off", terms=None)
    raw = json.loads((tmp_path / CONFIG_NAME).read_text(encoding="utf-8")) | {"redaction": rules}
    (tmp_path / CONFIG_NAME).write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match=re.escape(want)):
        load_config(tmp_path)


# --------------------------------------------------------------------------- the adapters


def _redacting(config: WikiConfig) -> WikiConfig:
    path = config.root / CONFIG_NAME
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw |= {"schema_version": 2, "redaction": {"mode": "redact"}}
    path.write_text(json.dumps(raw), encoding="utf-8")
    return load_config(config.root)


def test_jira_names_people_in_memory_only(tmp_path: Path) -> None:
    mention = {"type": "mention", "attrs": {"text": "@Mary Bell", "id": "7"}}
    said = {"type": "text", "text": " asked Fox"}
    body = {"type": "doc", "content": [{"type": "paragraph", "content": [mention, said]}]}
    comments = [
        {"created": "2026-03-04T05:06:07.000+0000", "body": body, "author": author}
        for author in (
            {"displayName": "Ann Fox", "accountType": "atlassian"},
            {"displayName": "Deploy Robot", "accountType": "app"},
        )
    ]
    block = {"comments": comments, "total": 2}
    tracker = FakeJira(issue("EXAMPLE-1", description=body, comment=block))
    config = jira_config(tmp_path)
    assert jira.fetch_tickets(config, tracker).people == {}, "off reads no name"
    got = jira.fetch_tickets(_redacting(config), tracker)
    assert got.people == {"EXAMPLE-1": frozenset({"@Mary Bell", "Ann Fox"})}
    assert "Ann Fox" not in json.dumps(list(got)), "an author is never part of a ticket"
    rules = redact.load(load_config(tmp_path))
    assert rules is not None
    row = rules.ticket(got[0], got.people["EXAMPLE-1"]).row
    assert row["body"] == "@Person A asked Person B"


def test_a_caption_is_redacted_like_a_paragraph(tmp_path: Path) -> None:
    inline = [
        {"type": "mention", "attrs": {"text": "@Mary Bell", "id": "7"}},
        {"type": "text", "text": " wrote to ann@" + "example.org; Bell agreed"},
    ]
    config = _redacting(jira_config(tmp_path))
    rules = redact.load(config)
    assert rules is not None
    bodies = []
    for block in (
        {"type": "paragraph", "content": inline},
        {"type": "mediaSingle", "content": [{"type": "caption", "content": inline}]},
    ):
        tracker = FakeJira(issue("EXAMPLE-1", description={"type": "doc", "content": [block]}))
        got = jira.fetch_tickets(config, tracker)
        assert got.people == {"EXAMPLE-1": frozenset({"@Mary Bell"})}
        bodies.append(rules.ticket(got[0], got.people["EXAMPLE-1"]).row["body"])
    assert bodies == ["@Person A wrote to [email]; Person A agreed"] * 2


def test_github_logins_leave_bots_out() -> None:
    nodes = [
        {"user": {"login": "mbell-1", "type": "User"}},
        {"user": {"login": "deploy[bot]", "type": "Bot"}},
        {"user": None},
    ]
    assert github._logins(nodes) == {"mbell-1"}
