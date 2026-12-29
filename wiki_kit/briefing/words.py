"""How a text becomes search words, and how two rankings become one."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable, Sequence
from functools import cache

_CAMEL = re.compile(r"([a-z])([A-Z])")
_WORD = re.compile(r"[a-z0-9]{2,}")
_CODE_WORD = re.compile(r"[A-Za-z0-9_]{3,}")
_PLURAL = re.compile(r"(?<=[a-z]{3})(?:ies|es|s|ing|ed)$")
_DOUBLED = re.compile(r"([b-df-hj-km-np-rtv-z])\1$")
_ENDINGS = tuple(
    (re.compile(rf"(?<=[a-z]{{3}})(?:{ending})$"), base)
    for ending, base in (
        ("ations?|ating|ated|ates?", "at"),
        ("issions?|itted|itting|itt?ances?", "it"),
        ("ions?", ""),
        ("ments?", ""),
        ("ies|ied", "y"),
        ("ings?|edly|ed|es|s", ""),
    )
)
# Words so common in English that they say nothing about one ticket; a repo's list replaces these.
DEFAULT_COMMON = tuple(
    (
        "a about after also all always an and any are as ask at be because been before but by can "
        "case cause come could did do does either else every fault few first for from get gets had "
        "happen has have her his how if in into is it its just last like look made make may me "
        "might more most must my need needs no nor not now of off offered on one only or other our "
        "out over per problem right same say see she should show shown shows since so some still "
        "such system tell than that the their them then there these they this those to too two "
        "under until up us use used user users uses using very via was we well were what when "
        "where which while who why will with work works would wrong yet you your"
    ).split()
)


@cache
def _light(word: str) -> str:
    return _PLURAL.sub("", word)


@cache
def _wide(word: str) -> str:
    """One form for submit, submitted and submission."""
    if not word.isalpha() or len(word) < 5:
        return _light(word)
    for ending, base in _ENDINGS:
        cut = ending.sub(base, word)
        if cut != word:
            word = cut
            break
    word = _DOUBLED.sub(r"\1", word)
    return word[:-1] if len(word) > 4 and word.endswith("e") else word


class Words:
    """The word rules of one repo: its common words, and which stems count as one word."""

    def __init__(self, common: Iterable[str] = DEFAULT_COMMON, wide_stems: bool = True) -> None:
        self.common = frozenset(common)
        self.wide_stems = wide_stems
        self.stem = _wide if wide_stems else _light

    def listed(self, text: str) -> list[str]:
        """The search words of ``text`` in order, repeats kept."""
        found = _WORD.findall(_CAMEL.sub(r"\1 \2", text).lower())
        return [
            stem
            for word in found
            if word not in self.common and (stem := self.stem(word)) not in self.common
        ]

    def of(self, text: str) -> set[str]:
        return set(self.listed(text))

    def literal(self, text: str) -> list[str]:
        """The words of ``text`` to look for in code: whole, lower case, each once."""
        found = (word.lower() for word in _CODE_WORD.findall(text))
        return list(
            dict.fromkeys(
                word
                for word in found
                if word not in self.common and self.stem(word) not in self.common
            )
        )


def fuse(*rankings: Sequence[str]) -> list[str]:
    """Reciprocal rank fusion: only the place in each ranking counts, never its scores."""
    score: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for place, key in enumerate(ranking[:100]):
            score[key] += 1 / (61 + place)
    return sorted(score, key=lambda key: (-score[key], key))


def cut(text: str, size: int) -> str:
    """``text`` on one line, cut at a word when it is longer than ``size``."""
    flat = re.sub(r"\s+", " ", text)
    return flat if len(flat) <= size else flat[:size].rsplit(" ", 1)[0] + " …"
