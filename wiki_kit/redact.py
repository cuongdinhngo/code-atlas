"""``redaction.mode: redact``: sensitive values become placeholders before a row is written (514).

Terms the repo lists, then credentials and email, always win; the other patterns and the names
found leave code tokens alone. The map from a placeholder to its value lives for one ticket, in
memory. What is covered and what is not: ``docs/wiki-standard/redaction.md``.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from itertools import product
from typing import Any, NamedTuple

from wiki_kit.anchor import _CAMEL, _NAME, _PATH, _QUALIFIED, _SNAKE, _TICK, _URL
from wiki_kit.config import BUILT_IN_CATEGORIES, WikiConfig
from wiki_kit.exclusion import ExclusionError, private_bytes
from wiki_kit.stale import _outside_fences

LIMIT = (
    "redact lowers the risk and does not guarantee removal: patterns cannot find every name "
    "written in free text. Use code-only for data that must not be stored"
)
NO_TERMS = (
    "no redaction.terms_file: only names after a title or a role word, mentions and comment "
    "authors are looked for"
)
KINDS = {"person": "Person", "customer": "Customer", "site": "Site"}
PERSON = "person"

# --------------------------------------------------------------------------- patterns

_EMAIL = re.compile(
    r"(?<![\w.+%-])(?!git@)(?:[\w.+%-]{1,64}['’]){0,2}[\w.+%-]{1,64}(?:@|%40)"
    r"(?:[\w-]+\.)+[^\W\d_]{2,}(?!\w)"
)
_SECRET_WORD = (
    r"(?:passwords?|passwd|pwd|passcode|passphrase|secrets?|tokens?|credentials?|signature|sig|pin"
    r"|(?:api|access|secret|private|client|auth)[ _-]?(?:key|token|secret)s?)"
)
# Each with the group that holds the value; the words around it stay.
_CREDENTIALS = (
    re.compile(r"(-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*-----|\Z))", re.S),
    re.compile(r"\b(eyJ[\w-]{8,}\.[\w-]+(?:\.[\w-]*)?)"),
    re.compile(
        r"\b((?:gh[pousr]_|github_pat_|glpat-|xox[abeoprs]-|sk[-_]|pk_live_|AKIA|ASIA|AIza|ATATT)"
        r"[\w=-]{12,})"
    ),
    re.compile(r"(?i)\b(?:bearer|basic)[ \t]+([\w.~+/=-]{12,})"),
    re.compile(r"(?i)\b[a-z][a-z0-9+.-]{0,20}://([^\s/:@]+:[^\s/@]+)(?=@)"),
    re.compile(
        rf"(?i)(?<![^\W_]){_SECRET_WORD}[\"'`]?[ \t]*(?:=>|:(?!:)|=(?!=))[ \t]*[\"'`]?"
        r"(?!\[)([^\s,;&\"'`<>()\]]+)"
    ),
    re.compile(rf"(?i)(?<![^\W_]){_SECRET_WORD} is[ \t]+[\"'`]?(?=\S*\d)([^\s,;\"'`<>()\]]{{6,}})"),
)
# `token: src/Auth.php` and `$token = $this->getToken()` name code; a secret may hold a slash.
_CODE_VALUE = re.compile(
    r"\\?\$?(?:[A-Za-z_]\w*(?:(?:::|\\|->)[A-Za-z_]\w*)+"
    r"|[A-Za-z_./-]+/[A-Za-z_]+\.[a-z]{2,4}(?![\w/+=-]))"
)
_PHONE = re.compile(
    r"(?<![\w./#+-])(?:\+\d{1,3}[ \xa0.-]?(?:\(0?\d{1,4}\)[ \xa0.-]?)?\d{1,4}"
    r"(?:[ \xa0.-]?\d{2,4}){1,4}"
    r"|\(?0\d{1,4}\)?(?:[ \xa0.-]?\d{2,4}){2,4}"
    r"|\(?\d{3}\)?[ \xa0.-]\d{3}[ \xa0.-]\d{4})(?![.-]?\w)"
)
_CALLED = re.compile(
    r"(?i)(?<!\w)(?:phone|mobile|cell|tel|telephone|fax|ph)(?: ?(?:no|number))?[.:]{0,2}[ \t]*"
    r"((?:\d[ \xa0.-]?){5,14}\d)(?!\w)"
)
_DAY_FIRST = re.compile(r"\d{1,2}[ .-]\d{1,2}[ .-]\d{4}")
_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
_BIRTH = re.compile(
    r"(?i)(?<!\w)(?:dob|d\.o\.b\.?|date[ _]of[ _]birth|birth[ _]?da(?:te|y)|born)(?![^\W_])"
    r"[^\n\d]{0,20}?"
    rf"(\d{{4}}[-/.]\d{{1,2}}[-/.]\d{{1,2}}|\d{{1,2}}[-/. ]\d{{1,2}}[-/. ]\d{{2,4}}"
    rf"|\d{{1,2}}(?:st|nd|rd|th)?[ -]{_MONTH}[ ,-]*\d{{2,4}}"
    rf"|{_MONTH} \d{{1,2}}(?:st|nd|rd|th)?,? \d{{4}}"
    r"|(?:19|20)\d{2})(?!\w)"
)
_CAPITAL = r"[A-Z][A-Za-z'’-]*"
_ADDRESS = re.compile(
    r"(?<![\w./-])(?:(?:Unit|Flat|Apt|Apartment|Suite|Level) \w{1,5},? )?"
    rf"\d{{1,5}}[A-Za-z]?(?:[/-]\d{{1,5}})? (?:{_CAPITAL} ){{1,4}}"
    r"(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Drive|Dr|Court|Ct|Crescent|Cres|Close|Terrace|Tce"
    r"|Parade|Pde|Highway|Hwy|Boulevard|Blvd|Way|Square|Grove)(?!\w)\.?"
    rf"(?:,? {_CAPITAL}){{0,3}}(?:,? \d{{4,6}}(?:-\d{{4}})?(?!\w))?"
)
_POST_BOX = re.compile(r"(?i)(?<!\w)p\.?[ ]?o\.?[ ]?box \d+")

# --------------------------------------------------------------------------- names in the text

_TITLE = re.compile(r"(?<!\w)(?:Mr|Mrs|Ms|Miss|Mx|Dr|Prof|Sir|Madam|mr|mrs)\b\.?[ \t\xa0]+")
_ROLE = re.compile(
    r"(?i)(?<!\w)(?:(?:resident|patient|client)(?:['’]?s)?(?:[ \t](?:full |first |last )?name)?"
    r"|(?:first|last|full|given|family|middle|preferred)[ _]?name|surname)"
    r"[\"']?(?:[ \t](?:is|called|named))?[ \t]*[:=,-]?[ \t\xa0]+[\"']?"
)
_WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")
_GAP = re.compile(r"\.?[ \t\xa0]+")
_PARTICLES = frozenset("al bin da de del der di dos du el la le van von".split())
# A capitalised camel word that is a surname, not a class: only believed after a role word.
_SURNAME = re.compile(r"^(?:Mc|Mac|De|Di|La|Le|Fitz|Van|Von|O)[A-Z][a-z]+$")
# Capitalised words that follow "client" or fill a bot's display name, and are nobody's name.
_COMMON = frozenset(
    """a access account accounts action active actual add added address admin after all allergies
    am an and api app application appointment appointments are as assessment assistant at
    automation be before bill billing blank board bot bug build button by call can cannot care
    charge charges chart class code company configuration contact create created data database
    date db default delete deleted demographics detail details did do document documents does
    edit email empty error errors expected experience export facing fails feature field fields
    file files fix folder for form forms from get go group groups guide had has have header he
    history home how html http https id ids if import in index info information interface
    invoice invoices is issue it json key label last layer level library list lists log login
    management manager master meeting menu merge message messages missing mobile model module
    must name names new no not note notes null number of ok old on or order orders page pages
    panel payment payments portal process product profile project query record records reference
    registration release reminder report reports request requests required requirements response
    role root safety scheduler schema screen search secret see select service services session
    settings should side sign so software sql status step steps story summary support system
    systems tab table task team test testing that the then there these this to token tool tools
    type types ui up update updated url us user users validation value version view views visit
    was we web website when where which who will with workflow you zone""".split()
)

# --------------------------------------------------------------------------- matching words

_RUN = re.compile(r"[^\W_]+")
_JOIN = re.compile(r"[\s._'’/\\-]{0,3}")
_CASELESS = re.compile(r"[^\W\d_]")


class _Part(NamedTuple):
    start: int
    end: int
    text: str


def _split(text: str, start: int = 0) -> Iterator[_Part]:
    """``AcmeSync2`` as ``acme``, ``sync``, ``2``: one part per hump, letter run or digit run."""
    at = 0
    for i in range(1, len(text) + 1):
        if i < len(text):
            before, here = text[i - 1], text[i]
            hump = here.isupper() and (
                before.islower() or (before.isupper() and text[i + 1 : i + 2].islower())
            )
            if not hump and before.isdigit() == here.isdigit():
                continue
        yield _Part(start + at, start + i, text[at:i].casefold())
        at = i


def _parts(text: str) -> list[_Part]:
    """Every part, and every whole run that splits into several, by position."""
    out = []
    for run in _RUN.finditer(text):
        split = list(_split(run.group(0), run.start()))
        out += split
        if len(split) > 1:
            out.append(_Part(run.start(), run.end(), run.group(0).casefold()))
    return sorted(out)


class _Index:
    """Literal words to a key, found whole at any case and across ``.``, ``_``, ``-`` or a hump."""

    def __init__(self) -> None:
        self._first: dict[str, list[tuple[tuple[str, ...], Any, bool]]] = {}
        self._inside: list[tuple[str, Any]] = []

    def add(self, term: str, key: Any, capital: bool = False) -> None:
        runs = [run.group(0) for run in _RUN.finditer(term)]
        ways = [
            {(run.casefold(),), tuple(part.text for part in _split(run))} for run in runs[:6]
        ]
        forms = {tuple(p for way in chosen for p in way) for chosen in product(*map(sorted, ways))}
        forms = {form + tuple(r.casefold() for r in runs[6:]) for form in forms}
        forms.add(("".join(runs).casefold(),))
        for form in sorted(forms):
            held = self._first.setdefault(form[0], [])
            if (form, key, capital) not in held:  # a name said often is still looked for once
                held.append((form, key, capital))
        spaceless = any(c.lower() == c.upper() for c in _CASELESS.findall(term))
        if spaceless and (term, key) not in self._inside:
            self._inside.append((term, key))  # a script without capitals may not space its words

    def find(self, text: str) -> Iterator[tuple[int, int, Any]]:
        parts = _parts(text) if self._first else []
        at: dict[int, list[_Part]] = {}
        for part in parts:
            at.setdefault(part.start, []).append(part)
        for part in parts:
            for form, key, capital in self._first.get(part.text, ()):
                if capital and not text[part.start].isupper():
                    continue
                end = self._end(text, at, part.end, form[1:])
                if end is not None:
                    yield part.start, end, key
        for term, key in self._inside:
            start = text.find(term)
            while start >= 0:
                yield start, start + len(term), key
                start = text.find(term, start + 1)

    @staticmethod
    def _end(
        text: str, at: Mapping[int, list[_Part]], end: int, rest: Sequence[str]
    ) -> int | None:
        for word in rest:
            gap = _JOIN.match(text, end)
            start = gap.end() if gap else end
            found = [part.end for part in at.get(start, ()) if part.text == word]
            if not found:
                return None
            end = found[0]
        return end


# --------------------------------------------------------------------------- the rules


class _Span(NamedTuple):
    start: int
    end: int
    kind: str  # a category, or one of KINDS
    key: Any = None  # which person, customer or site


class _Token(NamedTuple):
    start: int
    end: int
    bare: bool  # one plain word a sensitive value may be, never a path, a key or a commit


@dataclass
class Rules:
    """The checked rules of one config; ``ticket`` gives the redactor of one ticket."""

    key_pattern: re.Pattern[str]
    patterns: tuple[tuple[str, re.Pattern[str]], ...] = ()
    has_terms: bool = False
    terms: _Index = field(default_factory=_Index)
    people: list[tuple[str, ...]] = field(default_factory=list)  # each listed person's names

    def __post_init__(self) -> None:
        names = "|".join([*BUILT_IN_CATEGORIES, *(re.escape(name) for name, _ in self.patterns)])
        shown = r"\b(Person|Customer|Site) ([A-Z]|[1-9]\d{1,4})\b"
        self.mask = re.compile(rf"{shown}|\[(?:{names})\]")

    def masks(self, text: str) -> list[tuple[int, int]]:
        return [match.span() for match in self.mask.finditer(text)]

    def tokens(self, text: str) -> list[_Token]:
        """What ``anchor`` may read as code, a ticket key, a commit or a version."""
        out = [_Token(*m.span(), False) for m in self.key_pattern.finditer(text) if m.group(0)]
        for pattern in (_PATH, _QUALIFIED, _SHA):
            out += [_Token(*m.span(), False) for m in pattern.finditer(text)]
        for pattern in (_SNAKE, _CAMEL, _VERSION):
            out += [_Token(*m.span(), True) for m in pattern.finditer(text)]
        out += [_Token(*m.span(1), True) for m in _TICK.finditer(text) if _NAME.fullmatch(m[1])]
        return out

    def term_spans(self, text: str, tokens: Iterable[_Token]) -> list[_Span]:
        """Each listed term, widened to the code token or url that holds it."""
        wide = [(t.start, t.end) for t in tokens]
        wide += [(m.start(), m.start() + len(_trim(m.group(0)))) for m in _URL.finditer(text)]
        out = []
        for start, end, (kind, key) in self.terms.find(text):
            for low, high in wide:
                if low < end and start < high:
                    start, end = min(start, low), max(end, high)
            out.append(_Span(start, end, kind, key))
        return out

    def holds_term(self, text: str) -> bool:
        """Whether a stored text holds a listed term, beside the placeholders."""
        masks = self.masks(text)
        return any(not _touches(s, e, masks) for s, e, _ in self.terms.find(text))

    def sensitive(self, text: str) -> bool:
        """Whether written prose holds what ``redact`` would replace, names aside.

        A term inside a path or a symbol is the code's own name, which the wiki may cite.
        """
        masks, tokens = self.masks(text), self.tokens(text)
        spans = [*_secrets(text), *self._pattern_spans(text, tokens)]
        code = [(t.start, t.end) for t in tokens]
        for start, end, (kind, key) in self.terms.find(text):
            if not any(low <= start and end <= high for low, high in code):
                spans.append(_Span(start, end, kind, key))
        return any(not _touches(s.start, s.end, masks) for s in spans)

    def _pattern_spans(self, text: str, tokens: Sequence[_Token]) -> list[_Span]:
        found = [_Span(*m.span(1), "date-of-birth") for m in _BIRTH.finditer(text)]
        found += [_Span(*m.span(1), "phone") for m in _CALLED.finditer(text)]
        for match in _PHONE.finditer(text):
            digits = sum(c.isdigit() for c in match.group(0))
            if 8 <= digits <= 15 and not _DAY_FIRST.fullmatch(match.group(0)):
                found.append(_Span(*match.span(), "phone"))
        for address in (_ADDRESS, _POST_BOX):
            found += [_Span(*m.span(), "address") for m in address.finditer(text)]
        for name, pattern in self.patterns:
            found += [_Span(*m.span(), name) for m in pattern.finditer(text) if m.group(0)]
        return [span for span in found if _spares(span, tokens)]

    def ticket(
        self, row: Mapping[str, Any], people: Iterable[str] = (), counts: Counter[str] | None = None
    ) -> Redactor:
        return Redactor(self, row, people, Counter() if counts is None else counts)


_SHA = re.compile(r"(?<!\w)(?:(?=\d*[a-f])(?=[a-f]*\d)[0-9a-f]{7,40}|\d{40})(?!\w)")
_VERSION = re.compile(r"(?<![\w.])v?\d+(?:\.\d+){1,3}(?:-[A-Za-z][\w.]*)?(?![\w.]*\w)")


def _trim(url: str) -> str:
    return url.rstrip(").,;:>]}\"'`")


def _touches(start: int, end: int, spans: Iterable[tuple[int, int]]) -> bool:
    return any(low < end and start < high for low, high in spans)


def _spares(span: _Span, tokens: Iterable[_Token]) -> bool:
    """Whether ``span`` leaves code whole: it may take a bare word whole, never cut into one."""
    return all(
        token.bare and span.start <= token.start and token.end <= span.end
        for token in tokens
        if token.start < span.end and span.start < token.end
    )


def _secrets(text: str) -> list[_Span]:
    out = [
        _Span(*m.span(1), "credential")
        for pattern in _CREDENTIALS
        for m in pattern.finditer(text)
        if not _CODE_VALUE.match(text, m.start(1))
    ]
    # The end of `user:secret@host` reads like an address; the login already covers it.
    logins = [(s.start, s.end) for s in out if text[s.end : s.end + 1] == "@"]
    mails = [m.span() for m in _EMAIL.finditer(text)]
    held = [span for span in mails if any(a <= span[0] < b < span[1] for a, b in logins)]
    return out + [_Span(*span, "email") for span in mails if span not in held]


# --------------------------------------------------------------------------- one ticket


def _name_words(text: str, at: int, title: bool) -> tuple[int, int] | None:
    """The span of up to four name words at ``at``; None when what follows is no name."""
    first = last = None
    count = 0
    while count < 4 and (match := _WORD.match(text, at)):
        word = re.sub(r"['’]s$", "", match.group(0))
        if count and word in _PARTICLES:
            pass
        elif not word[0].isupper() or (not (title and not count) and word.casefold() in _COMMON):
            break
        elif not title and not count and _not_a_name(text, match):
            break
        else:
            first, last = match.start() if first is None else first, match.start() + len(word)
        count += 1
        if len(word) != len(match.group(0)):
            break
        gap = _GAP.match(text, match.end())
        if gap is None or (gap.group(0)[0] == "." and len(word) > 1):
            break
        at = gap.end()
    return None if first is None or last is None else (first, last)


def _not_a_name(text: str, match: re.Match[str]) -> bool:
    """After a role word: an acronym, or a word that is part of a code token."""
    word = match.group(0)
    if word.isupper() and 1 < len(word) < 4:
        return True
    if text[match.end() : match.end() + 1] in ("_", "\\", "(") or text[match.end() :][:2] in (
        "::",
        "->",
    ):
        return True
    return _CAMEL.fullmatch(word) is not None and _SURNAME.match(word) is None


class Redactor:
    """Redacts the texts of one ticket: the same value gets the same placeholder in all of them."""

    def __init__(
        self, rules: Rules, row: Mapping[str, Any], people: Iterable[str], counts: Counter[str]
    ) -> None:
        self._rules, self._counts = rules, counts
        self._github = row.get("source") == "github"
        self._people = [frozenset(_lower(n) for n in names) for names in rules.people]
        self._names = _Index()
        self._mentions: dict[str, int] = {}
        self._given: dict[tuple[str, Any], str] = {}
        texts = [unicodedata.normalize("NFC", text) for text in _texts(row)]
        self._used = {m.group(0) for text in texts for m in rules.mask.finditer(text)}
        found = [key for text in texts for _, _, key in rules.terms.find(text)]
        listed = {key for kind, key in found if kind == PERSON}
        for key in sorted(listed):
            for name in rules.people[key]:
                self._learn(name, key)
        for name in sorted(people):
            self._learn(unicodedata.normalize("NFC", name))
        for text in texts:
            for start, end in self._cued(text):
                self._learn(text[start:end])
        self.row = self._row(row)

    # ---- who is in this ticket

    def _cued(self, text: str) -> list[tuple[int, int]]:
        masks = self._rules.masks(text)
        out = []
        for cue, title in ((_TITLE, True), (_ROLE, False)):
            for match in cue.finditer(text):
                found = _name_words(text, match.end(), title)
                if found and not _touches(*found, masks):
                    out.append(found)
        return sorted(out)

    def _person(self, words: frozenset[str]) -> int:
        """The person these words name: one met under a shorter or longer form, or a new one."""
        for number, names in enumerate(self._people):
            if any(words <= name or name <= words for name in names):
                self._people[number] = names | {words}
                return number
        self._people.append(frozenset({words}))
        return len(self._people) - 1

    def _learn(self, name: str, known: int | None = None) -> None:
        """Look for ``name`` in every text, and for each of its words where it has a capital."""
        name = re.sub(r"\([^)]*\)", " ", name).strip().lstrip("@")
        words = [w for w in _WORD.findall(name) if w not in _PARTICLES]
        login = bool(re.search(r"[\d_]", name)) or (self._github and name == name.lower())
        if "@" in name or (not login and not words):
            return
        if login or not name.isascii() and not words:
            if known is None and len(name) > 3 and name.casefold() not in _COMMON:
                self._names.add(name, self._person(_lower(name)))
            return
        telling = [w for w in words if len(w) > 1 and w.casefold() not in _COMMON]
        if not telling:
            return
        person = known
        if person is None:
            person = self._person(frozenset(w.casefold() for w in telling))
        if len(words) > 1:
            self._names.add(name, person)
        for word in telling:
            self._names.add(word, person, capital=True)

    def _mentioned(self, text: str) -> list[_Span]:
        """GitHub's ``@login`` outside code; an ``@scope/package`` or a call is no login."""
        code = [m.span() for m in _CODE.finditer(text)]
        out = []
        for match in _LOGIN.finditer(text) if self._github else ():
            if not _touches(*match.span(), code):
                login = match.group(1).casefold()
                if login not in self._mentions:
                    self._mentions[login] = self._person(_lower(login))
                out.append(_Span(*match.span(1), PERSON, self._mentions[login]))
        return out

    # ---- one text

    def text(self, raw: str, only_terms: bool = False) -> str:
        """``raw`` with every value found replaced; a second pass changes nothing."""
        raw = unicodedata.normalize("NFC", raw)
        rules, masks, tokens = self._rules, self._rules.masks(raw), self._rules.tokens(raw)
        spans = rules.term_spans(raw, tokens)
        if not only_terms:
            spans += _secrets(raw)
            spans += rules._pattern_spans(raw, tokens)
            names = [_Span(s, e, PERSON, key) for s, e, key in self._names.find(raw)]
            spans += [s for s in names + self._mentioned(raw) if _spares(s, tokens)]
        spans = [
            s
            for s in spans
            if not any(a <= s.start < b and (s.end <= b or s.kind not in KINDS) for a, b in masks)
        ]
        out, at = [], 0
        for start, end, kind, key in _merged(spans):
            out += [raw[at:start], self._placeholder(kind, key)]
            self._counts[kind] += 1
            at = end
        return "".join([*out, raw[at:]])

    def _placeholder(self, kind: str, key: Any) -> str:
        if kind not in KINDS:
            return f"[{kind}]"
        if (kind, key) not in self._given:
            number = 0
            while (shown := f"{KINDS[kind]} {_letter(number)}") in self._used:
                number += 1
            self._used.add(shown)
            self._given[kind, key] = shown
        return self._given[kind, key]

    # ---- the row

    def _row(self, row: Mapping[str, Any]) -> dict[str, Any]:
        out = dict(row)
        out["title"], out["body"] = self.text(row["title"]), self.text(row["body"])
        if "comments" in row:
            rows = [(c["created"], self.text(c["body"])) for c in row["comments"]]
            out["comments"] = [{"created": at, "body": body} for at, body in sorted(set(rows))]
        out["labels"] = sorted({self.text(label) for label in row["labels"]})
        if "changelog" in row:
            changes = {
                (c["at"], c["field"], self.text(c["from"]), self.text(c["to"]))
                for c in row["changelog"]
            }
            keys = ("at", "field", "from", "to")
            out["changelog"] = [dict(zip(keys, c, strict=True)) for c in sorted(changes)]
        for name in ("type", "state"):
            out[name] = self.text(row[name], only_terms=True)
        return out

    def fragment(self, row: Mapping[str, Any]) -> dict[str, Any] | None:
        """An older fragment under the same placeholders; None when its quote is in no text now."""
        quiet, self._counts = self._counts, Counter()
        try:
            quote, fact = self.text(str(row.get("quote"))), self.text(str(row.get("fact")))
        finally:
            self._counts = quiet
        kept = [self.row["title"], self.row["body"]]
        kept += [comment["body"] for comment in self.row.get("comments", ())]
        return {**row, "quote": quote, "fact": fact} if any(quote in t for t in kept) else None


_CODE = re.compile(r"```.*?(?:```|\Z)|`[^`\n]*`", re.S)
_LOGIN = re.compile(r"(?<![\w/.@])@([A-Za-z\d][A-Za-z\d-]{0,38})(?![\w/(@]|\.\w)")


def _lower(name: str) -> frozenset[str]:
    return frozenset(word.casefold() for word in name.split())


def _letter(number: int) -> str:
    """A to Z, then 27 and on: two letters could spell a short name."""
    return chr(ord("A") + number) if number < 26 else str(number + 1)


def _texts(row: Mapping[str, Any]) -> list[str]:
    """Every free text of a ticket, in the order placeholders are given out."""
    changes = [c[side] for c in row.get("changelog", ()) for side in ("from", "to")]
    comments = [c["body"] for c in row.get("comments", ())]
    return [row["title"], row["body"], *comments, *row["labels"], *changes]


def _merged(spans: Iterable[_Span]) -> list[_Span]:
    """Overlapping spans as one that covers them all, shown as its longest: nothing is left over."""
    out: list[_Span] = []
    longest = 0
    for span in sorted(spans, key=lambda s: (s.start, -s.end)):
        if out and span.start < out[-1].end:
            last, size = out[-1], span.end - span.start
            shown = span if size > longest else last
            longest = max(longest, size)
            out[-1] = _Span(last.start, max(last.end, span.end), shown.kind, shown.key)
        else:
            out.append(span)
            longest = span.end - span.start
    return out


# --------------------------------------------------------------------------- loading


def load(config: WikiConfig) -> Rules | None:
    """The rules of a ``redact`` config, or None. The terms file is held to the hidden-keys rule.

    A refusal names the file and a line number, never what the line says.
    """
    if config.redaction_mode != "redact":
        return None
    patterns = tuple((name, re.compile(regex)) for name, regex in config.redaction_patterns)
    path = config.terms_file
    rules = Rules(re.compile(config.key_pattern), patterns, has_terms=path is not None)
    if path is None:
        return rules
    data = private_bytes(config, path, "no terms file. Create it and gitignore it")
    try:
        text = unicodedata.normalize("NFC", data.decode("utf-8-sig"))
    except UnicodeDecodeError as error:
        raise ExclusionError(f"{path} is not UTF-8 text") from error
    for number, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if line and not line.startswith("#"):
            _add_terms(rules, line, f"{path} line {number}")
    for name in ("project", "base_url"):
        if rules.holds_term(getattr(config, name) or ""):
            raise ExclusionError(
                f"{path}: a term is part of tracker.{name}, which every ticket id or url repeats"
            )
    return rules


def _add_terms(rules: Rules, line: str, at: str) -> None:
    kind, colon, rest = line.partition(":")
    kind = kind.strip().lower()
    names = [" ".join(name.split()) for name in rest.split("|")]
    if not colon or kind not in KINDS:
        raise ExclusionError(f"{at}: expected `person:`, `customer:` or `site:` and a name")
    for name in names:
        if sum(c.isalnum() for c in name) < 2:
            raise ExclusionError(f"{at}: a name needs two letters or digits")
        if rules.mask.search(name):
            raise ExclusionError(f"{at}: a name reads like a placeholder")
    key: Any = at
    if kind == PERSON:
        key = len(rules.people)
        rules.people.append(tuple(names))
    for name in names:
        rules.terms.add(name, (kind, key))


def clean(rules: Rules, tickets: Iterable[Mapping[str, Any]]) -> bool:
    """Whether stored tickets hold no listed term: a longer terms file needs a new harvest."""
    return not any(
        rules.holds_term(text)
        for row in tickets
        for text in (*_texts(row), row["type"], row["state"])
    )


def sensitive_lines(rules: Rules, page: str) -> list[int]:
    """The 1-based lines of a page, code blocks aside, that hold what ``redact`` would replace."""
    lines = page.split("\n")
    outside = _outside_fences(lines)
    return [n for n, line in enumerate(lines, 1) if outside[n - 1] and rules.sensitive(line)]


def counted(counts: Counter[str]) -> str:
    """``email 3, person 12``: how many values, never which or where."""
    return ", ".join(f"{kind} {n}" for kind, n in sorted(counts.items())) or "nothing found"
