<?php

declare(strict_types=1);

namespace CodeAtlas\Php;

use PhpParser\Node;
use PhpParser\NodeVisitorAbstract;

/**
 * The strings this file's class constants and static properties hold (524).
 *
 * File-local, and only what is certain here: a constant of another file, a late-bound ``static::``
 * and a static property this file writes to have no value.
 */
final class ConstantStrings extends NodeVisitorAbstract
{
    /** @var array<string, Node\Expr> `\Class::NAME` / `\Class::$name` → its declared value */
    private array $values = [];

    /** @var array<string, string> class → the class it extends */
    private array $extends = [];

    /** @var array<string, true> static properties written anywhere here, whatever the class: `$name` */
    private array $written = [];

    /** @var list<string> */
    private array $open = [];

    private const MAX_DEPTH = 16;

    public function enterNode(Node $node)
    {
        if ($node instanceof Node\Stmt\ClassLike) {
            $class = $node->namespacedName === null ? '' : Qname::of($node->namespacedName);
            $this->open[] = $class;
            if ($class !== '' && $node instanceof Node\Stmt\Class_ && $node->extends !== null) {
                $this->extends[$class] = Qname::of($node->extends);
            }
        } elseif ($node instanceof Node\Stmt\ClassConst) {
            foreach ($node->consts as $const) {
                $this->declare($const->name->toString(), $const->value);
            }
        } elseif ($node instanceof Node\Stmt\Property && $node->isStatic()) {
            foreach ($node->props as $property) {
                if ($property->default !== null) {
                    $this->declare('$' . $property->name->toString(), $property->default);
                }
            }
        } elseif ($node instanceof Node\Expr\Assign || $node instanceof Node\Expr\AssignOp) {
            $this->write($node->var);
        } elseif ($node instanceof Node\Expr\AssignRef) {
            $this->write($node->var);
            $this->write($node->expr);
        } elseif ($node instanceof Node\Stmt\Foreach_) {
            $this->write($node->keyVar);
            $this->write($node->valueVar);
        }

        return null;
    }

    public function leaveNode(Node $node)
    {
        if ($node instanceof Node\Stmt\ClassLike) {
            array_pop($this->open);
        }

        return null;
    }

    /** The string ``$expr`` is, read inside ``$class``; null when this file cannot say. */
    public function value(Node\Expr $expr, ?string $class, int $depth = 0): ?string
    {
        if ($depth > self::MAX_DEPTH) {
            return null;
        }
        if ($expr instanceof Node\Scalar\String_) {
            return $expr->value;
        }
        if ($expr instanceof Node\Expr\BinaryOp\Concat) {
            $left = $this->value($expr->left, $class, $depth + 1);
            $right = $left === null ? null : $this->value($expr->right, $class, $depth + 1);

            return $right === null ? null : $left . $right;
        }
        if ($expr instanceof Node\Expr\ClassConstFetch && $expr->name instanceof Node\Identifier) {
            $name = $expr->name->toString();
        } elseif ($expr instanceof Node\Expr\StaticPropertyFetch && $expr->name instanceof Node\VarLikeIdentifier) {
            $name = '$' . $expr->name->toString();
        } else {
            return null;
        }
        if (!$expr->class instanceof Node\Name || isset($this->written[$name])) {
            return null;
        }
        $owner = match (strtolower($expr->class->toString())) {
            'self' => $class,
            'static' => null,  // a subclass may hold another value
            'parent' => $class === null ? null : ($this->extends[$class] ?? null),
            default => Qname::of($expr->class),
        };
        for ($step = 0; $owner !== null && $step < self::MAX_DEPTH; ++$step) {
            $declared = $this->values[Qname::member($owner, $name)] ?? null;
            if ($declared !== null) {
                return $this->value($declared, $owner, $depth + 1);
            }
            $owner = $this->extends[$owner] ?? null;
        }

        return null;
    }

    private function declare(string $name, Node\Expr $value): void
    {
        $class = $this->open === [] ? '' : $this->open[count($this->open) - 1];
        if ($class !== '') {
            $this->values[Qname::member($class, $name)] = $value;
        }
    }

    private function write(?Node\Expr $target): void
    {
        if ($target instanceof Node\Expr\List_ || $target instanceof Node\Expr\Array_) {
            foreach ($target->items as $item) {
                $this->write($item?->value);
            }
        } elseif ($target instanceof Node\Expr\StaticPropertyFetch
            && $target->name instanceof Node\VarLikeIdentifier
        ) {
            $this->written['$' . $target->name->toString()] = true;
        }
    }
}
