"""A protocol fixture: the smallest process that speaks the §4.1 JSONL contract.

Spec-driven, not language-driven (R6.2) — it encodes the wire protocol and nothing about any real
language, parser, or repo. A start-up ``mode`` shapes the handshake; the requested path prefix
shapes each reply, so one process can exercise every failure mode of one boot.

Two modes stay alive and say nothing — ``silent-boot`` and ``silent-after-first-boot`` — and the
``hang/`` path prefix answers nothing. They are how a driver's deadline is proven against a process
that is genuinely hung rather than a mock of one.
"""

import json
import os
import sys
import time

from code_atlas.contract import CONTRACT_VERSION

BOOT_LOG = "CA_FAKE_BOOTLOG"
PATH_LOG = "CA_FAKE_PATHLOG"
ENV_LOG = "CA_FAKE_ENVLOG"  # where a boot writes the names of the environment variables it got
SUFFIXES = [".aa", ".bb"]

# Longer than any deadline a test sets, so "silent" means silent for the whole run.
FOREVER = 600

HANDSHAKES = {
    "ok": {
        "name": "fake",
        "extensions": SUFFIXES,
        "capabilities": {},
        "contract_version": CONTRACT_VERSION,
    },
    # A second, differently-named adapter owning its own suffix — the two-language shape task 173
    # needs. Still spec-driven: the name and suffix are arbitrary tokens, not a real language.
    "second": {
        "name": "second",
        "extensions": [".cc"],
        "capabilities": {},
        "contract_version": CONTRACT_VERSION,
    },
    "empty-extensions": {
        "name": "fake",
        "extensions": [],
        "capabilities": {},
        "contract_version": CONTRACT_VERSION,
    },
    "rich-capabilities": {
        "name": "fake",
        "extensions": SUFFIXES,
        "capabilities": {"semantic_types": True, "not_a_known_flag": True},
        "contract_version": CONTRACT_VERSION,
    },
    "no-capabilities": {
        "name": "fake",
        "extensions": SUFFIXES,
        "contract_version": CONTRACT_VERSION,
    },
    "bad-version": {
        "name": "fake",
        "extensions": SUFFIXES,
        "capabilities": {},
        "contract_version": 99,
    },
    "stale-version": {
        "name": "fake",
        "extensions": SUFFIXES,
        "capabilities": {},
        "contract_version": 1,
    },
    "invalid-handshake": {
        "name": "fake",
        "capabilities": {},
        "contract_version": CONTRACT_VERSION,
    },
    "not-json-handshake": None,
    "no-handshake": None,
}


def write(line):
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def reply(path):
    """One reply, chosen by the requested path so a single boot can fail in several ways."""
    if path.startswith("soft-error/"):
        return json.dumps({"path": path, "ok": False, "error": "syntax error @12"})
    if path.startswith("not-json/"):
        return "this line is not JSON at all"
    if path.startswith("invalid/"):
        return json.dumps({"path": path, "ok": True, "nodes": [{"kind": "Nope"}], "edges": []})
    if path.startswith("huge/"):
        # A valid reply far longer than any cap a test sets: the line itself is the failure.
        nodes = [
            {
                "kind": "Class",
                "name": f"Thing{index}",
                "qualified_name": f"{path}::Thing{index}",
                "file_path": path,
                "line_start": 1,
            }
            for index in range(400)
        ]
        return json.dumps({"path": path, "ok": True, "nodes": nodes, "edges": []})
    if path.startswith("desync/"):
        return json.dumps({"path": "some/other/file.aa", "ok": True, "nodes": [], "edges": []})
    node = {
        "kind": "Class",
        "name": "Thing",
        "qualified_name": f"{path}::Thing",
        "file_path": path,
        "line_start": 1,
    }
    if path.startswith("twin/"):
        # Same method name in two files — exercises HEURISTIC top-N siblings under incremental.
        node = {
            "kind": "Method",
            "name": "run",
            "qualified_name": f"{path}::run",
            "file_path": path,
            "line_start": 1,
        }
    elif path.startswith("dup/"):
        # Same FQN in two files — EXTENDS multi-match then disambiguation.
        node = {
            "kind": "Class",
            "name": "Dup",
            "qualified_name": "\\Dup",
            "file_path": path,
            "line_start": 1,
        }
    elif path.startswith("inc/"):
        # A File node, and an INCLUDES of the body's first line: path edges under a delta (496).
        node = {
            "kind": "File",
            "name": path.rsplit("/", 1)[-1],
            "qualified_name": path,
            "file_path": path,
            "line_start": 1,
        }
    # Paths under dep/ call into lib/core.aa so incremental can prove single-hop dependents (§8.3).
    # dep/name_* calls the short name ``run`` so multi-match HEURISTIC siblings are in play.
    # dep/extends_* EXTENDS \\Dup (adapter default RESOLVED) so disambiguation can recover RESOLVED.
    edges = []
    if path.startswith("dep/name_"):
        edges = [
            {
                "kind": "CALLS",
                "source_qname": f"{path}::Thing",
                "target_raw": "run",
                "file_path": path,
                "line": 2,
                "confidence_tier": "HEURISTIC",
            }
        ]
    elif path.startswith("dep/extends_"):
        edges = [
            {
                "kind": "EXTENDS",
                "source_qname": f"{path}::Thing",
                "target_raw": "\\Dup",
                "file_path": path,
                "line": 2,
            }
        ]
    elif path.startswith("dep/"):
        edges = [
            {
                "kind": "CALLS",
                "source_qname": f"{path}::Thing",
                "target_raw": "lib/core.aa::Thing",
                "file_path": path,
                "line": 2,
                "confidence_tier": "HEURISTIC",
            }
        ]
    if path.startswith("inc/"):
        edges = include_edges(path)
    node, marked = marked_rows(path, node)
    edges = [*edges, *marked]
    return json.dumps(
        {
            "path": path,
            "ok": True,
            "nodes": [node, *extra_nodes(path)],
            "edges": edges,
        }
    )


def include_edges(path):
    """An ``inc/`` file includes its first line; a ``/…`` tail is HEURISTIC, as an adapter's is."""
    with open(path, encoding="utf-8") as handle:
        raw = handle.readline().strip()
    if not raw or raw == "-":
        return []
    tier = "HEURISTIC" if raw.startswith("/") else "RESOLVED"
    return [
        {
            "kind": "INCLUDES",
            "source_qname": path,
            "target_raw": raw,
            "file_path": path,
            "line": 1,
            "confidence_tier": tier,
        }
    ]


def marked_rows(path, node):
    """`# type:` / `# body:` set the main node's extra; `# calls:` adds a CALLS edge (498)."""
    extra, edges = {}, []
    for line in body_lines(path):
        marker, _, value = line.partition(":")
        value = value.strip()
        if marker == "# type" and value:
            extra["type"] = value
        elif marker == "# body" and value:
            extra["body_hash"] = value
        elif marker == "# calls" and value:
            edges.append(
                {
                    "kind": "CALLS",
                    "source_qname": node["qualified_name"],
                    "target_raw": value,
                    "file_path": path,
                    "line": 2,
                }
            )
    return ({**node, "extra": extra} if extra else node), edges


def body_lines(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read().splitlines()
    except OSError:
        return []


def extra_nodes(path):
    """Emit `# symbol: Name` markers from the file body for reparse discovery (073)."""
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except OSError:
        return []
    found = []
    for line in text.splitlines():
        if not line.startswith("# symbol:"):
            continue
        name = line.split(":", 1)[1].strip()
        if not name:
            continue
        found.append(
            {
                "kind": "Method",
                "name": name,
                "qualified_name": f"{path}::{name}",
                "file_path": path,
                "line_start": 1,
            }
        )
    return found


def count_boot(boot_log):
    """Append this boot to the log and return how many boots there have now been."""
    with open(boot_log, "a", encoding="utf-8") as log:
        log.write("boot\n")
    with open(boot_log, encoding="utf-8") as log:
        return len(log.readlines())


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "ok"
    boot_log = os.environ.get(BOOT_LOG)
    boots = count_boot(boot_log) if boot_log else 0
    env_log = os.environ.get(ENV_LOG)
    if env_log:
        with open(env_log, "w", encoding="utf-8") as log:
            json.dump(sorted(os.environ), log)

    if mode == "silent-boot" or (mode == "silent-after-first-boot" and boots > 1):
        # Alive, holding the pipes open, announcing nothing: the hang a deadline has to bound.
        time.sleep(FOREVER)
        return
    if mode == "silent-after-first-boot":
        mode = "ok"

    if mode == "chatty-stderr":
        sys.stderr.write("W" * 200_000 + "\n")
        sys.stderr.flush()
    if mode == "not-json-handshake":
        write("hello, I am not a handshake")
    elif mode == "no-handshake":
        # Exits rather than going mute; staying alive and silent is the `silent-boot` mode above.
        return
    else:
        write(json.dumps(HANDSHAKES.get(mode, HANDSHAKES["ok"])))

    for line in sys.stdin:
        if not line.strip():
            continue
        path = json.loads(line)["path"]
        path_log = os.environ.get(PATH_LOG)
        if path_log:
            with open(path_log, "a", encoding="utf-8") as log:
                log.write(path + "\n")
        if path.startswith("hang/"):
            # Never answers, never exits: the silent *reply* a deadline has to bound.
            time.sleep(FOREVER)
        if path.startswith("die/"):
            sys.exit(3)
        if path.startswith("undecodable/"):
            sys.stdout.buffer.write(b'{"path": "\xff\xfe", "ok": true}\n')
            sys.stdout.buffer.flush()
            continue
        if path.startswith("blank-first/"):
            write("")
        write(reply(path))

    if mode == "ignore-eof":
        # Deliberately outlive the closed stdin so stop() has to escalate to a signal.
        time.sleep(FOREVER)


if __name__ == "__main__":
    main()
