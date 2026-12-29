"""A T-SQL write or EXEC at the start of a string literal (task 371; the PHP adapter's 335 shape).

Statement grammar only — never a driver's method name (R2.2), never a SQL parse: a leading keyword,
one object name, and the clause T-SQL requires after it. Prose such as "Update settings" lacks that
clause and reads as nothing. ``tests/contract/sql_literal_cases.json`` keeps this copy, the PHP
original and the TS port in step.
"""

from __future__ import annotations

import re

KINDS = {
    "insert": "WRITES",
    "update": "WRITES",
    "merge": "WRITES",
    "delete": "DELETES",
    "exec": "CALLS",
    "select": "READS",
}

_HEAD = re.compile(
    r"\A(\s*)(insert\s+into|update|merge\s+into|delete\s+from|exec(?:ute)?|select)\s+",
    re.IGNORECASE,
)
# A SELECT names its table after FROM (390). An unqualified one must be followed by a clause, or end
# a closed literal, so "Select a file from the list" reads as nothing.
_FROM = re.compile(r"\bfrom\s+", re.IGNORECASE)
_AFTER_SOURCE = re.compile(
    r"\A\s*(?:where|join|inner|left|right|full|cross|order|group|having|union|with|;)\b|\A\s*;",
    re.IGNORECASE,
)
_NAME_PART = r'(?:\[(?:[^\]]|\]\])+\]|"(?:[^"]|"")+"|[A-Za-z_][\w@#$]*)'
_NAME = re.compile(_NAME_PART + r"(?:\s*\.\s*" + _NAME_PART + r")*")
_PART = re.compile(_NAME_PART)
# `FROM users u WHERE` / `FROM users AS u WHERE`: an alias still needs the clause after it.
_ALIAS = re.compile(r"\s+(?:as\s+)?" + _NAME_PART, re.IGNORECASE)
_RETURN_CODE = re.compile(r"@[A-Za-z_]\w*\s*=\s*")
_END = re.compile(r"\A\s*(?:;|\Z)")
# T-SQL resolves an unqualified procedure in the caller's default schema, `dbo` unless set (386).
DEFAULT_SCHEMA = "dbo"
# The EXEC guard also reads the markers DB-API drivers write: `%s` and `%(name)s` (PEP 249).
_CLAUSES = {
    "insert": re.compile(
        r"\A\s*(?:\(|values\b|select\b|default\s+values\b|output\b|with\s*\()", re.IGNORECASE
    ),
    "update": re.compile(r"\A\s*(?:set\b|with\s*\()", re.IGNORECASE),
    "merge": re.compile(
        r"\A\s*(?:with\s*\([^)]*\)\s*)?(?:as\s+)?(?:[A-Za-z_]\w*\s+)?using\b", re.IGNORECASE
    ),
    "delete": re.compile(r"\A\s*(?:where\b|output\b|with\s*\()", re.IGNORECASE),
    "exec": re.compile(r"\A\s+(?:@|\?|:[A-Za-z_]|N?'|-?\d|%s|%\()"),
}

# What may stand before the first query of a literal (523): a CTE, a DECLARE, a SET.
_OPENING = (
    r"(?:with\s+" + _NAME_PART + r"\s*(?:\([^()]*\)\s*)?as\s*\("
    r"|declare\s+(?:@|\w+\s+(?:\w+\s+)?cursor\b)|set\s+(?:@\w+\s*[-+*/%&|^]?=|transaction\s+isolation\b"
    r"|(?:language|dateformat|datefirst|rowcount|lock_timeout|textsize|deadlock_priority)\s"
    r"|[a-z_]+(?:\s+[a-z_.]+)?\s+(?:on|off)\b))"
)
_OPENS = re.compile(r"\A[\s;]*" + _OPENING, re.IGNORECASE)
_OPENING_WORD = re.compile(r"\A[\s;]*(?:with|declare|set)\b", re.IGNORECASE)
# The first word of a statement, wherever it stands in the text.
_STATEMENT = re.compile(
    r"\b(?=" + _OPENING + r"|(?:select|insert\s+into|update|merge\s+into|delete\s+from"
    r"|exec(?:ute)?)\b)([a-z]+)",
    re.IGNORECASE,
)
# One `name (columns) AS (` of a WITH list.
_CTE = re.compile(r"[\s,]*(" + _NAME_PART + r")\s*(?:\([^()]*\)\s*)?as\s*\(", re.IGNORECASE)
_SUBQUERY = re.compile(r"\(\s*select\b", re.IGNORECASE)
_NOT_A_START = re.compile(r"\b(?:then|for)\Z", re.IGNORECASE)


def statements(text: str, closed: bool) -> list[tuple[str, int, list[str]]]:
    """``(edge kind, offset, targets)`` of every statement naming a table or procedure (523).

    One, unless the text opens with ``WITH``, ``DECLARE`` or ``SET``: then each later statement,
    each CTE's own query and each subquery of a DECLARE or SET. A CTE's name is no table.
    """
    out: list[tuple[str, int, list[str]]] = []
    for at, piece, ends, ctes in _pieces(text, closed):
        first = read(piece, ends)
        targets: list[str] = []
        if first is not None and first[1].lower() not in ctes:
            # A SELECT's columns ride its table's line, so one statement stays one row (410).
            targets = [first[1], *(f"{first[1]}::{col}" for col in columns(piece, ends))]
        for table, col in joined(piece, ends):  # every further FROM / JOIN of a SELECT (520)
            if table.lower() not in ctes:
                targets.append(f"{table}::{col}" if col else table)
        if targets:
            kind = first[0] if first is not None else KINDS["select"]
            out.append((kind, at + len(piece) - len(piece.lstrip()), targets))
    return out


def _pieces(text: str, closed: bool) -> list[tuple[int, str, bool, set[str]]]:
    """``(offset, text, closed, CTE names in scope)`` of each statement and query to read."""
    if _OPENING_WORD.match(text) is None:
        return [(0, text, closed, set())]
    masked = _masked(text)
    if _OPENS.match(masked) is None:
        return []
    scopes = _scopes(masked)
    spans: list[tuple[int, int, set[str]]] = []
    cuts: list[tuple[int, str, set[str]]] = []
    names: set[str] = set()
    current, past = "with", 0
    for found in _STATEMENT.finditer(masked):
        pos, word = found.start(), found.group(1).lower()
        if pos < past or scopes[pos] != -1:
            continue
        if not _begins(word, current, masked[:pos].rstrip()):
            continue
        cuts.append((pos, word, names))
        current, names = word, set()
        if word != "with":
            continue
        past = pos + len(word)
        while (cte := _CTE.match(masked, past)) is not None:
            names = names | {_unquote(cte.group(1)).lower()}
            past = _closing(masked, scopes, cte.end())
            spans.append((cte.end(), past, names))
            past = min(past + 1, len(masked))
    for i, (pos, word, known) in enumerate(cuts):
        end = cuts[i + 1][0] if i + 1 < len(cuts) else len(masked)
        if word not in ("declare", "set"):
            if word != "with":
                stop = masked.find(";", pos, end)  # `…; OPEN @c`: what follows is not its text
                spans.append((pos, end if stop < 0 else stop, known))
            continue
        while (sub := _SUBQUERY.search(masked, pos, end)) is not None:
            pos = _closing(masked, scopes, sub.start() + 1)
            spans.append((sub.start() + 1, pos, set()))
    out: list[tuple[int, str, bool, set[str]]] = []
    for start, end, known in sorted(spans, key=lambda span: span[:2]):
        # A comment before the query is blank in the mask, so the piece starts at its first word.
        start = end - len(masked[start:end].lstrip())
        ends = end < len(masked) or closed
        piece = text[start:end]
        out.append((start, piece.rstrip("; \t\r\n") if ends else piece, ends, known))
    return out


def _begins(word: str, current: str, before: str) -> bool:
    """Does ``word`` open a new statement, given the one being read and the text before it?"""
    if current == "with" or before.endswith(";"):
        return True
    if word != "select" and _NOT_A_START.search(before):
        return False  # MERGE … THEN UPDATE, SELECT … FOR UPDATE
    if word == "select":
        return current in ("declare", "set", "exec", "execute")
    if word == "with":
        return current in ("declare", "set")
    if word == "set":
        return current not in ("update", "merge")
    if word.startswith("exec"):
        return current != "insert"
    return current != "merge"


def _closing(masked: str, scopes: list[int], at: int) -> int:
    """The offset of the ``)`` closing the parenthesis opened just before ``at``, or the end."""
    for i in range(at, len(masked)):
        if masked[i] == ")" and scopes[i] == scopes[at - 1]:
            return i
    return len(masked)


def read(text: str, closed: bool) -> tuple[str, str, int] | None:
    """``(edge kind, target, keyword offset)`` the literal begins, or None.

    ``closed`` says the literal is the whole string, so its end terminates the object name; a
    literal cut short by interpolation or concatenation needs the name ended inside it.
    """
    head = _HEAD.match(text)
    if head is None:
        return None
    verb = head.group(2).split()[0].lower()
    verb = "exec" if verb.startswith("exec") else verb
    start = head.end()
    if verb == "select":
        return _read_select(text, start, closed, len(head.group(1)))
    if verb == "exec":
        rc = _RETURN_CODE.match(text, start)  # `EXEC @rc = dbo.P …`, the return-code capture form
        start = rc.end() if rc else start
    name = _NAME.match(text, start)
    if name is None:
        return None
    parts = [_unquote(part) for part in _PART.findall(name.group(0))]
    if not _follows(verb, text[name.end() :], len(parts) > 1, closed):
        return None
    if verb == "exec" and len(parts) == 1:
        # A dotted target reaches no method through the bare-name fallback (204); a module
        # whose own qname is `dbo.<name>` still matches exactly, as the qualified form always has.
        parts.insert(0, DEFAULT_SCHEMA)
    return KINDS[verb], ".".join(parts), len(head.group(1))


def _read_select(text: str, start: int, closed: bool, offset: int) -> tuple[str, str, int] | None:
    """The table a SELECT reads: the first top-level FROM's name, never a temp or derived one."""
    text = _uncommented(text)
    source = next(
        (m for m in _FROM.finditer(text, start) if _top_level(text, start, m.start())), None
    )
    name = _NAME.match(text, source.end()) if source else None
    if name is None:
        return None
    parts = [_unquote(part) for part in _PART.findall(name.group(0))]
    if len(parts) == 1 and not _source_ends(text, name.end(), closed):
        return None
    return KINDS["select"], ".".join(parts), offset


def _uncommented(text: str) -> str:
    """``text`` with ``--`` and ``/* */`` comments blanked in place; quoted text is kept (520)."""
    return _COMMENT.sub(
        lambda m: m.group(0) if m.group(0)[0] not in "-/" else " " * len(m.group(0)), text
    )


def _source_ends(text: str, at: int, closed: bool) -> bool:
    """A clause follows a bare source (an alias may sit between); or the closed literal ends."""
    rest = text[at:]
    if _AFTER_SOURCE.match(rest) or (closed and rest.strip() == ""):
        return True
    alias = _ALIAS.match(text, at)
    return alias is not None and _AFTER_SOURCE.match(text[alias.end() :]) is not None


def _top_level(text: str, start: int, end: int) -> bool:
    """Is ``end`` outside every parenthesis and quoted string opened since ``start``?"""
    depth, quoted = 0, False
    for char in text[start:end]:
        if char == "'":
            quoted = not quoted
        elif not quoted and char in "()":
            depth += 1 if char == "(" else -1
    return depth == 0 and not quoted


def _follows(verb: str, rest: str, qualified: bool, closed: bool) -> bool:
    """The clause T-SQL requires after the name; for DELETE / EXEC on a qualified name, its end."""
    if _CLAUSES[verb].match(rest):
        return True
    if not qualified or verb not in ("delete", "exec"):
        return False
    return closed if rest == "" else _END.match(rest) is not None


def _unquote(part: str) -> str:
    if part.startswith("["):
        return part[1:-1].replace("]]", "]")
    if part.startswith('"'):
        return part[1:-1].replace('""', '"')
    return part


# Reserved words a SELECT uses that never name a column of its source (410), plus the table hints.
# A date part, `Path` or `Rows` is a common column name, so those are read by place instead. A
# delimited `[Status]` is a name however it is spelled, so only bare words are kept.
_NOT_A_COLUMN = frozenset(
    """select from where and or not null is in like between as on join inner left right full
    outer cross apply order by group having union all distinct top percent case when then else end
    asc desc exists with nolock readuncommitted holdlock updlock rowlock readpast into values set
    insert update delete merge using output declare begin return returns if while go create alter
    view procedure proc function table trigger for of over escape collate pivot unpivot except
    intersect default any some current_timestamp current_user session_user system_user identity
    partition interval""".split()
)
_STRING = re.compile(r"N?'(?:[^']|'')*'?", re.IGNORECASE)
# A quoted string is matched first, so a `--` inside it is text an apostrophe in a comment is not.
_COMMENT = re.compile(r"'(?:[^']|'')*'?|--[^\r\n]*|/\*[\s\S]*?(?:\*/|\Z)")
# A regular identifier: a letter, `_`, `@` or `#`, then letters, digits and `@#$_` — Unicode too.
_COLUMN_PART = r'(?:\[(?:[^\]]|\]\])+\]|"(?:[^"]|"")+"|(?:[^\W\d]|[@#])[\w@#$]*)'
_CHAIN = re.compile(_COLUMN_PART + r"(?:\s*\.\s*(?:" + _COLUMN_PART + r"|\*))*")
_BARE_STAR = re.compile(
    r"(?:\bselect\s+(?:distinct\s+)?(?:top\s*\(?\s*(?:\d+|@[\w@#$]+)\s*\)?\s*(?:percent\s+)?)?"
    r"|,\s*)\*",
    re.IGNORECASE,
)
_DOTTED_STAR = re.compile("(" + _COLUMN_PART + r"(?:\s*\.\s*" + _COLUMN_PART + r")*)\s*\.\s*\*")
_SECOND_SOURCE = re.compile(r"\bjoin\b|\bapply\b", re.IGNORECASE)
# Words that are syntax, not names: paging, `FOR XML/JSON`, `WITH TIES`, an `INDEX` table hint.
_NOT_NAMES = re.compile(
    r"\boffset\s+\S+\s+rows?\b(?:\s+fetch\s+(?:first|next)\s+\S+\s+rows?\s+only\b)?"
    r"|\bfor\s+(?:xml|json)\b(?:[^;()]+|\([^()]*\))*|\bwith\s+ties\b|\bindex\s*(?:\([^)]*\)|=\s*[^\s,)]+)"
    r"|\bis\s+(?:not\s+)?distinct\s+from\b",
    re.IGNORECASE,
)
# The first argument of a date function is a date part, of CONVERT a type: never a column.
_DATE_PART_ARG = re.compile(
    r"\b(?:dateadd|datediff|datediff_big|datepart|datename|datetrunc|date_bucket|convert"
    r"|try_convert)\s*\(\s*\Z",
    re.IGNORECASE,
)
# A top-N count precedes the select list; any other number or name before a bare word aliases it.
_TOP_N = re.compile(
    r"\btop\s*\(?\s*(?:\d+|@[\w@#$]+)\s*\)?\s*(?:percent\s*)?(?:with\s+ties\s*)?\Z", re.IGNORECASE
)
_AFTER_EXPRESSION = re.compile(r"(?:\)|\bend)\Z", re.IGNORECASE)
_PRIOR = re.compile(r'(?:\[(?:[^\]]|\]\])+\]|"(?:[^"]|"")+"|[\w@#$]+)\Z')
_ORDER_BY = re.compile(r"\border\s+by\b", re.IGNORECASE)
_ASSIGNED = re.compile(r"\A\s*=(?!=)")
_ITEM_START = re.compile(r"(?:,|\bselect|\bdistinct)\Z", re.IGNORECASE)
_AS = re.compile(r"\bas\Z", re.IGNORECASE)
_COLLATE = re.compile(r"\bcollate\Z", re.IGNORECASE)
# A clause word after a source's name is that clause, never the source's alias (520).
_CLAUSE_WORD = (
    r"(?!(?:as|on|where|join|inner|left|right|full|cross|outer|apply|order|group|having|union"
    r"|except|intersect|with|for)\b)"
)
_ITEM = re.compile(
    r"\b(?:from|join|apply)\s+(" + _COLUMN_PART + r"(?:\s*\.\s*" + _COLUMN_PART + r")*)"
    r"(?:\s+(?:as\s+)?(" + _CLAUSE_WORD + _COLUMN_PART + r"))?",
    re.IGNORECASE,
)
_PLACEHOLDER = (".", ":", "%", "$", "{")
# A name another source goes by: a derived table's alias, a comma source's, a parenthesised one's.
_OTHER_ALIAS = re.compile(
    r"(?:\)\s*|(?:,|\b(?:from|join)\s*\(+)\s*(?!select\b)"
    + _COLUMN_PART
    + r"(?:\s*\.\s*"
    + _COLUMN_PART
    + r")*\s+)(?:as\s+)?("
    + _COLUMN_PART
    + r")(?![\w@#$]|\s*\.)",
    re.IGNORECASE,
)
_QUERY_WORD = re.compile(r"\b(select|from|join|apply)\b", re.IGNORECASE)
# What ends a further source's name (520): a clause, a hint, its subquery's `)`; a JOIN's `ON`.
_AFTER_JOINED = re.compile(
    r"\A\s*(?:(?:where|join|inner|left|right|full|cross|outer|order|group|having|union|except"
    r"|intersect|with)\b|[;)])",
    re.IGNORECASE,
)
_ON = re.compile(r"\A\s*on\b[^=<>]*[=<>]", re.IGNORECASE)


def columns(text: str, closed: bool) -> list[str]:
    """The columns a SELECT literal reads of its first FROM's table, first seen, once each (410).

    ``alias.col`` / ``table.col`` always — unless another source in the string shares that name;
    a bare name of the outer query (526) only when that table is its one source, never a keyword,
    call, date part, alias, parameter or temp. A ``*`` on the table gives none: which columns is
    not known.
    """
    found = read(text, closed)
    if found is None or found[0] != KINDS["select"]:
        return []
    target = found[1]
    masked = _masked(text)
    head = _HEAD.match(masked)
    if head is None:
        return []
    start = head.end()
    source = next(
        (m for m in _FROM.finditer(masked, start) if _top_level(masked, start, m.start())), None
    )
    name = _NAME.match(masked, source.end()) if source else None
    if source is None or name is None:
        return []
    names = {target.lower(), target.split(".")[-1].lower()}
    after = name.end()
    alias = _ALIAS.match(masked, name.end())
    if alias is not None:
        token = _PART.findall(alias.group(0))[-1]
        if token[:1] in '["' or _unquote(token).lower() not in _NOT_A_COLUMN:
            names.add(_unquote(token).lower())
            after = alias.end()
    names -= _shared(masked, target)
    own = _own_query(masked)
    if _stars(masked, own, names):
        return []
    single = (
        _SECOND_SOURCE.search(own) is None
        and len(_FROM.findall(own)) == 1
        and not own[after:].lstrip().startswith(",")
    )
    # A select-list alias may be an ORDER BY key (the one clause that sees it): never a column.
    keys = (m.start() for m in _ORDER_BY.finditer(masked, start))
    order = max((at for at in keys if _top_level(masked, start, at)), default=-1)
    aliases: set[str] = set()
    out: list[str] = []
    seen: set[str] = set()
    for match in _CHAIN.finditer(masked, start):
        before = masked[: match.start()].rstrip()
        if before.endswith(_PLACEHOLDER) or masked[: match.start()][-1:].isdigit():
            continue
        parts = [_unquote(part) for part in re.split(r"\s*\.\s*", match.group(0))]
        column = parts[-1]
        if len(parts) > 1:
            if ".".join(parts[:-1]).lower() not in names or column == "*":
                continue
        elif not single or own[match.start()] == " " or source.start() <= match.start() < after:
            continue
        else:
            rest = masked[match.end() :]
            if _excluded(match.group(0), rest, before):
                continue
            if _alias_place(rest, before):
                if match.start() < source.start():
                    aliases.add(column.lower())
                continue
            if 0 <= order < match.start() and column.lower() in aliases:
                continue
        if column.lower() not in seen:
            seen.add(column.lower())
            out.append(column)
    return out


def _masked(text: str) -> str:
    """``text`` with comments, quoted strings and name-like syntax blanked, every offset kept."""
    masked = _STRING.sub(lambda m: " " * len(m.group(0)), _uncommented(text))
    return _NOT_NAMES.sub(lambda m: " " * len(m.group(0)), masked)


def _own_query(masked: str) -> str:
    """``masked`` with every subquery blanked: what is left belongs to the outer query (526)."""
    own = masked
    for start, end in _subqueries(masked, _scopes(masked)):
        own = own[:start] + " " * (end - start) + own[end:]
    return own


def _subqueries(masked: str, scopes: list[int]) -> list[tuple[int, int]]:
    """``(start, end)`` of each parenthesised SELECT, the nested ones too."""
    return [
        (sub.end() - len("select"), _closing(masked, scopes, sub.start() + 1))
        for sub in _SUBQUERY.finditer(masked)
    ]


def _dotted(chain: str) -> str:
    return ".".join(_unquote(part) for part in re.split(r"\s*\.\s*", chain))


def joined(text: str, closed: bool) -> list[tuple[str, str | None]]:
    """What a SELECT reads beyond ``read`` and ``columns`` (520): ``(table, column or None)``.

    Every FROM / JOIN source of every query in the string. A column binds by ``alias.col`` /
    ``table.col`` whose name one table in the whole string goes by, or as ``columns`` reads its own
    subquery (526); a ``*`` on a table gives none.
    """
    head = _HEAD.match(text)
    if head is None or head.group(2).lower() != "select":
        return []
    masked = _masked(text)
    scopes = _scopes(masked)
    owners = _owners(masked)
    stars = {scopes[m.end() - 1] for m in _BARE_STAR.finditer(masked)}
    starred: set[str] = set()
    for star in _DOTTED_STAR.finditer(masked):
        starred |= owners.get(_dotted(star.group(1)).lower(), set())
    reading = _sources(masked, scopes)
    tables: dict[str, str] = {}
    sure: set[str] = set()
    for item in _ITEM.finditer(masked):
        table, rest = _dotted(item.group(1)), masked[item.end(1) :]
        cut = (not closed and rest == "") or rest.startswith(".")
        word = item.group(1).lower() in _NOT_A_COLUMN
        if item.start() not in reading or table[:1] in "@#" or cut or word:
            continue
        if rest.lstrip().startswith("("):
            continue  # a table-valued function, or a hint without WITH
        key = table.lower()
        tables.setdefault(key, table)
        # As a first FROM: a bare name needs what follows it, a qualified one does not (390).
        ends = [_AFTER_JOINED.match(at) for at in (rest, masked[item.end() :])]
        if item.group(0)[:4].lower() == "join":
            ends += [_ON.match(at) for at in (rest, masked[item.end() :])]
        if "." in table or any(ends) or (closed and not rest.strip()):
            sure.add(key)
        if scopes[item.start()] in stars:
            starred.add(key)
    named: dict[str, list[str]] = {}
    for match in _CHAIN.finditer(masked, head.end()):
        before, rest = masked[: match.start()], masked[match.end() :]
        qualifier, _, column = _dotted(match.group(0)).rpartition(".")
        owner = owners.get(qualifier.lower(), set())
        if len(owner) != 1 or column == "*" or rest.lstrip().startswith("("):
            continue
        if before.rstrip().endswith(_PLACEHOLDER) or before[-1:].isdigit():
            continue
        named.setdefault(next(iter(owner)), []).append(column)
    for start, end in _subqueries(masked, scopes):
        piece, whole = text[start:end], closed or end < len(masked)
        inner = read(piece, whole)
        if inner is not None and inner[1].lower() in tables:
            named.setdefault(inner[1].lower(), []).extend(columns(piece, whole))
    first = read(text, closed)
    seen: set[tuple[str, str | None]] = set()
    if first is not None:
        seen = {(first[1].lower(), None)}
        seen |= {(first[1].lower(), col.lower()) for col in columns(text, closed)}
    out: list[tuple[str, str | None]] = []
    for key, table in tables.items():
        cols = [] if key in starred else named.get(key, [])
        if key not in sure and not cols:
            continue
        for col in (None, *cols):
            entry = (key, col.lower() if col else None)
            if entry not in seen:
                seen.add(entry)
                out.append((table, col))
    return out


def _scopes(masked: str) -> list[int]:
    """Per character, the offset of the parenthesis it sits in; -1 outside every one."""
    opened, out = [-1], []
    for at, char in enumerate(masked):
        if char == ")" and len(opened) > 1:
            opened.pop()
        out.append(opened[-1])
        if char == "(":
            opened.append(at)
    return out


def _sources(masked: str, scopes: list[int]) -> set[int]:
    """Offsets of each FROM that follows its own query's SELECT, and each JOIN after that FROM."""
    state: dict[int, str] = {}
    out: set[int] = set()
    for word in _QUERY_WORD.finditer(masked):
        scope, name = scopes[word.start()], word.group(1).lower()
        if name == "select":
            state[scope] = name
        elif state.get(scope) == ("select" if name == "from" else "from"):
            state[scope] = "from"
            out.add(word.start())
        else:
            state[scope] = ""
    return out


def _owners(masked: str) -> dict[str, set[str]]:
    """Each name a source goes by, with the tables going by it; ``""`` stands for no table."""
    out: dict[str, set[str]] = {}
    for item in _ITEM.finditer(masked):
        if masked.startswith(".", item.end(1)):
            continue  # `dbo.{x}`: the name is cut at its schema
        table = _dotted(item.group(1)).lower()
        names = {table, table.split(".")[-1]}
        if item.group(2):
            names.add(_unquote(item.group(2)).lower())
        for name in names:
            out.setdefault(name, set()).add(table)
    for other in _OTHER_ALIAS.finditer(masked):
        out.setdefault(_unquote(other.group(1)).lower(), set()).add("")
    return out


def _shared(masked: str, target: str) -> set[str]:
    """Names another source also goes by — an alias reused in a subquery binds neither."""
    return {name for name, tables in _owners(masked).items() if tables != {target.lower()}}


def _excluded(token: str, after: str, before: str) -> bool:
    """A word never a column: keyword, call, parameter, temp, date part, CONVERT type, collation."""
    lower = _unquote(token).lower()
    if token.startswith(("@", "#")) or (token[:1] not in '["' and lower in _NOT_A_COLUMN):
        return True
    return (
        after.lstrip().startswith("(")
        or _DATE_PART_ARG.search(before) is not None
        or _COLLATE.search(before) is not None
    )


def _alias_place(after: str, before: str) -> bool:
    """A word where an alias stands: ``x = expr`` opening an item, after AS, ``)``, END, a name."""
    if _ASSIGNED.match(after) and (_ITEM_START.search(before) or _TOP_N.search(before)):
        return True
    if _AS.search(before):
        return True
    if _TOP_N.search(before):
        return False
    if _AFTER_EXPRESSION.search(before):
        return True
    prior = _PRIOR.search(before)
    if prior is None:
        return False
    word = prior.group(0)
    return word[:1] in '["0123456789' or word.lower() not in _NOT_A_COLUMN


def _stars(masked: str, own: str, names: set[str]) -> bool:
    """Is the source read with ``*`` — bare in its ``own`` query, or ``t.*`` naming it?"""
    if _BARE_STAR.search(own):
        return True
    return any(
        ".".join(_unquote(part) for part in re.split(r"\s*\.\s*", m.group(1))).lower() in names
        for m in _DOTTED_STAR.finditer(masked)
    )
