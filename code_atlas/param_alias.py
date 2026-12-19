"""A wrong but unambiguous parameter name is read as the right one, decided before validation (490).

Field rounds 5 and 6: most failed calls named ``name``/``symbol`` for ``qname`` or ``file`` for
``path``. The input schema stays closed (428); this map runs first and only renames. Any other
unknown name is refused, and the refusal names the parameter the tool does take.
"""

import difflib
from collections.abc import Collection, Mapping

# Seeded from the ticket's names only; widen it from the names a scorecard reads, never by guess.
ALIASES: Mapping[str, str] = {"name": "qname", "symbol": "qname", "file": "path"}


def remap(
    tool: str, arguments: Mapping[str, object], parameters: Collection[str]
) -> tuple[dict[str, object], tuple[str, ...]]:
    """``arguments`` with each alias renamed, and one note per rename; ``ValueError`` refuses.

    An alias given beside its canonical name (or beside another alias of it) is refused, never
    merged: which value was meant is the caller's to say.
    """
    renamed: dict[str, object] = {}
    notes: list[str] = []
    sources: dict[str, str] = {}
    for key, value in arguments.items():
        if key in parameters:
            target = key
        elif ALIASES.get(key) in parameters:
            target = ALIASES[key]
            notes.append(f"`{key}` read as `{target}`")
        else:
            raise ValueError(unknown(tool, key, parameters))
        if target in renamed:
            first = sources[target]
            raise ValueError(f"{tool}: `{first}` and `{key}` both name `{target}`; send it once")
        renamed[target] = value
        sources[target] = key
    return renamed, tuple(notes)


def unknown(tool: str, key: str, parameters: Collection[str]) -> str:
    """The refusal for a name no parameter answers to: the closest ones, then every one.

    An alias points at the parameters carrying its target (``qnames``, ``to_qname``); any other
    name at a near spelling, so ``file`` never suggests ``depth``.
    """
    every = sorted(parameters)
    target = ALIASES.get(key)
    if target is None:
        close = difflib.get_close_matches(key, every, n=1, cutoff=0.8)
    else:
        close = [name for name in every if target in name]
    hint = ""
    if close:
        named = ", ".join(f"`{name}`" for name in close)
        hint = f" Did you mean {'one of ' if len(close) > 1 else ''}{named}?"
    listed = ", ".join(f"`{name}`" for name in every) or "none"
    return f"{tool} has no parameter `{key}`.{hint} Its parameters: {listed}."
