"""Task 502 — a call through an imported module links to the module attribute's full qname.

The adapter names ``pkg.mod.f`` for ``mod.f()`` when the file's own import bound ``mod`` to an
in-repo module; the core resolver links it by exact qname. A shadowed, ambiguous or out-of-repo
receiver keeps today's HEURISTIC leaf edge.
"""

from __future__ import annotations

import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

from code_atlas.config import Config, load_config
from code_atlas.indexer import full_build
from code_atlas.store import GraphStore
from code_atlas.tools.find_callers import create as create_find_callers
from tests.python_adapter_cli import ENTRY, needs_python

pytestmark = needs_python

FILES = {
    "pkg/__init__.py": "",
    "pkg/mod.py": "def f():\n    return 1\n\n\nclass C:\n    pass\n",
    "pkg/other.py": "def f():\n    return 2\n",
    "ns/inner/svc.py": "def f():\n    return 3\n",
    "from_import.py": "from pkg import mod\n\n\ndef run():\n    mod.f()\n",
    "plain_import.py": "import pkg.mod\n\n\ndef run():\n    pkg.mod.f()\n",
    "aliased.py": "import pkg.mod as m\n\n\ndef run():\n    m.f()\n",
    "pkg/relative.py": "from . import mod\n\n\ndef run():\n    mod.f()\n",
    "in_function.py": "def run():\n    from pkg import mod\n    mod.f()\n",
    "namespace.py": "from ns.inner import svc\n\n\ndef run():\n    svc.f()\n",
    "ctor.py": "from pkg import mod\n\n\ndef run():\n    mod.C()\n",
    "shadow.py": (
        "from pkg import mod\n\n\n"
        "def param(mod):\n    mod.f()\n\n\n"
        "def local():\n    mod = object()\n    mod.f()\n"
    ),
    "rebind.py": "from pkg import mod\n\nmod = object()\n\n\ndef run():\n    mod.f()\n",
    "outside.py": "import json\n\n\ndef run():\n    json.dumps({})\n",
    "nested.py": (
        "from pkg import mod\n\n\ndef a(mod):\n"
        "    def inner():\n        mod.f()\n\n    return inner\n"
    ),
    "lam.py": "from pkg import mod\n\ng = lambda mod: 1\n\n\ndef run():\n    mod.f()\n",
    "comp.py": "from pkg import mod\n\n\ndef run(xs):\n    return [mod.f() for mod in xs]\n",
    "globalled.py": (
        "from pkg import mod\n\n\ndef a():\n    global mod\n    mod = object()\n\n\n"
        "def run():\n    mod.f()\n"
    ),
    "star.py": ("from pkg import mod\nfrom pkg.other import *\n\n\ndef run():\n    mod.f()\n"),
    "mixed.py": (
        "from pkg import mod\nfrom pkg.mod import f as mod\n\n\ndef run():\n    mod.f()\n"
    ),
    "pkgattr.py": (
        "import pkg.mod\n\n\ndef attr():\n    pkg.helper.f()\n\n\ndef klass():\n    pkg.mod.C.m()\n"
    ),
    "bare_pkg.py": "import pkg\n\n\ndef run():\n    pkg.mod.f()\n",
    "ambiguous.py": (
        "try:\n    import pkg.mod as m\nexcept ImportError:\n    import pkg.other as m\n\n\n"
        "def run():\n    m.f()\n"
    ),
}
CALLERS = {
    "from_import.run",
    "plain_import.run",
    "aliased.run",
    "pkg.relative.run",
    "in_function.run",
}


def _index(root: Path) -> tuple[GraphStore, Config]:
    for rel, text in FILES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for git in (["git", "init", "-q"], ["git", "add", "-A"]):
        subprocess.run(git, cwd=root, check=True, capture_output=True)
    db_path = root / ".code-atlas" / "graph.db"
    config = load_config(
        root,
        {
            "CA_WORKERS": "1",
            "CA_DB_PATH": str(db_path),
            "CA_PYTHON_CMD": shlex.join([sys.executable, str(ENTRY), "--server"]),
        },
    )
    store = GraphStore(db_path)
    assert full_build(config, store).failed == 0
    return store, config


def _calls(store: GraphStore, source: str) -> list[dict[str, Any]]:
    rows = [dict(r) for r in store.edges_by_source(source, kinds=("CALLS",), limit=20)]
    assert rows, f"no CALLS from {source}"
    return rows


def _assert_control_links(store: GraphStore) -> None:
    # The same seeded tree links its unshadowed call: a negative below is not vacuous.
    (edge,) = _calls(store, "from_import.run")
    assert edge["target_qname"] == "pkg.mod.f"


def test_each_import_form_links_the_module_call_resolved(tmp_path: Path) -> None:
    """AC1 — one RESOLVED row per call site, for every form the ticket names."""
    store, config = _index(tmp_path)
    with store:
        found = create_find_callers(config)("pkg.mod.f")
        assert found["reason"] == "ok", found
        hits = found["results"]
        assert {h["qname"] for h in hits} == CALLERS  # type: ignore[index]
        assert len(hits) == len(CALLERS)  # type: ignore[arg-type]
        assert {h["confidence_tier"] for h in hits} == {"RESOLVED"}  # type: ignore[index]


def test_a_namespace_package_module_links(tmp_path: Path) -> None:
    """H2 — `ns/inner/` has no `__init__.py`; `svc.py` is still a module."""
    store, config = _index(tmp_path)
    with store:
        found = create_find_callers(config)("ns.inner.svc.f")
        assert found["reason"] == "ok", found
        assert [h["qname"] for h in found["results"]] == ["namespace.run"]  # type: ignore[index]


def test_a_module_attribute_class_call_links_to_its_class(tmp_path: Path) -> None:
    """H5 — `mod.C()` names `pkg.mod.C`."""
    store, _ = _index(tmp_path)
    with store:
        (edge,) = _calls(store, "ctor.run")
        assert edge["target_raw"] == "pkg.mod.C"
        assert edge["target_qname"] == "pkg.mod.C"


def test_a_shadowed_module_name_does_not_link(tmp_path: Path) -> None:
    """AC2 — a parameter, a local write and a module-level rebind keep the call unlinked."""
    store, _ = _index(tmp_path)
    with store:
        _assert_control_links(store)
        for source in ("shadow.param", "shadow.local", "rebind.run"):
            (edge,) = [e for e in _calls(store, source) if e["target_raw"].endswith("f")]
            assert edge["target_raw"] == "f", source
            assert edge["target_qname"] is None, source


def test_outside_and_ambiguous_receivers_keep_the_heuristic_leaf(tmp_path: Path) -> None:
    """H7/H9 — a stdlib module, and a name two imports bind to different modules."""
    store, _ = _index(tmp_path)
    with store:
        _assert_control_links(store)
        for source, leaf in (("outside.run", "dumps"), ("ambiguous.run", "f")):
            (edge,) = _calls(store, source)
            assert edge["target_raw"] == leaf, source
            assert edge["confidence_tier"] == "HEURISTIC", source
            assert edge["target_qname"] is None, source


WITHHELD = (
    ("nested.a::inner", "f"),  # an enclosing def's parameter
    ("lam.run", "f"),  # a lambda parameter of the name
    ("comp.run", "f"),  # a comprehension target
    ("globalled.run", "f"),  # another function's `global` write
    ("star.run", "f"),  # a star import may rebind it
    ("mixed.run", "f"),  # bound to a module and to a function
    ("pkgattr.attr", "f"),  # `pkg.helper` is not a module
    ("pkgattr.klass", "m"),  # `pkg.mod.C` is a class, not a module
    ("bare_pkg.run", "f"),  # `import pkg` alone does not bind `pkg.mod`
)


def test_every_withheld_receiver_keeps_the_heuristic_leaf(tmp_path: Path) -> None:
    """AC2/H4 — each shadow and non-module chain the adapter guards stays an unlinked leaf."""
    store, _ = _index(tmp_path)
    with store:
        _assert_control_links(store)
        for source, leaf in WITHHELD:
            (edge,) = [e for e in _calls(store, source) if e["target_raw"].endswith(leaf)]
            assert edge["target_raw"] == leaf, source
            assert edge["confidence_tier"] == "HEURISTIC", source
            assert edge["target_qname"] is None, source
