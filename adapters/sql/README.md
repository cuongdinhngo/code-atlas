# T-SQL adapter (tier 1a + tier 2)

Parses Transact-SQL into the code-atlas contract vocabulary. Self-contained: its runtime lives here
and never reaches the Python core (R8.1). Tasks 184 (tier 1a) and 022 (tier 2). Every `File` node
carries `extra.dialect = "tsql"` so a reader of the index sees which dialect was read (task 228) —
`META_FIELDS` is frozen, so the handshake stays `name: "sql"`.

Reserved words are refused as object names only when written **bare**: delimiting is SQL's own way
to name an object after a keyword, so `CREATE TABLE [dbo].[Key]` is a real table and `readIdent`
carries a `delimited` flag for the refusal to read.

## Runtime

- **Node.js ≥ 18.** That is the whole runtime — the scanner has **zero production dependencies**.
  `typescript` and `@types/node` are dev-only, for the R6.6 analyser.

Parsing is a **streaming DDL/`EXEC` scanner**, not a parser building a syntax tree. `fs.readSync`
fills a fixed 64 KB buffer and lines are handed off as they complete, so peak memory is flat in file
bytes. That is a requirement, not an optimisation: the anchor's normal shape is one ~240k-line file,
and building a whole-file tree over it is the failure mode the PHP adapter already has.

## What it emits

| Construct | Emitted as | Tier |
|---|---|---|
| `CREATE`/`ALTER`/`CREATE OR ALTER` `PROC`/`PROCEDURE`, `FUNCTION` | `Function` node | 1a |
| `EXEC` / `EXECUTE <name>` | bare `CALLS` edge at `RESOLVED` | 1a |
| `EXEC (@sql)`, `EXEC @var`, `sp_executesql` | `CALLS` edge at **`DYNAMIC`**, target `(dynamic)` | 1a |
| a `PROC`/`PROCEDURE` created with no schema, `P` | `ALIASES` edge `dbo.P` → `P` at **`HEURISTIC`** | 1a |
| `CREATE TABLE`, `ALTER TABLE … ADD <col>` | `Table` + `Column` nodes on `CONTAINS` | 2 |
| a column's `DEFAULT`, either spelling | `Column.extra.default` | 2 |
| `INSERT` / `UPDATE` naming columns | `WRITES` edge per column | 2 |
| `INSERT` / `UPDATE` naming none | one `WRITES` edge onto the **`Table`** | 2 |
| `DELETE` / `TRUNCATE` / `MERGE…DELETE` | one `DELETES` edge onto the **`Table`** | 2 |
| a `FROM` / `JOIN` source of a `SELECT`, `INSERT … SELECT`, `UPDATE … FROM` or `DELETE … FROM` | one `READS` edge per table, on its own line — never the statement's write target, `inserted`/`deleted`, a `#temp`/`@table`, a CTE name or a table-valued function (390); plus a `READS` onto `T::col` for each column it names as `alias.col`, or bare beside the one source of its own query in a pure `SELECT` or a subquery — never after `select *` (410, 526) | 2 |
| `UPDATE c …` / `DELETE c …` `FROM dbo.T c` (an alias) | the edge lands on the top-level `FROM` / `JOIN` source `dbo.T`; a subquery's own `c` never shadows it (328, 333) | 2 |
| `CREATE`/`ALTER`/`CREATE OR ALTER` `VIEW` | `View` node; its `FROM` / `JOIN` sources are `READS` from it, and `ALTER` / `CREATE OR ALTER` an `ALTERS` edge from the file (402) | 2 |
| a routine or view in a Flyway versioned migration, `V<version>__<description>.sql` | `extra.migration_version`, the version dotted (`V1_5__x.sql` → `1.5`), so the highest one answers `read_symbol` (403) | 2 |
| `CREATE`/`ALTER`/`CREATE OR ALTER` `TRIGGER` | `Function` node, `extra.object_type = "trigger"` | 2 |
| every object's span | `extra.body_hash`, a fingerprint that ignores comments, keyword case, a needless `[ ]` / `" "`, the opening `CREATE` / `ALTER` / `CREATE OR ALTER` and line breaks — a literal keeps its text (384, 437) | 2 |
| literal `ALTER TABLE` | `ALTERS` edge from the file onto the `Table` at `RESOLVED` (321) | 2 |
| a routine, trigger or view created by the whole text of an `EXEC('…')` / `sp_executesql N'…'` | the same node and body edges as outside a string, on the file's own lines; where the file also defines it in plain code, that one stands (539). A text joined with `+`, held in a variable, over 64 KB or run `AT` another server is not read: the file carries `dynamic_sql` | 2 |
| `ALTER TABLE` or `(CREATE OR) ALTER PROC`/`FUNCTION`/`TRIGGER` inside a string an `EXEC` / `sp_executesql` runs | `ALTERS` edge at **`DYNAMIC`** — a name read from a string, a claim, never a fact (321) | 2 |
| standalone `ALTER TABLE … ADD … FOREIGN KEY` | `ForeignKey` node, `CONTAINS`-owned by its table (`extra`: `parent_table`, `referenced_table`, `columns`) | 2 |

A foreign key declared **inside a `CREATE TABLE` body** stays a `REFERENCES` edge (task 224); a
**standalone `ALTER … ADD … FOREIGN KEY`** (the `_fk_constraints.sql` shape) is a `ForeignKey` node
(task 236), so a table's DDL site and a constraint on it never collide as two `Table` rows.

**Nothing else.** `MERGE` and the PHP↔SQL crossing are out of scope — see the task
for the tier split and why each waits. A `MERGE` writes nothing the graph records; it is a feature
bound, deliberately not a silent partial answer.

A dynamic call site is **emitted, never dropped and never `RESOLVED`**: the call happened, and what
an unlinkable edge means is the core's decision, not the adapter's (R3.3).

### Two things tier 2 records rather than guesses

- **A writer that names no columns** — `INSERT INTO t SELECT …` — writes the `Table`, not each of
  its columns. The **target kind** carries that distinction, so *"which writers omit column C"* can
  separate an omitter from a writer it simply cannot measure (R5.6). The confidence tier is left to
  say what it is for: how sure the adapter is of the target.
- **A `DEFAULT` holding a string literal.** The scanner drops literal bodies so a keyword inside one
  is never read as code; a dropped body leaves `'…'`, so `DEFAULT ''` (a genuinely empty default)
  and `DEFAULT 'N'` (elided) stay distinguishable.

Both `DEFAULT` spellings reach the same `Column`: inline (`ChangeUser varchar(50) DEFAULT
(user_name())`) and the named constraint a migration usually writes (`ALTER TABLE t ADD CONSTRAINT
DF_x DEFAULT (…) FOR ChangeUser`) — one column node, filled in by whichever arrives.

## Qualified names

A SQL object's qname is **schema-qualified and file-independent** — `dbo.Insert_AC_Trans_v1` — because
the database, not the file, is its container (CONVENTION §3). That is what lets an `EXEC` in one file
link to a procedure declared in another. Delimiters are dropped, so `[dbo].[My Proc]`, `"dbo"."My Proc"`
and `dbo.[My Proc]` are one name. An unqualified `EXEC Foo` stays `Foo`: the default schema is a server
setting, not a fact in the file. A procedure created with no schema keeps the qname `Foo` too, plus a
`HEURISTIC` alias `dbo.Foo`, T-SQL's default when the server leaves it unchanged, so a host string's
unqualified `EXEC Foo`, read as `dbo.Foo`, reaches it (386). The adapter announces
`case_insensitive_routines`, T-SQL's rule under its default collation: a call that misses exactly links
by casefold to one routine — `exec insert_order` reaches `dbo.Insert_Order`, `exec SALES.p` only within
`sales` — two or more stay unlinked, and every unlinked call is counted in `exec_unresolved` (448).

## Static analysis (R6.6)

`npm run check` runs `tsc --checkJs` at **full `strict`, `noImplicitAny` included**. Unlike the TS
adapter (task 150), this source carries JSDoc types from its first commit, so there is no untyped
legacy to defer and no flag held off. No baseline, no `@ts-nocheck`, no suppression.

## Protocol

`node index.js --server` announces the adapter once, then answers one `\n`-framed JSON request per
line (§4.1). `node index.js --file <path>` answers once and exits — the one-shot mode the conformance
suite drives.
