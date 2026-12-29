<?php

declare(strict_types=1);

namespace CodeAtlas\Php;

/**
 * What a joined SQL string leaves unread (525): a table or procedure named by a value this file does
 * not know, and unknown text joined into a statement on a known table.
 *
 * The caller writes `HOLE` where a part is unknown. A hole in a value's place — quoted, compared,
 * a function's argument, a count — names nothing and is no gap.
 */
final class SqlGaps
{
    public const HOLE = '__unread__';

    /** The contract's word for a name nobody knows; `Table::(dynamic)` is text on that table. */
    private const UNKNOWN = '(dynamic)';

    /** A procedure named by a value: not the `(dynamic)` a call on a variable function gives. */
    private const UNKNOWN_ROUTINE = 'sql:(dynamic)';

    private const START = '/\A\s*(?:with|declare|set|insert|update|merge|delete|exec(?:ute)?|select)\b/i';

    private const NAME = '((?:\[[^\]]+\]|[\w@#$]+)(?:\.(?:\[[^\]]+\]|[\w@#$]+))*)(?=[\s;(]|\z)';

    /** A statement `SqlLiteral` cannot read whole, in SQL's own capitals, so prose is never one. */
    private const CUT = [
        'READS' => '/\A\s*SELECT\b.*?\bFROM\s+' . self::NAME . '/s',
        'WRITES' => '/\A\s*(?:INSERT\s+INTO|MERGE\s+INTO|UPDATE(?=.*\bSET\b))\s+' . self::NAME . '/s',
        'DELETES' => '/\A\s*DELETE\s+FROM\s+' . self::NAME . '/s',
        'CALLS' => '/\A\s*EXEC(?:UTE)?\s+(?:@\w+\s*=\s*)?' . self::NAME . '/s',
    ];

    /** Shows the text is SQL when a hole stands where its table is: capitals, a `*`, a clause after it. */
    private const IS_SQL = '/\b(?:FROM|JOIN|INTO|UPDATE|EXEC|EXECUTE)\b|(?i:\bselect\s+\*|' . self::HOLE
        . '\S*\s+(?:(?:as\s+)?\w+\s+)?(?:where|set|join|inner|left|values|(?:order|group)\s+by)\b)/';

    /** A hole that is a name, or part of one: the statement's own targets say so. */
    private const NAMED = '/\b(?:from|join|apply|into|update)\s+[\w.\[\]@#$]*\z/i';

    private const CLAUSE = '/\b(?:select|from|join|apply|on|where|having|set|values|(?:order|group)\s+by)\b/i';

    /** What a value follows: a comparison, or a word that takes a count or an operand. */
    private const TAKES_VALUE = '~(?:[=<>+\-|&^]|\b(?:like|top|offset|next|first|limit|escape|then|else|is|in|as'
        . '|between(?:(?!\band\b).)*(?:\band)?))\s*\z~is';

    /** A parenthesis after one of these holds a condition or a query; after any other word, values. */
    private const GROUPS = '/(?:\A|\b(?:and|or|where|on|not|exists|when|having|by|from|join|apply|select|set)'
        . '|insert\s+into\s+\S+)[\s(]*\z/i';

    /** ``$text`` of a literal, with each `%s` a hole. */
    public static function literal(string $text): string
    {
        return preg_replace('/%(?:\d+\$)?s/', self::HOLE, $text) ?? $text;
    }

    /** @return list<array{kind: string, offset: int, targets: list<string>}> */
    public static function of(string $text, bool $closed): array
    {
        if (!str_contains($text, self::HOLE)) {
            return [];
        }
        // An unknown part before the statement says nothing about it.
        $text = preg_replace_callback(
            '/\A(?:\s|' . self::HOLE . ')+/',
            static fn (array $m): string => str_replace(self::HOLE, str_repeat(' ', strlen(self::HOLE)), $m[0]),
            $text,
        ) ?? $text;
        if (preg_match(self::START, $text) !== 1) {
            return [];
        }
        $masked = SqlLiteral::masked($text);
        preg_match_all('/' . self::HOLE . '/', $masked, $all, PREG_OFFSET_CAPTURE);
        $holes = array_column($all[0], 1);
        $statements = SqlLiteral::statements($text, $closed);
        if ($statements === []) {
            $statements = self::cut($masked);
        }
        $scopes = SqlLiteral::scopes($masked);
        $out = [];
        foreach ($statements as $i => ['kind' => $kind, 'offset' => $offset, 'targets' => $targets]) {
            $end = $statements[$i + 1]['offset'] ?? strlen($masked);
            $tables = [];
            $gaps = [];
            foreach ($targets as $target) {
                $table = explode('::', $target)[0];
                if (!str_contains($table, self::HOLE)) {
                    $tables[$table . '::' . self::UNKNOWN] = true;
                } elseif (preg_match(self::IS_SQL, $masked) === 1) {
                    $gaps[$kind === 'CALLS' ? self::UNKNOWN_ROUTINE : self::UNKNOWN] = true;
                }
            }
            foreach ($kind === 'CALLS' ? [] : $holes as $hole) {
                if ($hole < $offset || $hole >= $end) {
                    continue;
                }
                $place = self::place($masked, $scopes, $offset, $hole);
                $gaps += $place === null ? [] : $tables;
                if ($place === 'source') {
                    $gaps[self::UNKNOWN] = true;
                }
            }
            if ($gaps !== []) {
                $out[] = ['kind' => $kind, 'offset' => $offset, 'targets' => array_keys($gaps)];
            }
        }

        return $out;
    }

    /** @return list<array{kind: string, offset: int, targets: list<string>}> */
    private static function cut(string $masked): array
    {
        $offset = strlen($masked) - strlen(ltrim($masked));
        foreach (self::CUT as $kind => $pattern) {
            if (preg_match($pattern, $masked, $m) === 1) {
                return [['kind' => $kind, 'offset' => $offset, 'targets' => [str_replace(['[', ']'], '', $m[1])]]];
            }
        }
        if (preg_match('/\A\s*SELECT\b(?!.*\bFROM\b).*' . self::HOLE . '.*\b(?:WHERE|JOIN|(?:ORDER|GROUP)\s+BY)\b/s', $masked) === 1) {
            return [['kind' => 'READS', 'offset' => $offset, 'targets' => [self::HOLE]]];
        }

        return [];
    }

    /**
     * ``source`` where the unknown text can name another table, ``text`` where it can name a column,
     * null in a value's place.
     *
     * @param list<int> $scopes
     */
    private static function place(string $masked, array $scopes, int $start, int $hole): ?string
    {
        $scope = $scopes[$hole];
        $from = max($scope + 1, $start);
        $before = substr($masked, $from, $hole - $from);
        if (preg_match(self::TAKES_VALUE, $before) === 1 || preg_match(self::NAMED, $before) === 1) {
            return null;
        }
        $query = preg_match('/\A\s*select\b/i', $before) === 1;
        if ($scope >= $start && !$query
            && preg_match(self::GROUPS, substr($masked, $start, $scope - $start)) !== 1
        ) {
            return null;
        }
        if (preg_match('/\bexists\s*\z/i', substr($masked, 0, max($scope, 0))) === 1 && !$query) {
            return 'source';
        }
        $clause = '';
        preg_match_all(self::CLAUSE, substr($masked, 0, $hole), $all, PREG_OFFSET_CAPTURE, $start);
        foreach ($all[0] as [$word, $at]) {
            if ($scopes[$at] === $scope) {
                $clause = strtolower($word);
            }
        }
        if (str_starts_with($clause, 'order') && preg_match('/(?:\bby|,|\.)\s*\z/i', $before) !== 1) {
            return null;  // a sort direction or a page
        }

        return in_array($clause, ['from', 'join', 'apply', 'on'], true) ? 'source' : 'text';
    }
}
