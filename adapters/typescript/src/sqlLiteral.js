"use strict";

// A T-SQL write or EXEC at the start of a string literal (task 371; the PHP adapter's 335 shape).
// Statement grammar only — never a driver's method name (R2.2), never a SQL parse: a leading keyword,
// one object name, and the clause T-SQL requires after it, so "Update settings" reads as nothing.
// tests/contract/sql_literal_cases.json keeps this copy, the PHP original and the Python port in step.

const KINDS = {
  insert: "WRITES", update: "WRITES", merge: "WRITES", delete: "DELETES", exec: "CALLS", select: "READS",
};

const HEAD = /^(\s*)(insert\s+into|update|merge\s+into|delete\s+from|exec(?:ute)?|select)\s+/i;
// A SELECT names its table after FROM (390). An unqualified one must be followed by a clause, or end
// a closed literal, so "Select a file from the list" reads as nothing.
const FROM = /\bfrom\s+/gi;
const AFTER_SOURCE =
  /^\s*(?:(?:where|join|inner|left|right|full|cross|order|group|having|union|with)\b|;)/i;
const NAME_PART = String.raw`(?:\[(?:[^\]]|\]\])+\]|"(?:[^"]|"")+"|[A-Za-z_][\w@#$]*)`;
const NAME = new RegExp(String.raw`${NAME_PART}(?:\s*\.\s*${NAME_PART})*`, "y");
const PART = new RegExp(NAME_PART, "g");
// `FROM users u WHERE` / `FROM users AS u WHERE`: an alias still needs the clause after it.
const ALIAS = new RegExp(String.raw`\s+(?:as\s+)?${NAME_PART}`, "iy");
const RETURN_CODE = /@[A-Za-z_]\w*\s*=\s*/y;
const END = /^\s*(?:;|$)/;
// T-SQL resolves an unqualified procedure in the caller's default schema, `dbo` unless set (386).
const DEFAULT_SCHEMA = "dbo";
// The EXEC guard also reads `$1`, the positional marker node's SQL drivers write.
const CLAUSES = {
  insert: /^\s*(?:\(|values\b|select\b|default\s+values\b|output\b|with\s*\()/i,
  update: /^\s*(?:set\b|with\s*\()/i,
  merge: /^\s*(?:with\s*\([^)]*\)\s*)?(?:as\s+)?(?:[A-Za-z_]\w*\s+)?using\b/i,
  delete: /^\s*(?:where\b|output\b|with\s*\()/i,
  exec: /^\s+(?:@|\?|:[A-Za-z_]|N?'|-?\d|\$\d)/,
};

// What may stand before the first query of a literal (523): a CTE, a DECLARE, a SET.
const OPENING = String.raw`(?:with\s+${NAME_PART}\s*(?:\([^()]*\)\s*)?as\s*\(|declare\s+(?:@|\w+\s+(?:\w+\s+)?cursor\b)`
  + String.raw`|set\s+(?:@\w+\s*[-+*/%&|^]?=|transaction\s+isolation\b`
  + String.raw`|(?:language|dateformat|datefirst|rowcount|lock_timeout|textsize|deadlock_priority)\s`
  + String.raw`|[a-z_]+(?:\s+[a-z_.]+)?\s+(?:on|off)\b))`;
const OPENS = new RegExp(String.raw`^[\s;]*${OPENING}`, "i");
const OPENING_WORD = /^[\s;]*(?:with|declare|set)\b/i;
// The first word of a statement, wherever it stands in the text.
const STATEMENT = new RegExp(
  String.raw`\b(?=${OPENING}|(?:select|insert\s+into|update|merge\s+into|delete\s+from|exec(?:ute)?)\b)([a-z]+)`,
  "gi",
);
// One `name (columns) AS (` of a WITH list.
const CTE = new RegExp(String.raw`[\s,]*(${NAME_PART})\s*(?:\([^()]*\)\s*)?as\s*\(`, "iy");
const SUBQUERY = /\(\s*select\b/gi;

// Every statement `text` holds that names a table or procedure, in order (523). One, unless the text
// opens with WITH, DECLARE or SET: then each later statement, each CTE's own query and each subquery
// of a DECLARE or SET. A CTE's name is no table.
/** @returns {{ kind: string, offset: number, targets: string[] }[]} */
function readSqlStatements(text, closed) {
  const out = [];
  for (const { at, piece, ends, ctes } of piecesOf(text, closed)) {
    const first = readSqlLiteral(piece, ends);
    /** @type {string[]} */
    const targets = [];
    if (first && !ctes.has(first.target.toLowerCase())) {
      // A SELECT's columns ride its table's line, so one statement stays one row (410).
      targets.push(first.target, ...readSqlColumns(piece, ends).map((col) => `${first.target}::${col}`));
    }
    // Every further FROM / JOIN of a SELECT (520).
    for (const { table, column } of readSqlJoined(piece, ends)) {
      if (!ctes.has(table.toLowerCase())) targets.push(column ? `${table}::${column}` : table);
    }
    const offset = at + piece.length - piece.trimStart().length;
    if (targets.length > 0) out.push({ kind: first ? first.kind : KINDS.select, offset, targets });
  }
  return out;
}

// Each statement and query to read: its offset, text, whether it ends there, CTE names in scope.
/** @returns {{ at: number, piece: string, ends: boolean, ctes: Set<string> }[]} */
function piecesOf(text, closed) {
  if (!OPENING_WORD.test(text)) return [{ at: 0, piece: text, ends: closed, ctes: new Set() }];
  const masked = mask(text);
  if (!OPENS.test(masked)) return [];
  const scopes = scopesOf(masked);
  /** @type {{ start: number, end: number, known: Set<string> }[]} */
  const spans = [];
  /** @type {{ pos: number, word: string, known: Set<string> }[]} */
  const cuts = [];
  /** @type {Set<string>} */
  let names = new Set();
  let current = "with";
  let past = 0;
  for (const found of masked.matchAll(STATEMENT)) {
    const pos = found.index;
    const word = (found[1] ?? "").toLowerCase();
    if (pos < past || scopes[pos] !== -1) continue;
    if (!begins(word, current, masked.slice(0, pos).trimEnd())) continue;
    cuts.push({ pos, word, known: names });
    current = word;
    names = new Set();
    if (word !== "with") continue;
    past = pos + word.length;
    for (;;) {
      CTE.lastIndex = past;
      const cte = CTE.exec(masked);
      if (!cte) break;
      names = new Set([...names, unquote(cte[1] ?? "").toLowerCase()]);
      const start = past + cte[0].length;
      const end = closing(masked, scopes, start);
      spans.push({ start, end, known: names });
      past = Math.min(end + 1, masked.length);
    }
  }
  cuts.forEach(({ pos, word, known }, i) => {
    const end = cuts[i + 1]?.pos ?? masked.length;
    if (word !== "declare" && word !== "set") {
      const stop = masked.indexOf(";", pos); // `…; OPEN @c`: what follows is not its text
      if (word !== "with") spans.push({ start: pos, end: stop < 0 ? end : Math.min(stop, end), known });
      return;
    }
    let from = pos;
    for (;;) {
      SUBQUERY.lastIndex = from;
      const sub = SUBQUERY.exec(masked);
      if (!sub || sub.index >= end) return;
      from = closing(masked, scopes, sub.index + 1);
      spans.push({ start: sub.index + 1, end: from, known: new Set() });
    }
  });
  spans.sort((a, b) => a.start - b.start || a.end - b.end);
  return spans.map(({ start, end, known }) => {
    // A comment before the query is blank in the mask, so the piece starts at its first word.
    const at = end - masked.slice(start, end).trimStart().length;
    const ends = end < masked.length || closed;
    const piece = text.slice(at, end);
    return { at, piece: ends ? piece.replace(/[;\s]+$/, "") : piece, ends, ctes: known };
  });
}

// Does `word` open a new statement, given the one being read and the text before it?
function begins(word, current, before) {
  if (current === "with" || before.endsWith(";")) return true;
  // MERGE … THEN UPDATE, SELECT … FOR UPDATE; a cursor's FOR SELECT is a query.
  if (word !== "select" && /\b(?:then|for)$/i.test(before)) return false;
  if (word === "select") return ["declare", "set", "exec", "execute"].includes(current);
  if (word === "with") return current === "declare" || current === "set";
  if (word === "set") return current !== "update" && current !== "merge";
  if (word.startsWith("exec")) return current !== "insert";
  return current !== "merge";
}

// The offset of the `)` closing the parenthesis opened just before `at`, or the text's end.
function closing(masked, scopes, at) {
  for (let i = at; i < masked.length; i += 1) {
    if (masked[i] === ")" && scopes[i] === scopes[at - 1]) return i;
  }
  return masked.length;
}

// { kind, target, offset } the literal begins, or null. `closed` says the literal is the whole
// string, so its end terminates the object name; a literal cut short by `${…}` or `+` does not.
function readSqlLiteral(text, closed) {
  const head = HEAD.exec(text);
  if (!head) return null;
  let verb = head[2].split(/\s/)[0].toLowerCase();
  if (verb.startsWith("exec")) verb = "exec";
  let start = head[0].length;
  if (verb === "select") return readSelect(text, start, closed, head[1].length);
  if (verb === "exec") {
    RETURN_CODE.lastIndex = start; // `EXEC @rc = dbo.P …`, the return-code capture form
    const rc = RETURN_CODE.exec(text);
    if (rc) start += rc[0].length;
  }
  NAME.lastIndex = start;
  const name = NAME.exec(text);
  if (!name) return null;
  const parts = (name[0].match(PART) || []).map(unquote);
  if (!follows(verb, text.slice(start + name[0].length), parts.length > 1, closed)) return null;
  // A dotted target reaches no method through the bare-name fallback (204); a module
  // whose own qname is `dbo.<name>` still matches exactly, as the qualified form always has.
  if (verb === "exec" && parts.length === 1) parts.unshift(DEFAULT_SCHEMA);
  return { kind: KINDS[verb], target: parts.join("."), offset: head[1].length };
}

// The table a SELECT reads: the first top-level FROM's name, never a temp or derived one.
function readSelect(raw, start, closed, offset) {
  const text = uncommented(raw);
  FROM.lastIndex = start;
  let source = FROM.exec(text);
  while (source && !topLevel(text, start, source.index)) source = FROM.exec(text);
  if (!source) return null;
  NAME.lastIndex = source.index + source[0].length;
  const name = NAME.exec(text);
  if (!name) return null;
  const parts = (name[0].match(PART) || []).map(unquote);
  if (parts.length === 1 && !sourceEnds(text, NAME.lastIndex, closed)) return null;
  return { kind: KINDS.select, target: parts.join("."), offset };
}

// `text` with `--` and block comments blanked in place; a quoted string is kept (520).
function uncommented(text) {
  return text.replace(COMMENT, (/** @type {string} */ m) => (/^[-/]/.test(m) ? blank(m) : m));
}

// A clause follows the unqualified source, after an optional alias, or a closed literal ends.
function sourceEnds(text, at, closed) {
  const rest = text.slice(at);
  if (AFTER_SOURCE.test(rest) || (closed && rest.trim() === "")) return true;
  ALIAS.lastIndex = at;
  const alias = ALIAS.exec(text);
  return alias !== null && AFTER_SOURCE.test(text.slice(ALIAS.lastIndex));
}

// Is `end` outside every parenthesis and quoted string opened since `start`?
function topLevel(text, start, end) {
  let depth = 0;
  let quoted = false;
  for (const char of text.slice(start, end)) {
    if (char === "'") quoted = !quoted;
    else if (!quoted && char === "(") depth += 1;
    else if (!quoted && char === ")") depth -= 1;
  }
  return depth === 0 && !quoted;
}

// The clause T-SQL requires after the name; for DELETE / EXEC on a qualified name, its end.
function follows(verb, rest, qualified, closed) {
  if (CLAUSES[verb].test(rest)) return true;
  if (!qualified || (verb !== "delete" && verb !== "exec")) return false;
  return rest === "" ? closed : END.test(rest);
}

function unquote(part) {
  if (part.startsWith("[")) return part.slice(1, -1).replace(/\]\]/g, "]");
  if (part.startsWith('"')) return part.slice(1, -1).replace(/""/g, '"');
  return part;
}

// Reserved words a SELECT uses that never name a column of its source (410), plus the table hints.
// A date part, `Path` or `Rows` is a common column name, so those are read by place instead. A
// delimited `[Status]` is a name however it is spelled, so only bare words are kept.
const NOT_A_COLUMN = new Set(`select from where and or not null is in like between as on join inner
  left right full outer cross apply order by group having union all distinct top percent case when
  then else end asc desc exists with nolock readuncommitted holdlock updlock rowlock readpast into
  values set insert update delete merge using output declare begin return returns if while go
  create alter view procedure proc function table trigger for of over escape collate pivot unpivot
  except intersect default any some current_timestamp current_user session_user system_user
  identity partition interval`.split(/\s+/));
const STRING = /N?'(?:[^']|'')*'?/gi;
// A quoted string is matched first, so a `--` inside it is text and an apostrophe in a comment is not.
const COMMENT = /'(?:[^']|'')*'?|--[^\r\n]*|\/\*[\s\S]*?(?:\*\/|$)/g;
// A regular identifier: a letter, `_`, `@` or `#`, then letters, digits and `@#$_` — Unicode ones too.
const COLUMN_PART = String.raw`(?:\[(?:[^\]]|\]\])+\]|"(?:[^"]|"")+"|[\p{L}_@#][\p{L}\p{N}_@#$]*)`;
const CHAIN = new RegExp(String.raw`${COLUMN_PART}(?:\s*\.\s*(?:${COLUMN_PART}|\*))*`, "gu");
const BARE_STAR =
  /(?:\bselect\s+(?:distinct\s+)?(?:top\s*\(?\s*(?:\d+|@[\w@#$]+)\s*\)?\s*(?:percent\s+)?)?|,\s*)\*/i;
const DOTTED_STAR = new RegExp(String.raw`(${COLUMN_PART}(?:\s*\.\s*${COLUMN_PART})*)\s*\.\s*\*`, "gu");
const SECOND_SOURCE = /\bjoin\b|\bapply\b/i;
// Words that are syntax, not names: paging, `FOR XML/JSON`, `WITH TIES`, an `INDEX` table hint.
const NOT_NAMES =
  /\boffset\s+\S+\s+rows?\b(?:\s+fetch\s+(?:first|next)\s+\S+\s+rows?\s+only\b)?|\bfor\s+(?:xml|json)\b(?:[^;()]+|\([^()]*\))*|\bwith\s+ties\b|\bindex\s*(?:\([^)]*\)|=\s*[^\s,)]+)|\bis\s+(?:not\s+)?distinct\s+from\b/gi;
// The first argument of a date function is a date part, of CONVERT a type: never a column.
const DATE_PART_ARG = /\b(?:dateadd|datediff|datediff_big|datepart|datename|datetrunc|date_bucket|convert|try_convert)\s*\(\s*$/i;
// A top-N count precedes the select list; any other number or name before a bare word aliases it.
const TOP_N = /\btop\s*\(?\s*(?:\d+|@[\w@#$]+)\s*\)?\s*(?:percent\s*)?(?:with\s+ties\s*)?$/i;
const AFTER_EXPRESSION = /(?:\)|\bend)$/i;
const PRIOR = /(?:\[(?:[^\]]|\]\])+\]|"(?:[^"]|"")+"|[\p{L}\p{N}_@#$]+)$/u;
const ORDER_BY = /\border\s+by\b/gi;
// A clause word after a source's name is that clause, never the source's alias (520).
const CLAUSE_WORD = String.raw`(?!(?:as|on|where|join|inner|left|right|full|cross|outer|apply|order|group|having|union|except|intersect|with|for)\b)`;
const ITEM = new RegExp(
  String.raw`\b(?:from|join|apply)\s+(${COLUMN_PART}(?:\s*\.\s*${COLUMN_PART})*)(?:\s+(?:as\s+)?(${CLAUSE_WORD}${COLUMN_PART}))?`,
  "giu",
);
// A name some other source goes by: a derived table's alias, a comma source's, a parenthesised one's.
const OTHER_ALIAS = new RegExp(
  String.raw`(?:\)\s*|(?:,|\b(?:from|join)\s*\(+)\s*(?!select\b)${COLUMN_PART}(?:\s*\.\s*${COLUMN_PART})*\s+)(?:as\s+)?(${COLUMN_PART})(?![\p{L}\p{N}_@#$]|\s*\.)`,
  "giu",
);
const QUERY_WORD = /\b(select|from|join|apply)\b/gi;
// What ends a further source's name (520): a clause, a hint, its subquery's `)`; a JOIN's `ON`.
const AFTER_JOINED =
  /^\s*(?:(?:where|join|inner|left|right|full|cross|outer|order|group|having|union|except|intersect|with)\b|[;)])/i;
const ON = /^\s*on\b[^=<>]*[=<>]/i;
const PLACEHOLDER = [".", ":", "%", "$", "{"];
const blank = (/** @type {string} */ m) => " ".repeat(m.length);

// The columns a SELECT literal reads of its first FROM's table, first seen, once each (410):
// `alias.col` / `table.col` always — unless another source in the string shares that name; a bare
// name of the outer query (526) only when that table is its one source, never a keyword, call, date
// part, alias, parameter or temp. A `*` on the table gives none: which columns it reads is not known.
function readSqlColumns(text, closed) {
  const found = readSqlLiteral(text, closed);
  if (!found || found.kind !== KINDS.select) return [];
  const target = found.target;
  const masked = mask(text);
  const head = HEAD.exec(masked);
  if (!head) return [];
  const start = head[0].length;
  FROM.lastIndex = start;
  let source = FROM.exec(masked);
  while (source && !topLevel(masked, start, source.index)) source = FROM.exec(masked);
  if (!source) return [];
  const sourceAt = source.index;
  NAME.lastIndex = source.index + source[0].length;
  const name = NAME.exec(masked);
  if (!name) return [];
  const names = new Set([target.toLowerCase(), (target.split(".").pop() ?? target).toLowerCase()]);
  let after = NAME.lastIndex;
  ALIAS.lastIndex = after;
  const alias = ALIAS.exec(masked);
  if (alias) {
    const tokens = alias[0].match(PART) || [];
    const token = tokens[tokens.length - 1] ?? "";
    if (/^[["]/.test(token) || !NOT_A_COLUMN.has(unquote(token).toLowerCase())) {
      names.add(unquote(token).toLowerCase());
      after = ALIAS.lastIndex;
    }
  }
  for (const other of shared(masked, target)) names.delete(other);
  const own = ownQuery(masked);
  if (stars(masked, own, names)) return [];
  const single =
    !SECOND_SOURCE.test(own) &&
    (own.match(FROM) || []).length === 1 &&
    !own.slice(after).trimStart().startsWith(",");
  // A select-list alias may be an ORDER BY key (the one clause that sees it): never a column there.
  let order = -1;
  ORDER_BY.lastIndex = start;
  for (let m = ORDER_BY.exec(masked); m; m = ORDER_BY.exec(masked)) {
    if (topLevel(masked, start, m.index)) order = m.index;
  }
  const aliases = new Set();
  /** @type {string[]} */
  const out = [];
  const seen = new Set();
  CHAIN.lastIndex = start;
  for (let m = CHAIN.exec(masked); m; m = CHAIN.exec(masked)) {
    const before = masked.slice(0, m.index).trimEnd();
    if (PLACEHOLDER.some((mark) => before.endsWith(mark)) || /[0-9]$/.test(masked.slice(0, m.index))) {
      continue;
    }
    const parts = m[0].split(/\s*\.\s*/).map(unquote);
    const column = parts[parts.length - 1] ?? "";
    if (parts.length > 1) {
      if (!names.has(parts.slice(0, -1).join(".").toLowerCase()) || column === "*") continue;
    } else if (!single || own[m.index] === " " || (m.index >= sourceAt && m.index < after)) {
      continue;
    } else {
      const rest = masked.slice(m.index + m[0].length);
      if (excluded(m[0], rest, before)) continue;
      if (aliasPlace(rest, before)) {
        if (m.index < sourceAt) aliases.add(column.toLowerCase());
        continue;
      }
      if (order >= 0 && m.index > order && aliases.has(column.toLowerCase())) continue;
    }
    if (!seen.has(column.toLowerCase())) {
      seen.add(column.toLowerCase());
      out.push(column);
    }
  }
  return out;
}

// `text` with comments, quoted strings and name-like syntax blanked, every offset kept.
function mask(text) {
  return uncommented(text).replace(STRING, blank).replace(NOT_NAMES, blank);
}

// `masked` with every subquery blanked: what is left belongs to the outer query (526).
function ownQuery(masked) {
  let own = masked;
  for (const { start, end } of subqueriesOf(masked, scopesOf(masked))) {
    own = own.slice(0, start) + " ".repeat(end - start) + own.slice(end);
  }
  return own;
}

// Each parenthesised SELECT, the nested ones too.
function subqueriesOf(masked, scopes) {
  SUBQUERY.lastIndex = 0;
  return [...masked.matchAll(SUBQUERY)].map((sub) => ({
    start: sub.index + sub[0].length - "select".length,
    end: closing(masked, scopes, sub.index + 1),
  }));
}

const dotted = (/** @type {string} */ chain) => chain.split(/\s*\.\s*/).map(unquote).join(".");

// What a SELECT reads beyond its first FROM and that table's columns (520): `{ table, column }`, the
// column null for the table itself. Every FROM / JOIN source of every query in the string. A column
// binds by a name one table in the whole string goes by, or as `readSqlColumns` reads its own
// subquery (526); a `*` on a table gives none.
function readSqlJoined(text, closed) {
  const head = HEAD.exec(text);
  if (!head || (head[2] ?? "").toLowerCase() !== "select") return [];
  const masked = mask(text);
  const scopes = scopesOf(masked);
  const owners = ownersOf(masked);
  const stars = new Set();
  for (const m of masked.matchAll(new RegExp(BARE_STAR.source, "gi"))) {
    stars.add(scopes[m.index + m[0].length - 1]);
  }
  const starred = new Set();
  for (const m of masked.matchAll(DOTTED_STAR)) {
    for (const owner of owners.get(dotted(m[1] ?? "").toLowerCase()) ?? []) starred.add(owner);
  }
  const reading = sourcesOf(masked, scopes);
  /** @type {Map<string, string>} */
  const tables = new Map();
  const sure = new Set();
  for (const item of masked.matchAll(ITEM)) {
    const name = item[1] ?? "";
    const table = dotted(name);
    const rest = masked.slice(nameEnd(item));
    const cut = (!closed && rest === "") || rest.startsWith(".");
    if (!reading.has(item.index) || /^[@#]/.test(table) || cut) continue;
    // A table-valued function, or a hint without WITH.
    if (NOT_A_COLUMN.has(name.toLowerCase()) || rest.trimStart().startsWith("(")) continue;
    const key = table.toLowerCase();
    if (!tables.has(key)) tables.set(key, table);
    // As a first FROM: a bare name needs what follows it, a qualified one does not (390).
    const join = /^join/i.test(item[0]);
    const ends = [rest, masked.slice(item.index + item[0].length)].some(
      (at) => AFTER_JOINED.test(at) || (join && ON.test(at)),
    );
    if (ends || table.includes(".") || (closed && rest.trim() === "")) sure.add(key);
    if (stars.has(scopes[item.index])) starred.add(key);
  }
  /** @type {Map<string, string[]>} */
  const named = new Map();
  CHAIN.lastIndex = head[0].length;
  for (let m = CHAIN.exec(masked); m; m = CHAIN.exec(masked)) {
    const before = masked.slice(0, m.index);
    const rest = masked.slice(CHAIN.lastIndex);
    const chain = dotted(m[0]);
    const dot = chain.lastIndexOf(".");
    const column = chain.slice(dot + 1);
    const owner = [...(owners.get(chain.slice(0, Math.max(dot, 0)).toLowerCase()) ?? [])];
    if (owner.length !== 1 || column === "*") continue;
    if (rest.trimStart().startsWith("(") || /[0-9]$/.test(before)) continue;
    if (PLACEHOLDER.some((mark) => before.trimEnd().endsWith(mark))) continue;
    named.set(owner[0], [...(named.get(owner[0]) ?? []), column]);
  }
  for (const { start, end } of subqueriesOf(masked, scopes)) {
    const piece = text.slice(start, end);
    const whole = closed || end < masked.length;
    const key = (readSqlLiteral(piece, whole)?.target ?? "").toLowerCase();
    if (!tables.has(key)) continue;
    named.set(key, [...(named.get(key) ?? []), ...readSqlColumns(piece, whole)]);
  }
  const first = readSqlLiteral(text, closed);
  const seen = new Set();
  if (first) {
    seen.add(first.target.toLowerCase());
    for (const c of readSqlColumns(text, closed)) seen.add(`${first.target}::${c}`.toLowerCase());
  }
  /** @type {{ table: string, column: string | null }[]} */
  const out = [];
  for (const [key, table] of tables) {
    const columns = starred.has(key) ? [] : (named.get(key) ?? []);
    if (!sure.has(key) && columns.length === 0) continue;
    for (const column of [null, ...columns]) {
      const entry = column === null ? key : `${key}::${column.toLowerCase()}`;
      if (seen.has(entry)) continue;
      seen.add(entry);
      out.push({ table, column });
    }
  }
  return out;
}

// Per character, the offset of the parenthesis it sits in; -1 outside every one.
function scopesOf(masked) {
  const opened = [-1];
  /** @type {number[]} */
  const out = [];
  for (let at = 0; at < masked.length; at += 1) {
    if (masked[at] === ")" && opened.length > 1) opened.pop();
    out.push(opened[opened.length - 1] ?? -1);
    if (masked[at] === "(") opened.push(at);
  }
  return out;
}

// Offsets of each FROM that follows its own query's SELECT, and of each JOIN after that FROM.
function sourcesOf(masked, scopes) {
  const state = new Map();
  const out = new Set();
  for (const word of masked.matchAll(QUERY_WORD)) {
    const scope = scopes[word.index];
    const name = word[0].toLowerCase();
    if (name === "select") {
      state.set(scope, name);
    } else if (state.get(scope) === (name === "from" ? "select" : "from")) {
      state.set(scope, "from");
      out.add(word.index);
    } else {
      state.set(scope, "");
    }
  }
  return out;
}

// Where an ITEM match's table name ends.
function nameEnd(item) {
  return item.index + (/^\w+\s+/.exec(item[0]) ?? [""])[0].length + (item[1] ?? "").length;
}

// Each name a source goes by, with the tables going by it; `""` stands for no table.
function ownersOf(masked) {
  /** @type {Map<string, Set<string>>} */
  const out = new Map();
  const add = (/** @type {string} */ name, /** @type {string} */ table) => {
    out.set(name, (out.get(name) ?? new Set()).add(table));
  };
  for (const item of masked.matchAll(ITEM)) {
    if (masked[nameEnd(item)] === ".") continue; // `dbo.${x}`: the name is cut at its schema
    const table = dotted(item[1] ?? "").toLowerCase();
    add(table, table);
    add(table.split(".").pop() ?? table, table);
    if (item[2]) add(unquote(item[2]).toLowerCase(), table);
  }
  for (const other of masked.matchAll(OTHER_ALIAS)) add(unquote(other[1] ?? "").toLowerCase(), "");
  return out;
}

// Names another source also goes by — an alias reused in a subquery binds neither.
function shared(masked, target) {
  const key = target.toLowerCase();
  return [...ownersOf(masked)].filter(([, t]) => t.size !== 1 || !t.has(key)).map(([name]) => name);
}

// A bare word that is never a column: a keyword, call, parameter, temp, date part, CONVERT type or
// collation name.
function excluded(token, after, before) {
  const lower = unquote(token).toLowerCase();
  if (/^[@#]/.test(token) || (!/^[["]/.test(token) && NOT_A_COLUMN.has(lower))) return true;
  return after.trimStart().startsWith("(") || DATE_PART_ARG.test(before) || /\bcollate$/i.test(before);
}

// A word where an alias stands: `x = expr` opening a select item, after `AS`, `)` or `END`, or
// straight after another name or number — never a top-N count's next word.
function aliasPlace(after, before) {
  if (/^\s*=(?!=)/.test(after) && (/(?:,|\bselect|\bdistinct)$/i.test(before) || TOP_N.test(before))) {
    return true;
  }
  if (/\bas$/i.test(before)) return true;
  if (TOP_N.test(before)) return false;
  if (AFTER_EXPRESSION.test(before)) return true;
  const prior = PRIOR.exec(before);
  if (!prior) return false;
  return /^[["0-9]/.test(prior[0]) || !NOT_A_COLUMN.has(prior[0].toLowerCase());
}

// Does the select list read the source with `*` — bare, or `t.*` naming it?
function stars(masked, own, names) {
  if (BARE_STAR.test(own)) return true;
  DOTTED_STAR.lastIndex = 0;
  for (let m = DOTTED_STAR.exec(masked); m; m = DOTTED_STAR.exec(masked)) {
    const key = (m[1] ?? "").split(/\s*\.\s*/).map(unquote).join(".").toLowerCase();
    if (names.has(key)) return true;
  }
  return false;
}

module.exports = { readSqlStatements };
