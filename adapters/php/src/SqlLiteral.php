<?php

declare(strict_types=1);

namespace CodeAtlas\Php;

/**
 * Recognise the SHAPE of a T-SQL write or EXEC at the start of a string literal (task 335).
 *
 * Statement grammar only — never a wrapper method's name (R2.2) and never a SQL parse (R1.4): a
 * leading keyword, one object name, and the clause T-SQL requires after it. Prose such as
 * "Update settings" or "Insert into cart" lacks that clause and reads as nothing.
 */
final class SqlLiteral
{
    /** Leading keyword → the edge kind it writes. */
    private const KINDS = [
        'insert' => 'WRITES',
        'update' => 'WRITES',
        'merge' => 'WRITES',
        'delete' => 'DELETES',
        'exec' => 'CALLS',
        'select' => 'READS',
    ];

    /** What must follow the object name for the text to be that statement. */
    private const CLAUSES = [
        'insert' => '/\A\s*(?:\(|values\b|select\b|default\s+values\b|output\b|with\s*\()/i',
        'update' => '/\A\s*(?:set\b|with\s*\()/i',
        'merge' => '/\A\s*(?:with\s*\([^)]*\)\s*)?(?:as\s+)?(?:[A-Za-z_]\w*\s+)?using\b/i',
        'delete' => '/\A\s*(?:where\b|output\b|with\s*\()/i',
        'exec' => '/\A\s+(?:@|\?|:[A-Za-z_]|N?\'|-?\d)/',
    ];

    /** An unqualified procedure resolves in the caller's default schema: `dbo` in T-SQL (386). */
    private const DEFAULT_SCHEMA = 'dbo';

    private const NAME_PART = '(?:\[(?:[^\]]|\]\])+\]|"(?:[^"]|"")+"|[A-Za-z_][\w@#$]*)';

    /** An unqualified SELECT source must be followed by a clause, or end a closed literal (390). */
    private const AFTER_SOURCE =
        '/\A\s*(?:(?:where|join|inner|left|right|full|cross|order|group|having|union|with)\b|;)/i';

    /** What may stand before the first query of a literal (523): a CTE, a DECLARE, a SET. */
    private const OPENING = '(?:with\s+' . self::NAME_PART . '\s*(?:\([^()]*\)\s*)?as\s*\('
        . '|declare\s+(?:@|\w+\s+(?:\w+\s+)?cursor\b)|set\s+(?:@\w+\s*[-+*\/%&|^]?=|transaction\s+isolation\b'
        . '|(?:language|dateformat|datefirst|rowcount|lock_timeout|textsize|deadlock_priority)\s'
        . '|[a-z_]+(?:\s+[a-z_.]+)?\s+(?:on|off)\b))';

    /** The first word of a statement, wherever it stands in the text. */
    private const STATEMENT = '/\b(?=' . self::OPENING
        . '|(?:select|insert\s+into|update|merge\s+into|delete\s+from|exec(?:ute)?)\b)([a-z]+)/i';

    /** One `name (columns) AS (` of a WITH list. */
    private const CTE = '/\G[\s,]*(' . self::NAME_PART . ')\s*(?:\([^()]*\)\s*)?as\s*\(/i';

    /**
     * Every statement ``$text`` holds that names a table or procedure, in order (523).
     *
     * One, unless the text opens with ``WITH``, ``DECLARE`` or ``SET``: then each later statement,
     * each CTE's own query and each subquery of a DECLARE or SET. A CTE's name is no table.
     *
     * @return list<array{kind: string, offset: int, targets: list<string>}>
     */
    public static function statements(string $text, bool $closed): array
    {
        $out = [];
        foreach (self::pieces($text, $closed) as [$at, $piece, $ends, $ctes]) {
            $first = self::read($piece, $ends);
            $targets = [];
            if ($first !== null && !isset($ctes[strtolower($first['target'])])) {
                $targets[] = $first['target'];
                // A SELECT's columns ride its table's line, so one statement stays one row (410).
                foreach (self::columns($piece, $ends) as $column) {
                    $targets[] = $first['target'] . '::' . $column;
                }
            }
            // Every further FROM / JOIN of a SELECT (520).
            foreach (self::joined($piece, $ends) as [$table, $column]) {
                if (!isset($ctes[strtolower($table)])) {
                    $targets[] = $column === null ? $table : $table . '::' . $column;
                }
            }
            if ($targets !== []) {
                $out[] = [
                    'kind' => $first['kind'] ?? self::KINDS['select'],
                    'offset' => $at + strlen($piece) - strlen(ltrim($piece)),
                    'targets' => $targets,
                ];
            }
        }

        return $out;
    }

    /**
     * ``[offset, text, closed, CTE names in scope]`` of each statement and query to read.
     *
     * @return list<array{int, string, bool, array<string, true>}>
     */
    private static function pieces(string $text, bool $closed): array
    {
        if (preg_match('/\A[\s;]*(?:with|declare|set)\b/i', $text) !== 1) {
            return [[0, $text, $closed, []]];
        }
        $masked = self::masked($text);
        if (preg_match('/\A[\s;]*' . self::OPENING . '/i', $masked) !== 1) {
            return [];
        }
        $scopes = self::scopes($masked);
        $length = strlen($masked);
        $spans = [];
        $cuts = [];
        $names = [];
        $current = 'with';
        $past = 0;
        preg_match_all(self::STATEMENT, $masked, $all, PREG_OFFSET_CAPTURE);
        foreach ($all[1] as [$word, $pos]) {
            $word = strtolower($word);
            if ($pos < $past || $scopes[$pos] !== -1) {
                continue;
            }
            if (!self::begins($word, $current, rtrim(substr($masked, 0, $pos)))) {
                continue;
            }
            $cuts[] = [$pos, $word, $names];
            $current = $word;
            $names = [];
            if ($word !== 'with') {
                continue;
            }
            $past = $pos + strlen($word);
            while (preg_match(self::CTE, $masked, $cte, 0, $past) === 1) {
                $names[strtolower(self::unquote($cte[1]))] = true;
                $open = $past + strlen($cte[0]);
                $past = self::closing($masked, $scopes, $open);
                $spans[] = [$open, $past, $names];
                $past = min($past + 1, $length);
            }
        }
        foreach ($cuts as $i => [$pos, $word, $known]) {
            $end = $cuts[$i + 1][0] ?? $length;
            if ($word !== 'declare' && $word !== 'set') {
                if ($word !== 'with') {
                    $stop = strpos($masked, ';', $pos);  // `…; OPEN @c`: what follows is not its text
                    $spans[] = [$pos, $stop === false ? $end : min($stop, $end), $known];
                }
                continue;
            }
            while (preg_match('/\(\s*select\b/i', $masked, $sub, PREG_OFFSET_CAPTURE, $pos) === 1) {
                if ($sub[0][1] >= $end) {
                    break;
                }
                $pos = self::closing($masked, $scopes, $sub[0][1] + 1);
                $spans[] = [$sub[0][1] + 1, $pos, []];
            }
        }
        sort($spans);
        $out = [];
        foreach ($spans as [$start, $end, $known]) {
            $piece = substr($text, $start, $end - $start);
            $ends = $end < $length || $closed;
            // A comment before the query is blank in the mask, so the piece starts at its first word.
            $lead = strspn($masked, " \t\r\n", $start, $end - $start);
            $piece = $ends ? rtrim(substr($piece, $lead), "; \t\r\n") : substr($piece, $lead);
            $out[] = [$start + $lead, $piece, $ends, $known];
        }

        return $out;
    }

    /** Does ``$word`` open a new statement, given the one being read and the text before it? */
    private static function begins(string $word, string $current, string $before): bool
    {
        if ($current === 'with' || str_ends_with($before, ';')) {
            return true;
        }
        if ($word !== 'select' && preg_match('/\b(?:then|for)\z/i', $before) === 1) {
            return false;  // MERGE … THEN UPDATE, SELECT … FOR UPDATE
        }

        return match ($word) {
            'select' => in_array($current, ['declare', 'set', 'exec', 'execute'], true),
            'with' => in_array($current, ['declare', 'set'], true),
            'set' => $current !== 'update' && $current !== 'merge',
            'exec', 'execute' => $current !== 'insert',
            default => $current !== 'merge',
        };
    }

    /**
     * The offset of the `)` closing the parenthesis opened just before ``$at``, or the text's end.
     *
     * @param list<int> $scopes
     */
    private static function closing(string $masked, array $scopes, int $at): int
    {
        for ($i = $at, $end = strlen($masked); $i < $end; ++$i) {
            if ($masked[$i] === ')' && $scopes[$i] === $scopes[$at - 1]) {
                return $i;
            }
        }

        return strlen($masked);
    }

    /**
     * The statement ``$text`` begins, or null.
     *
     * ``$closed`` says the literal is the whole string: its end then terminates the object name.
     * A literal cut short by interpolation or concatenation needs the name ended inside it.
     *
     * @return array{kind: string, target: string, offset: int}|null offset = keyword's byte offset
     */
    public static function read(string $text, bool $closed): ?array
    {
        $head = '/\A(\s*)(insert\s+into|update|merge\s+into|delete\s+from|exec(?:ute)?|select)\s+/i';
        if (preg_match($head, $text, $m) !== 1) {
            return null;
        }
        $verb = strtolower(substr($m[2], 0, (int) strcspn($m[2], " \t\r\n")));
        $verb = str_starts_with($verb, 'exec') ? 'exec' : $verb;
        $name = '/\G' . self::NAME_PART . '(?:\s*\.\s*' . self::NAME_PART . ')*/';
        $start = strlen($m[0]);
        if ($verb === 'select') {
            return self::readSelect($text, $start, $closed, $name, strlen($m[1]));
        }
        if ($verb === 'exec' && preg_match('/\G@[A-Za-z_]\w*\s*=\s*/', $text, $rc, 0, $start) === 1) {
            $start += strlen($rc[0]);  // `EXEC @rc = dbo.P …` — the return-code capture form
        }
        if (preg_match($name, $text, $n, 0, $start) !== 1) {
            return null;
        }
        $rest = substr($text, $start + strlen($n[0]));
        $parts = self::parts($n[0]);
        $qualified = count($parts) > 1;
        if (!self::follows($verb, $rest, $qualified, $closed)) {
            return null;
        }
        if ($verb === 'exec' && !$qualified) {
            // A dotted target reaches no method through the bare-name fallback (204); a module
            // whose own qname is `dbo.<name>` still matches exactly, as the qualified form always has.
            array_unshift($parts, self::DEFAULT_SCHEMA);
        }

        return ['kind' => self::KINDS[$verb], 'target' => implode('.', $parts), 'offset' => strlen($m[1])];
    }

    /**
     * The table a SELECT reads: the first FROM's name, never a temp table or a derived one (390).
     *
     * @return array{kind: string, target: string, offset: int}|null
     */
    private static function readSelect(
        string $text,
        int $start,
        bool $closed,
        string $name,
        int $offset,
    ): ?array {
        $text = self::uncommented($text);
        $at = null;
        preg_match_all('/\bfrom\s+/i', $text, $froms, PREG_OFFSET_CAPTURE, $start);
        foreach ($froms[0] as [$word, $pos]) {
            if (self::topLevel($text, $start, $pos)) {
                $at = $pos + strlen($word);
                break;
            }
        }
        if ($at === null || preg_match($name, $text, $n, 0, $at) !== 1) {
            return null;
        }
        $parts = self::parts($n[0]);
        if (count($parts) === 1 && !self::sourceEnds($text, $at + strlen($n[0]), $closed)) {
            return null;
        }

        return ['kind' => self::KINDS['select'], 'target' => implode('.', $parts), 'offset' => $offset];
    }

    /** ``$text`` with ``--`` and block comments blanked in place; a quoted string is kept (520). */
    private static function uncommented(string $text): string
    {
        return preg_replace_callback(
            self::COMMENT,
            /** @param array<string> $m */
            static fn (array $m): string => in_array($m[0][0], ['-', '/'], true) ? self::blank($m) : $m[0],
            $text,
        ) ?? $text;
    }

    /** A clause follows the unqualified source, after an optional alias, or a closed literal ends. */
    private static function sourceEnds(string $text, int $at, bool $closed): bool
    {
        $rest = substr($text, $at);
        if (preg_match(self::AFTER_SOURCE, $rest) === 1 || ($closed && trim($rest) === '')) {
            return true;
        }
        // `FROM users u WHERE` / `FROM users AS u WHERE`: an alias still needs the clause after it.
        if (preg_match('/\G\s+(?:as\s+)?' . self::NAME_PART . '/i', $text, $alias, 0, $at) !== 1) {
            return false;
        }

        return preg_match(self::AFTER_SOURCE, substr($text, $at + strlen($alias[0]))) === 1;
    }

    /** Is ``$end`` outside every parenthesis and quoted string opened since ``$start``? */
    private static function topLevel(string $text, int $start, int $end): bool
    {
        $depth = 0;
        $quoted = false;
        foreach (str_split(substr($text, $start, $end - $start)) as $char) {
            if ($char === "'") {
                $quoted = !$quoted;
            } elseif (!$quoted && $char === '(') {
                ++$depth;
            } elseif (!$quoted && $char === ')') {
                --$depth;
            }
        }

        return $depth === 0 && !$quoted;
    }

    /** The clause T-SQL requires after the name, or — DELETE / EXEC on a qualified name — its end. */
    private static function follows(string $verb, string $rest, bool $qualified, bool $closed): bool
    {
        if (preg_match(self::CLAUSES[$verb], $rest) === 1) {
            return true;
        }
        if (!$qualified || ($verb !== 'delete' && $verb !== 'exec')) {
            return false;
        }
        // The statement ends: at the literal's close, or `;`, or only whitespace before an open end.
        return $rest === '' ? $closed : preg_match('/\A\s*(?:;|\z)/', $rest) === 1;
    }

    /**
     * Reserved words a SELECT uses that never name a column of its source (410), plus the table
     * hints. A date part, `Path` or `Rows` is a common column name, so those are read by place.
     * A delimited `[Status]` is a name however it is spelled, so only bare words count.
     */
    private const NOT_A_COLUMN = 'select from where and or not null is in like between as on join'
        . ' inner left right full outer cross apply order by group having union all distinct top'
        . ' percent case when then else end asc desc exists with nolock readuncommitted holdlock'
        . ' updlock rowlock readpast into values set insert update delete merge using output'
        . ' declare begin return returns if while go create alter view procedure proc function'
        . ' table trigger for of over escape collate pivot unpivot except intersect default any'
        . ' some current_timestamp current_user session_user system_user identity partition interval';

    /** A regular identifier: a letter, `_`, `@` or `#`, then letters, digits, `@#$_` — Unicode too. */
    private const COLUMN_PART = '(?:\[(?:[^\]]|\]\])+\]|"(?:[^"]|"")+"|[\p{L}_@#][\p{L}\p{N}_@#$]*)';

    /** Words that are syntax, not names: paging, `FOR XML/JSON`, `WITH TIES`, an `INDEX` hint. */
    private const NOT_NAMES = '/\boffset\s+\S+\s+rows?\b(?:\s+fetch\s+(?:first|next)\s+\S+\s+rows?\s+only\b)?'
        . '|\bfor\s+(?:xml|json)\b(?:[^;()]+|\([^()]*\))*|\bwith\s+ties\b|\bindex\s*(?:\([^)]*\)|=\s*[^\s,)]+)'
        . '|\bis\s+(?:not\s+)?distinct\s+from\b/i';

    /** A quoted string first, so a `--` inside it is text and an apostrophe in a comment is not. */
    private const COMMENT = "~'(?:[^']|'')*+'?|--[^\r\n]*|/\*.*?(?:\*/|\z)~s";

    /** A clause word after a source's name is that clause, never the source's alias (520). */
    private const CLAUSE_WORD = '(?!(?:as|on|where|join|inner|left|right|full|cross|outer|apply|order'
        . '|group|having|union|except|intersect|with|for)\b)';

    /** One FROM / JOIN / APPLY item: its name, then its alias. */
    private const ITEM = '/\b(?:from|join|apply)\s+(' . self::COLUMN_PART . '(?:\s*\.\s*' . self::COLUMN_PART
        . ')*)(?:\s+(?:as\s+)?(' . self::CLAUSE_WORD . self::COLUMN_PART . '))?/i';

    /** A name some other source goes by: a derived table's alias, a comma or parenthesised source's. */
    private const OTHER_ALIAS = '/(?:\)\s*|(?:,|\b(?:from|join)\s*\(+)\s*(?!select\b)' . self::COLUMN_PART
        . '(?:\s*\.\s*' . self::COLUMN_PART . ')*\s+)(?:as\s+)?(' . self::COLUMN_PART
        . ')(?![\p{L}\p{N}_@#$]|\s*\.)/i';

    /** What ends a further source's name (520): a clause, a hint, its subquery's `)`; a JOIN's `ON`. */
    private const AFTER_JOINED = '/\A\s*(?:(?:where|join|inner|left|right|full|cross|outer|order|group'
        . '|having|union|except|intersect|with)\b|[;)])/i';

    private const ON = '/\A\s*on\b[^=<>]*[=<>]/i';

    private const BARE_STAR = '/(?:\bselect\s+(?:distinct\s+)?(?:top\s*\(?\s*(?:\d+|@[\w@#$]+)\s*\)?'
        . '\s*(?:percent\s+)?)?|,\s*)\*/i';

    private const DOTTED_STAR = '/(' . self::COLUMN_PART . '(?:\s*\.\s*' . self::COLUMN_PART . ')*)\s*\.\s*\*/';

    /** The first argument of a date function is a date part, of CONVERT a type: never a column. */
    private const DATE_PART_ARG = '/\b(?:dateadd|datediff|datediff_big|datepart|datename|datetrunc'
        . '|date_bucket|convert|try_convert)\s*\(\s*\z/i';

    /** A top-N count precedes the select list; any other number or name before a word aliases it. */
    private const TOP_N = '/\btop\s*\(?\s*(?:\d+|@[\w@#$]+)\s*\)?\s*(?:percent\s*)?(?:with\s+ties\s*)?\z/i';

    /**
     * The columns a SELECT literal reads of its first FROM's table, first seen, once each (410).
     *
     * ``alias.col`` / ``table.col`` always — unless another source in the string shares that
     * name; a bare name of the outer query (526) only when that table is its one source, never a
     * keyword, call, date part, alias, parameter or temp. A ``*`` on the table gives none.
     *
     * @return list<string>
     */
    public static function columns(string $text, bool $closed): array
    {
        $found = self::read($text, $closed);
        if ($found === null || $found['kind'] !== self::KINDS['select']) {
            return [];
        }
        $target = $found['target'];
        $masked = self::masked($text);
        if (preg_match('/\A\s*select\s+/i', $masked, $h) !== 1) {
            return [];
        }
        $start = strlen($h[0]);
        $at = null;
        preg_match_all('/\bfrom\s+/i', $masked, $froms, PREG_OFFSET_CAPTURE, $start);
        foreach ($froms[0] as [$word, $pos]) {
            if (self::topLevel($masked, $start, $pos)) {
                $at = [$pos, $pos + strlen($word)];
                break;
            }
        }
        $name = '/\G' . self::NAME_PART . '(?:\s*\.\s*' . self::NAME_PART . ')*/';
        if ($at === null || preg_match($name, $masked, $n, 0, $at[1]) !== 1) {
            return [];
        }
        $words = self::words();
        $parts = explode('.', $target);
        $names = [strtolower($target) => true, strtolower(self::last($parts)) => true];
        $after = $at[1] + strlen($n[0]);
        if (preg_match('/\G\s+(?:as\s+)?' . self::NAME_PART . '/i', $masked, $alias, 0, $after) === 1) {
            $tokens = self::tokens($alias[0], self::NAME_PART);
            $token = self::last($tokens);
            if (in_array($token[0], ['[', '"'], true) || !isset($words[strtolower(self::unquote($token))])) {
                $names[strtolower(self::unquote($token))] = true;
                $after += strlen($alias[0]);
            }
        }
        $names = array_diff_key($names, self::shared($masked, $target));
        $own = self::ownQuery($masked);
        if (self::stars($masked, $own, $names)) {
            return [];
        }
        $single = preg_match('/\bjoin\b|\bapply\b/i', $own) !== 1
            && preg_match_all('/\bfrom\s+/i', $own) === 1
            && !str_starts_with(ltrim(substr($own, $after)), ',');
        $chain = '/' . self::COLUMN_PART . '(?:\s*\.\s*(?:' . self::COLUMN_PART . '|\*))*/' . self::utf($masked);
        preg_match_all($chain, $masked, $all, PREG_OFFSET_CAPTURE, $start);
        // A select-list alias may be an ORDER BY key (the one clause that sees it): never a column there.
        $order = -1;
        preg_match_all('/\border\s+by\b/i', $masked, $orders, PREG_OFFSET_CAPTURE, $start);
        foreach ($orders[0] as [, $pos]) {
            if (self::topLevel($masked, $start, $pos)) {
                $order = $pos;
            }
        }
        $aliases = [];
        $out = [];
        $seen = [];
        foreach ($all[0] as [$match, $pos]) {
            $before = rtrim(substr($masked, 0, $pos));
            $previous = $pos > 0 ? $masked[$pos - 1] : '';
            if (($before !== '' && str_contains('.:%${', substr($before, -1))) || ctype_digit($previous)) {
                continue;
            }
            $chainParts = array_map(self::unquote(...), self::dotted($match));
            $column = self::last($chainParts);
            if (count($chainParts) > 1) {
                $qualifier = strtolower(implode('.', array_slice($chainParts, 0, -1)));
                if (!isset($names[$qualifier]) || $column === '*') {
                    continue;
                }
            } elseif (!$single || $own[$pos] === ' ' || ($pos >= $at[0] && $pos < $after)) {
                continue;
            } else {
                $rest = substr($masked, $pos + strlen($match));
                if (self::excluded($match, $rest, $before, $words)) {
                    continue;
                }
                if (self::aliasPlace($rest, $before, $words)) {
                    if ($pos < $at[0]) {
                        $aliases[strtolower($column)] = true;
                    }
                    continue;
                }
                if ($order >= 0 && $pos > $order && isset($aliases[strtolower($column)])) {
                    continue;
                }
            }
            if (!isset($seen[strtolower($column)])) {
                $seen[strtolower($column)] = true;
                $out[] = $column;
            }
        }

        return $out;
    }

    /** ``$text`` with comments, quoted strings and name-like syntax blanked, every offset kept. */
    public static function masked(string $text): string
    {
        $masked = preg_replace_callback("/N?'(?:[^']|'')*+'?/i", self::blank(...), self::uncommented($text)) ?? '';

        return preg_replace_callback(self::NOT_NAMES, self::blank(...), $masked) ?? '';
    }

    /** ``$masked`` with every subquery blanked: what is left belongs to the outer query (526). */
    private static function ownQuery(string $masked): string
    {
        $own = $masked;
        foreach (self::subqueries($masked, self::scopes($masked)) as [$start, $end]) {
            $own = substr_replace($own, str_repeat(' ', $end - $start), $start, $end - $start);
        }

        return $own;
    }

    /**
     * ``[start, end]`` of each parenthesised SELECT, the nested ones too.
     *
     * @param list<int> $scopes
     * @return list<array{int, int}>
     */
    private static function subqueries(string $masked, array $scopes): array
    {
        $out = [];
        preg_match_all('/\(\s*(?=select\b)/i', $masked, $all, PREG_OFFSET_CAPTURE);
        foreach ($all[0] as [$open, $pos]) {
            $out[] = [$pos + strlen($open), self::closing($masked, $scopes, $pos + 1)];
        }

        return $out;
    }

    /** A dotted chain with its delimiters and inner spaces dropped. */
    private static function plain(string $chain): string
    {
        return implode('.', array_map(self::unquote(...), self::dotted($chain)));
    }

    /**
     * What a SELECT reads beyond ``read`` and ``columns`` (520), the column null for a table itself.
     *
     * Every FROM / JOIN source of every query in the string. A column binds by ``alias.col`` /
     * ``table.col`` whose name one table in the whole string goes by, or as ``columns`` reads its
     * own subquery (526); a ``*`` on a table gives none.
     *
     * @return list<array{string, string|null}>
     */
    public static function joined(string $text, bool $closed): array
    {
        if (preg_match('/\A\s*select\s+/i', $text, $head) !== 1) {
            return [];
        }
        $masked = self::masked($text);
        $utf = self::utf($masked);
        $scopes = self::scopes($masked);
        $owners = self::owners($masked);
        $stars = [];
        preg_match_all(self::BARE_STAR, $masked, $all, PREG_OFFSET_CAPTURE);
        foreach ($all[0] as [$match, $pos]) {
            $stars[$scopes[$pos + strlen($match) - 1] ?? -1] = true;
        }
        $starred = [];
        preg_match_all(self::DOTTED_STAR . $utf, $masked, $all);
        foreach ($all[1] as $qualifier) {
            $starred += $owners[strtolower(self::plain($qualifier))] ?? [];
        }
        $reading = self::sources($masked, $scopes);
        $tables = [];
        $sure = [];
        preg_match_all(self::ITEM . $utf, $masked, $items, PREG_SET_ORDER | PREG_OFFSET_CAPTURE);
        foreach ($items as $item) {
            [$whole, $at] = $item[0];
            [$name, $nameAt] = $item[1];
            $table = self::plain($name);
            $rest = substr($masked, $nameAt + strlen($name));
            $cut = (!$closed && $rest === '') || str_starts_with($rest, '.');
            if (!isset($reading[$at]) || in_array($table[0] ?? '@', ['@', '#'], true) || $cut) {
                continue;
            }
            if (isset(self::words()[strtolower($name)]) || str_starts_with(ltrim($rest), '(')) {
                continue;  // a table-valued function, or a hint without WITH
            }
            $key = strtolower($table);
            $tables[$key] ??= $table;
            // As a first FROM: a bare name needs what follows it, a qualified one does not (390).
            $ends = str_contains($table, '.') || ($closed && trim($rest) === '');
            foreach ([$rest, substr($masked, $at + strlen($whole))] as $after) {
                $ends = $ends || preg_match(self::AFTER_JOINED, $after) === 1
                    || (stripos($whole, 'join') === 0 && preg_match(self::ON, $after) === 1);
            }
            if ($ends) {
                $sure[$key] = true;
            }
            if (isset($stars[$scopes[$at] ?? -1])) {
                $starred[$key] = true;
            }
        }
        $named = [];
        $chain = '/' . self::COLUMN_PART . '(?:\s*\.\s*(?:' . self::COLUMN_PART . '|\*))+/' . $utf;
        preg_match_all($chain, $masked, $all, PREG_OFFSET_CAPTURE, strlen($head[0]));
        foreach ($all[0] as [$match, $pos]) {
            $rest = substr($masked, $pos + strlen($match));
            $parts = array_map(self::unquote(...), self::dotted($match));
            $column = (string) array_pop($parts);
            $owner = array_keys($owners[strtolower(implode('.', $parts))] ?? []);
            $before = rtrim(substr($masked, 0, $pos));
            if (count($owner) !== 1 || $column === '*'
                || str_starts_with(ltrim($rest), '(')
                || ($before !== '' && str_contains('.:%${', substr($before, -1)))
                || ($pos > 0 && ctype_digit($masked[$pos - 1]))
            ) {
                continue;
            }
            $named[$owner[0]][] = $column;
        }
        foreach (self::subqueries($masked, $scopes) as [$start, $end]) {
            $piece = substr($text, $start, $end - $start);
            $whole = $closed || $end < strlen($masked);
            $key = strtolower(self::read($piece, $whole)['target'] ?? '');
            foreach (isset($tables[$key]) ? self::columns($piece, $whole) : [] as $column) {
                $named[$key][] = $column;
            }
        }
        $seen = [];
        $first = self::read($text, $closed);
        if ($first !== null) {
            $seen[strtolower($first['target'])] = true;
            foreach (self::columns($text, $closed) as $column) {
                $seen[strtolower($first['target'] . '::' . $column)] = true;
            }
        }
        $out = [];
        foreach ($tables as $key => $table) {
            $columns = isset($starred[$key]) ? [] : ($named[$key] ?? []);
            if (!isset($sure[$key]) && $columns === []) {
                continue;
            }
            foreach ([null, ...$columns] as $column) {
                $entry = $key . ($column === null ? '' : '::' . strtolower($column));
                if (!isset($seen[$entry])) {
                    $seen[$entry] = true;
                    $out[] = [$table, $column];
                }
            }
        }

        return $out;
    }

    /** @return list<int> per byte, the offset of the parenthesis it sits in; -1 outside every one */
    public static function scopes(string $masked): array
    {
        $opened = [-1];
        $out = [];
        for ($at = 0, $end = strlen($masked); $at < $end; ++$at) {
            if ($masked[$at] === ')' && count($opened) > 1) {
                array_pop($opened);
            }
            $out[] = $opened[count($opened) - 1] ?? -1;
            if ($masked[$at] === '(') {
                $opened[] = $at;
            }
        }

        return $out;
    }

    /**
     * Offsets of each FROM that follows its own query's SELECT, and of each JOIN after that FROM.
     *
     * @param list<int> $scopes
     * @return array<int, true>
     */
    private static function sources(string $masked, array $scopes): array
    {
        $state = [];
        $out = [];
        preg_match_all('/\b(?:select|from|join|apply)\b/i', $masked, $all, PREG_OFFSET_CAPTURE);
        foreach ($all[0] as [$word, $pos]) {
            $scope = $scopes[$pos] ?? -1;
            $name = strtolower($word);
            if ($name === 'select') {
                $state[$scope] = $name;
            } elseif (($state[$scope] ?? '') === ($name === 'from' ? 'select' : 'from')) {
                $state[$scope] = 'from';
                $out[$pos] = true;
            } else {
                $state[$scope] = '';
            }
        }

        return $out;
    }

    /**
     * Each name a source goes by, with the tables going by it; ``''`` stands for no table.
     *
     * @return array<string, array<string, true>>
     */
    private static function owners(string $masked): array
    {
        $out = [];
        preg_match_all(self::ITEM . self::utf($masked), $masked, $all, PREG_SET_ORDER | PREG_OFFSET_CAPTURE);
        foreach ($all as $item) {
            [$name, $at] = $item[1];
            if (($masked[$at + strlen($name)] ?? '') === '.') {
                continue;  // `dbo.{$x}`: the name is cut at its schema
            }
            $table = strtolower(self::plain($name));
            $out[$table][$table] = true;
            $out[self::last(explode('.', $table))][$table] = true;
            if (($item[2][0] ?? '') !== '') {
                $out[strtolower(self::unquote($item[2][0]))][$table] = true;
            }
        }
        preg_match_all(self::OTHER_ALIAS . self::utf($masked), $masked, $all);
        foreach ($all[1] as $alias) {
            $out[strtolower(self::unquote($alias))][''] = true;
        }

        return $out;
    }

    /**
     * Names another source also goes by — an alias reused in a subquery binds neither.
     *
     * @return array<string, true>
     */
    private static function shared(string $masked, string $target): array
    {
        $alone = [strtolower($target) => true];

        return array_map(
            static fn (array $tables): bool => true,
            array_filter(self::owners($masked), static fn (array $tables): bool => $tables !== $alone),
        );
    }

    /**
     * A word that is never a column: keyword, call, parameter, temp, date part, CONVERT type, collation.
     *
     * @param array<string, true> $words
     */
    private static function excluded(string $token, string $after, string $before, array $words): bool
    {
        $lower = strtolower(self::unquote($token));
        $delimited = in_array($token[0], ['[', '"'], true);
        if (in_array($token[0], ['@', '#'], true) || (!$delimited && isset($words[$lower]))) {
            return true;
        }

        return str_starts_with(ltrim($after), '(') || preg_match(self::DATE_PART_ARG, $before) === 1
            || preg_match('/\bcollate\z/i', $before) === 1;
    }

    /**
     * A word where an alias stands: `x = expr` opening a select item, after `AS`, `)` or `END`, or
     * straight after another name or number — never a top-N count's next word.
     *
     * @param array<string, true> $words
     */
    private static function aliasPlace(string $after, string $before, array $words): bool
    {
        $opens = preg_match('/(?:,|\bselect|\bdistinct)\z/i', $before) === 1
            || preg_match(self::TOP_N, $before) === 1;
        if (preg_match('/\A\s*=(?!=)/', $after) === 1 && $opens) {
            return true;
        }
        if (preg_match('/\bas\z/i', $before) === 1) {
            return true;
        }
        if (preg_match(self::TOP_N, $before) === 1) {
            return false;
        }
        if (preg_match('/(?:\)|\bend)\z/i', $before) === 1) {
            return true;
        }
        $prior = '/(?:\[(?:[^\]]|\]\])+\]|"(?:[^"]|"")+"|[\p{L}\p{N}_@#$]+)\z/' . self::utf($before);
        if (preg_match($prior, $before, $word) !== 1) {
            return false;
        }

        return in_array($word[0][0], ['[', '"'], true) || ctype_digit($word[0][0])
            || !isset($words[strtolower($word[0])]);
    }

    /** `u` when the text is valid UTF-8, so a letter is a Unicode letter; else bytes, never an error. */
    private static function utf(string $text): string
    {
        return preg_match('//u', $text) === 1 ? 'u' : '';
    }

    /**
     * Is the source read with ``*`` — bare in its ``$own`` query, or ``t.*`` naming it?
     *
     * @param array<string, true> $names
     */
    private static function stars(string $masked, string $own, array $names): bool
    {
        if (preg_match(self::BARE_STAR, $own) === 1) {
            return true;
        }
        preg_match_all(self::DOTTED_STAR . self::utf($masked), $masked, $all);
        foreach ($all[1] as $qualifier) {
            $key = implode('.', array_map(self::unquote(...), self::dotted($qualifier)));
            if (isset($names[strtolower($key)])) {
                return true;
            }
        }

        return false;
    }

    /** @return array<string, true> */
    private static function words(): array
    {
        $words = [];
        foreach (preg_split('/\s+/', self::NOT_A_COLUMN) ?: [] as $word) {
            $words[$word] = true;
        }

        return $words;
    }

    /**
     * A match blanked to spaces of its own length, so every later offset still holds.
     *
     * @param array<array-key, string> $match
     */
    private static function blank(array $match): string
    {
        return str_repeat(' ', strlen($match[0] ?? ''));
    }

    /** @param list<string> $list */
    private static function last(array $list): string
    {
        return $list === [] ? '' : $list[count($list) - 1];
    }

    /** @return list<string> a dotted chain's parts, delimiters kept */
    private static function dotted(string $chain): array
    {
        $parts = preg_split('/\s*\.\s*/', $chain);

        return $parts === false ? [] : $parts;
    }

    /** @return list<string> */
    private static function tokens(string $text, string $part): array
    {
        preg_match_all('/' . $part . '/', $text, $all);

        return $all[0];
    }

    private static function unquote(string $part): string
    {
        if ($part !== '' && $part[0] === '[') {
            return str_replace(']]', ']', substr($part, 1, -1));
        }
        if ($part !== '' && $part[0] === '"') {
            return str_replace('""', '"', substr($part, 1, -1));
        }

        return $part;
    }

    /** @return list<string> the dotted name's parts, delimiters removed */
    private static function parts(string $name): array
    {
        preg_match_all('/' . self::NAME_PART . '/', $name, $all);
        $parts = [];
        foreach ($all[0] as $part) {
            if ($part[0] === '[') {
                $part = str_replace(']]', ']', substr($part, 1, -1));
            } elseif ($part[0] === '"') {
                $part = str_replace('""', '"', substr($part, 1, -1));
            }
            $parts[] = $part;
        }

        return $parts;
    }
}
