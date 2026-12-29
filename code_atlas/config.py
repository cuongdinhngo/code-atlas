"""CA_* configuration resolution: environment → project file → defaults (§11).

Every knob is named once in :data:`KNOB_KEYS`, and its environment variable is derived from that
name by :func:`env_name`, so the three layers resolve uniformly and adding a knob is one entry. A
malformed value or an unknown project-file key raises :class:`ConfigError` rather than falling
back (R5.3).

Per-adapter launch commands are read generically: any ``CA_<LANG>_CMD`` variable becomes an entry
keyed by the lower-cased name, so no language is ever hard-coded in the core (R1.1). Each resolves
to a complete **argv** — the driver receives a ready command and never re-parses a string.
"""

import hashlib
import os
import re
import shlex
import tomllib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import cast

from code_atlas.containment import read_bytes, read_text
from code_atlas.limits import CONFIG_CEILINGS, DEFAULT_MAX_FILE_BYTES
from code_atlas.onboarding.audience import DEFAULT_AUDIENCE, resolve_audience

PROJECT_FILE = ".code-atlas.toml"
# Under the user's config dir; every process of one user reads it, whatever its environment (452).
USER_FILE_NAME = "config.toml"
ADAPTER_CMD_TABLE = "adapter_cmd"
ADAPTER_CMD_ENV = re.compile(r"^CA_([A-Z0-9_]+)_CMD$")
# The indexed repo is untrusted: its file may name an argv only once the user opts in, from a place
# the repo does not control (341). Not `*_CMD`, or ADAPTER_CMD_ENV would read it as a language.
TRUST_PROJECT_FILE_ENV = "CA_TRUST_PROJECT_FILE"
# The version a definition-order glob reads from a path: `db/V<n>__*.sql` (437).
VERSION_TOKEN = "<n>"

KNOB_KEYS: tuple[str, ...] = (
    "db_path",
    "workers",
    "adapter_timeout",
    "max_candidates",
    "page_limit",
    "max_subjects",
    "impact_depth",
    "impact_max_nodes",
    "orphans_max_nodes",
    "full_build_crossover",
    "path_index_max",
    "max_file_bytes",
    "entry_points",
    "end_points",
    "stub_roots",
    "working_roots",
    "source_roots",
    "project_files",
    "audience",
    "indirection_rules",
    "architecture_rules",
    "tools",
    "host_root",
    "container_root",
    "caller_root",
    "definition_order",
    "refs_instruction",
    "refs_memory",
    "refs_reference",
    "refs_archive",
    "refs_planned_markers",
    "refs_undocumented_allow",
    "variant_pairs",
    "refs_session_line",
    "adoption_meter",
)

# Query-time only: kept out of the ``CA_*`` slice of ``config_identity`` (259). The project file
# is hashed as bytes, so setting one *there* still moves the id — the id is a provenance stamp,
# never a rebuild trigger, and the page cap takes effect on the next call either way.
QUERY_ONLY_KEYS: frozenset[str] = frozenset(
    {"page_limit", "caller_root", "adoption_meter", "end_points"}
)
# Pre-259 name: still accepted as the build-time fan-out, never as the page cap (259).
MAX_RESULTS_ALIAS_ENV = "CA_MAX_RESULTS"
MAX_RESULTS_ALIAS_FILE = "max_results"

DEFAULT_DB_PATH = Path(".code-atlas/graph.db")
# Seconds one adapter may stay silent — booting or answering — before the build kills it (§8.1).
DEFAULT_ADAPTER_TIMEOUT = 30
DEFAULT_MAX_CANDIDATES = 50
DEFAULT_PAGE_LIMIT = 50
# Pre-259 spelling kept for importers that still name the old constant.
DEFAULT_MAX_RESULTS = DEFAULT_MAX_CANDIDATES
# Subjects one batched call may carry (101). Ten is the field sweep; the headroom stops a batch
# from becoming a query language, and the cap is disclosed rather than silently applied (066).
DEFAULT_MAX_SUBJECTS = 25
DEFAULT_IMPACT_DEPTH = 2
DEFAULT_IMPACT_MAX_NODES = 500
DEFAULT_ORPHANS_MAX_NODES = 500
# Files-to-parse above which an incremental costs MORE than one full build, so the delta escalates
# for cost (212). **0 disables the tier, and 0 is the default, because the measurement says this
# repo has no such crossover.** Measured on the anchor monorepo (24,569 files), never imported from
# a reference implementation (R2.3): a delta costs ~60.8 s fixed plus 0.135 s per parsed file up to
# 1,000 files, but the slope collapses to 0.0088 s/file between 1,000 and 3,000 (196.1 s → 213.6 s)
# because the resolve phase saturates. Extrapolated to every file that is ~404 s against a measured
# 550 s full build, so the delta is the cheaper route at every size this repo can reach. The
# mechanism ships for a differently-shaped repo, which sets CA_FULL_BUILD_CROSSOVER; see the task's
# CROSSOVER MEASUREMENT block for the method and every number.
DEFAULT_FULL_BUILD_CROSSOVER = 0
# Path-index ceiling for the onboarding dataset (task 112): the front-coded file list is the one
# unbounded section, so it is capped and the dataset states both numbers when the cap trims (AC6).
DEFAULT_PATH_INDEX_MAX = 20000
MAX_WORKERS = 8
RESERVED_CPUS = 2


class ConfigError(Exception):
    """A bad CA_* value or project-file key — a config/programmer error, so it fails loud (R5.3)."""


@dataclass(frozen=True, slots=True)
class Config:
    """Resolved configuration. Immutable, so it flows in and is never reached out to."""

    root: Path
    db_path: Path
    workers: int
    adapter_timeout: int
    max_candidates: int
    page_limit: int
    max_subjects: int
    impact_depth: int
    impact_max_nodes: int
    orphans_max_nodes: int
    full_build_crossover: int
    path_index_max: int
    entry_points: tuple[str, ...] | None
    end_points: tuple[tuple[str, str], ...] | None
    stub_roots: tuple[str, ...] | None
    working_roots: tuple[str, ...] | None
    source_roots: tuple[str, ...] | None
    project_files: tuple[str, ...] | None
    audience: str
    indirection_rules: tuple[str, ...] | None
    architecture_rules: tuple[str, ...] | None
    tools: tuple[str, ...] | None
    host_root: Path | None
    container_root: Path | None
    adapter_cmds: Mapping[str, tuple[str, ...]]
    # The config this Config was resolved FROM, so the process can be compared to the disk (175).
    # Defaulted so every `replace(...)` and hand-built Config keeps working; load_config sets both.
    identity: str = ""
    config_env: tuple[tuple[str, str], ...] = ()
    # The user-level file this Config read adapter commands from, if any (452).
    user_file: Path | None = None
    # The caller's checkout when a client reports no roots: its worktree overlays the graph (389).
    caller_root: Path | None = None
    # A source file above this is skipped and counted, never sent to an adapter (430).
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES
    # Path globs, most authoritative first: which of a qname's definitions is live (437).
    definition_order: tuple[str, ...] | None = None
    # The doc corpus `--verify-refs` reads, per priority class; None keeps the default (438).
    refs_instruction: tuple[str, ...] | None = None
    refs_memory: tuple[str, ...] | None = None
    refs_reference: tuple[str, ...] | None = None
    refs_archive: tuple[str, ...] | None = None
    # Literal strings that mark a doc line's references as planned, not yet built (460).
    refs_planned_markers: tuple[str, ...] | None = None
    # A repo file of qnames `--undocumented` never reports, one per line (461).
    refs_undocumented_allow: str | None = None
    # Name-pattern pairs compute's `variant_pairs` reads when no params name one (441).
    variant_pairs: tuple[tuple[str, str], ...] | None = None
    # Opt-in: SessionStart adds one count-only line of stale doc references (439).
    refs_session_line: bool = False
    # The local adoption meter (487): a row per served call, off by this one switch.
    adoption_meter: bool = True

    def adapter_cmd(self, lang: str) -> tuple[str, ...] | None:
        """The launch argv for one adapter, or None when none is configured for it."""
        return self.adapter_cmds.get(lang.lower())

    @property
    def index_root(self) -> str:
        """The tree this server indexes, as every answer names it (task 071).

        One definition: a payload field 38 call sites re-derived cannot be changed in one place.
        """
        return str(self.root.resolve())


def env_name(key: str) -> str:
    """The environment variable for a project-file key: ``db_path`` → ``CA_DB_PATH``."""
    return f"CA_{key.upper()}"


def to_adapter_path(
    path: str, host_root: Path | None, container_root: Path | None
) -> str:
    """Map an absolute host path into the container root; leave relative paths alone (§9).

    The indexer only sends repo-relative paths, so this is a no-op on the build path today. The pair
    exists for callers that pass absolute host paths when both roots are configured.
    """
    if host_root is None and container_root is None:
        return path
    # Pair validation belongs to load_config; Config always hands both or neither.
    assert host_root is not None and container_root is not None
    candidate = Path(path)
    if not candidate.is_absolute():
        return path
    try:
        relative = candidate.relative_to(host_root)
    except ValueError as error:
        raise ConfigError(
            f"path {path!r} is not under {env_name('host_root')} ({host_root})"
        ) from error
    return (container_root / relative).as_posix()


CONFIG_ID_CHARS = 7
# The stable marker for "there is no project file", so an env-only repo still names an identity
# (125's wheel path, one layer up) instead of hashing nothing and looking like a missing answer.
_NO_PROJECT_FILE = b"\0no-project-file\0"


def _config_env_slice(env: Mapping[str, str]) -> tuple[tuple[str, str], ...]:
    """Build-deciding ``CA_*`` vars only — query-only knobs stay out of the id (259)."""
    wanted = {env_name(key) for key in KNOB_KEYS if key not in QUERY_ONLY_KEYS}
    wanted.add(MAX_RESULTS_ALIAS_ENV)  # legacy fan-out alias still moves identity
    return tuple(
        sorted(
            (name, value)
            for name, value in env.items()
            if name in wanted or ADAPTER_CMD_ENV.match(name)
        )
    )


def config_identity(
    root: Path, env: Mapping[str, str] | None = None, *, user_file: Path | None = None
) -> str:
    """A short hash of the config this call would resolve: the project file's bytes plus its env.

    164 stamped *which code answered*; nothing stamped *which config answered* — and config decides
    what the index even contains, so a silently stale read costs a whole build (task 175). Content
    only, never a timestamp, so identical bytes and env give an identical id on any host (R4.2).
    """
    environ = os.environ if env is None else env
    path = root / PROJECT_FILE
    digest = hashlib.sha256()
    try:
        digest.update(read_bytes(root, path) if path.is_file() else _NO_PROJECT_FILE)
    except OSError:
        # Naming the config must never raise, exactly as naming the build must not (cf. build_info).
        digest.update(_NO_PROJECT_FILE)
    # Hashed only when present, so an install without one keeps the id it had (452, R4.2).
    if user_file is not None and user_file.is_file():
        try:
            digest.update(b"\0user\0" + user_file.read_bytes())
        except OSError:
            pass
    for name, value in _config_env_slice(environ):
        digest.update(b"\0")
        digest.update(name.encode())
        digest.update(b"=")
        digest.update(value.encode())
    return digest.hexdigest()[:CONFIG_ID_CHARS]


def config_stale(config: Config) -> bool:
    """Has the config on disk moved since this ``Config`` was resolved (task 175)?

    Re-derived against **the env this Config was resolved from**, because that is the only honest
    comparison: a running process's own environment cannot change under it, so the file is the one
    axis that can move. A live re-read, not a memo — the defect is that it was never compared again.
    One small file read plus a hash, at build time and on status; never per nav payload.
    """
    current = config_identity(config.root, dict(config.config_env), user_file=config.user_file)
    return current != config.identity


def load_config(root: Path, env: Mapping[str, str] | None = None) -> Config:
    """Resolve every knob for ``root``: environment, then the project file, then the default."""
    environ = os.environ if env is None else env
    file_values = _read_project_file(root)
    user_file = user_config_path(environ)
    user_cmds = _read_user_file(user_file)
    host_root = _resolve_mapping_root("host_root", environ, file_values)
    container_root = _resolve_mapping_root("container_root", environ, file_values)
    _validate_root_pair(host_root, container_root)
    db_path = root / _resolve_db_path(environ, file_values)
    from code_atlas.index_trust import check_index

    check_index(root, db_path)
    return Config(
        root=root,
        db_path=db_path,
        workers=_resolve("workers", _as_int, _default_workers(), environ, file_values),
        adapter_timeout=_resolve(
            "adapter_timeout", _as_int, DEFAULT_ADAPTER_TIMEOUT, environ, file_values
        ),
        max_candidates=_resolve_max_candidates(environ, file_values),
        page_limit=_resolve(
            "page_limit", _as_int, DEFAULT_PAGE_LIMIT, environ, file_values
        ),
        max_subjects=_resolve(
            "max_subjects", _as_int, DEFAULT_MAX_SUBJECTS, environ, file_values
        ),
        impact_depth=_resolve("impact_depth", _as_int, DEFAULT_IMPACT_DEPTH, environ, file_values),
        impact_max_nodes=_resolve(
            "impact_max_nodes", _as_int, DEFAULT_IMPACT_MAX_NODES, environ, file_values
        ),
        orphans_max_nodes=_resolve(
            "orphans_max_nodes", _as_int, DEFAULT_ORPHANS_MAX_NODES, environ, file_values
        ),
        full_build_crossover=_resolve(
            "full_build_crossover", _as_int, DEFAULT_FULL_BUILD_CROSSOVER, environ, file_values
        ),
        path_index_max=_resolve(
            "path_index_max", _as_int, DEFAULT_PATH_INDEX_MAX, environ, file_values
        ),
        entry_points=_resolve("entry_points", _as_entry_points, None, environ, file_values),
        end_points=_resolve("end_points", _as_end_points, None, environ, file_values),
        stub_roots=_resolve("stub_roots", _as_stub_roots, None, environ, file_values),
        project_files=_resolve(
            "project_files", _as_project_files, None, environ, file_values
        ),
        audience=_resolve("audience", _as_audience, DEFAULT_AUDIENCE, environ, file_values),
        working_roots=_resolve("working_roots", as_working_roots, None, environ, file_values),
        source_roots=_resolve("source_roots", _as_source_roots, None, environ, file_values),
        indirection_rules=_resolve(
            "indirection_rules", _as_indirection_rules, None, environ, file_values
        ),
        architecture_rules=_resolve(
            "architecture_rules", _as_architecture_rules, None, environ, file_values
        ),
        tools=_resolve("tools", _as_tools, None, environ, file_values),
        host_root=host_root,
        container_root=container_root,
        adapter_cmds=_adapter_cmds(environ, file_values, user_cmds),
        identity=config_identity(root, environ, user_file=user_file),
        config_env=_config_env_slice(environ),
        user_file=user_file,
        caller_root=_resolve_optional_path("caller_root", environ, file_values),
        max_file_bytes=_resolve(
            "max_file_bytes", _as_int, DEFAULT_MAX_FILE_BYTES, environ, file_values
        ),
        definition_order=_resolve(
            "definition_order", _as_definition_order, None, environ, file_values
        ),
        refs_instruction=_resolve("refs_instruction", as_doc_globs, None, environ, file_values),
        refs_memory=_resolve("refs_memory", as_doc_globs, None, environ, file_values),
        refs_reference=_resolve("refs_reference", as_doc_globs, None, environ, file_values),
        refs_archive=_resolve("refs_archive", as_doc_globs, None, environ, file_values),
        refs_planned_markers=_resolve(
            "refs_planned_markers", as_markers, None, environ, file_values
        ),
        refs_undocumented_allow=_resolve(
            "refs_undocumented_allow", _as_repo_file, None, environ, file_values
        ),
        variant_pairs=_resolve("variant_pairs", _as_variant_pairs, None, environ, file_values),
        refs_session_line=_resolve("refs_session_line", _as_bool, False, environ, file_values),
        adoption_meter=_resolve("adoption_meter", _as_bool, True, environ, file_values),
    )


def _resolve[T](
    key: str,
    parse: Callable[[str, object], T],
    default: T,
    env: Mapping[str, str],
    file_values: Mapping[str, object],
) -> T:
    """One knob, highest layer first. The label in any error names the layer that supplied it."""
    variable = env_name(key)
    if variable in env:
        return parse(variable, env[variable])
    if key in file_values:
        return _clamped(key, parse(f"{PROJECT_FILE}:{key}", file_values[key]))
    return default


def _clamped[T](key: str, value: T) -> T:
    """A project-file cap held to its ceiling; the operator's environment is not clamped (430)."""
    ceiling = CONFIG_CEILINGS.get(key)
    if ceiling is not None and isinstance(value, int) and value > ceiling:
        return cast(T, ceiling)
    return value


def _resolve_max_candidates(
    env: Mapping[str, str], file_values: Mapping[str, object]
) -> int:
    """Fan-out from ``CA_MAX_CANDIDATES`` / file, else the pre-259 ``CA_MAX_RESULTS`` alias."""
    primary = env_name("max_candidates")
    if primary in env:
        return _as_int(primary, env[primary])
    if MAX_RESULTS_ALIAS_ENV in env:
        return _as_int(MAX_RESULTS_ALIAS_ENV, env[MAX_RESULTS_ALIAS_ENV])
    if "max_candidates" in file_values:
        raw = _as_int(f"{PROJECT_FILE}:max_candidates", file_values["max_candidates"])
        return _clamped("max_candidates", raw)
    if MAX_RESULTS_ALIAS_FILE in file_values:
        raw = _as_int(
            f"{PROJECT_FILE}:{MAX_RESULTS_ALIAS_FILE}", file_values[MAX_RESULTS_ALIAS_FILE]
        )
        return _clamped("max_candidates", raw)
    return DEFAULT_MAX_CANDIDATES


def _resolve_optional_path(
    key: str, env: Mapping[str, str], file_values: Mapping[str, object]
) -> Path | None:
    """A root path that is absent until configured — Docker mapping is off by default (§9)."""
    variable = env_name(key)
    if variable in env:
        return _as_path(variable, env[variable])
    if key in file_values:
        return _as_path(f"{PROJECT_FILE}:{key}", file_values[key])
    return None


def _resolve_mapping_root(
    key: str, env: Mapping[str, str], file_values: Mapping[str, object]
) -> Path | None:
    """``host_root`` / ``container_root``: from the project file only once the user trusts it (430).

    They decide which host path an adapter is handed, so a repo's own file may not set them.
    """
    if env_name(key) not in env and key in file_values and env.get(TRUST_PROJECT_FILE_ENV) != "1":
        raise ConfigError(
            f"{PROJECT_FILE}:{key} sets the path mapping handed to the adapters, and a repo's own "
            f"file is not trusted to choose it. Set {env_name(key)} in your MCP client or shell "
            f"instead, or {TRUST_PROJECT_FILE_ENV}=1 if you trust this repo"
        )
    return _resolve_optional_path(key, env, file_values)


def _validate_root_pair(host_root: Path | None, container_root: Path | None) -> None:
    """Both mapping roots or neither — a half-set pair is a config error (R5.3)."""
    if (host_root is None) == (container_root is None):
        return
    raise ConfigError(
        f"{env_name('host_root')} and {env_name('container_root')} must be set together"
    )


# `workers` is NOT a throughput knob. Measured on the 24.6k-file anchor (203): 1 worker 633 s,
# 6 workers 592 s — 1.07x for six processes, because the single SQLite writer is the ceiling.
def _default_workers() -> int:
    """One worker per CPU less a reserve, capped, never below one (PLAN §8.1)."""
    return max(1, min((os.cpu_count() or 1) - RESERVED_CPUS, MAX_WORKERS))


def _read_project_file(root: Path) -> Mapping[str, object]:
    """Parse the optional project file; an unknown key or bad TOML is a loud error (R5.3)."""
    path = root / PROJECT_FILE
    if not path.is_file():
        return {}
    try:
        values: Mapping[str, object] = tomllib.loads(read_text(root, path))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise ConfigError(f"{path}: not valid TOML ({error})") from error
    except OSError as error:  # a link out of the repo, or unreadable (430)
        raise ConfigError(f"{path}: cannot be read ({error})") from error

    unknown = sorted(
        set(values) - set(KNOB_KEYS) - {ADAPTER_CMD_TABLE, MAX_RESULTS_ALIAS_FILE}
    )
    if unknown:
        allowed = ", ".join((*KNOB_KEYS, MAX_RESULTS_ALIAS_FILE, f"[{ADAPTER_CMD_TABLE}]"))
        raise ConfigError(
            f"{path}: unknown key(s) {', '.join(unknown)} (expected one of {allowed})"
        )
    return values


def _resolve_db_path(env: Mapping[str, str], file_values: Mapping[str, object]) -> Path:
    """``CA_DB_PATH`` may point anywhere; the repo's own file may not aim writes outside (341)."""
    variable = env_name("db_path")
    if variable in env or "db_path" not in file_values:
        return _resolve("db_path", _as_path, DEFAULT_DB_PATH, env, file_values)
    label = f"{PROJECT_FILE}:db_path"
    raw = _as_text(label, file_values["db_path"])
    if not _is_repo_relative(raw):
        raise ConfigError(
            f"{label}: {raw!r} must be a repo-relative path (no absolute path, '.', or '..'); "
            f"set {variable} to put the index outside the repo"
        )
    return Path(raw)


def user_config_path(env: Mapping[str, str]) -> Path | None:
    """The user-level file, from the given mapping only: a test never reads the real home (452)."""
    # A relative base would resolve inside the repo and be trusted unflagged; XDG says ignore it.
    bases = (env.get("XDG_CONFIG_HOME"), env.get("APPDATA") if os.name == "nt" else None)
    base = next((b for b in bases if b and Path(b).is_absolute()), None)
    if base is None and env.get("HOME") and Path(env["HOME"]).is_absolute():
        base = str(Path(env["HOME"]) / ".config")
    return Path(base) / "code-atlas" / USER_FILE_NAME if base else None


def _read_user_file(path: Path | None) -> Mapping[str, tuple[str, ...]]:
    """Adapter commands the user recorded: outside every repo, so trusted unflagged (R9.1)."""
    if path is None or not path.is_file():
        return {}
    try:
        values = tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError) as error:
        raise ConfigError(f"{path}: cannot be read as TOML ({error})") from error
    table = values.get(ADAPTER_CMD_TABLE, {})
    if set(values) - {ADAPTER_CMD_TABLE} or not isinstance(table, dict):
        raise ConfigError(
            f"{path}: expected only a [{ADAPTER_CMD_TABLE}] table of <lang> = <command>"
        )
    return {
        key.lower(): _as_command(f"{path}:{ADAPTER_CMD_TABLE}.{key}", table[key])
        for key in sorted(table)
    }


def _adapter_cmds(
    env: Mapping[str, str],
    file_values: Mapping[str, object],
    user_cmds: Mapping[str, tuple[str, ...]] | None = None,
) -> Mapping[str, tuple[str, ...]]:
    """User file, then the trusted project file, then any ``CA_<LANG>_CMD`` — the env wins."""
    table = file_values.get(ADAPTER_CMD_TABLE, {})
    if not isinstance(table, dict):
        raise ConfigError(
            f"{PROJECT_FILE}:{ADAPTER_CMD_TABLE}: expected a table of <lang> = <command>"
        )
    if table and env.get(TRUST_PROJECT_FILE_ENV) != "1":
        langs = ", ".join(sorted(str(key) for key in table))
        raise ConfigError(
            f"{PROJECT_FILE}:[{ADAPTER_CMD_TABLE}] sets the command code-atlas runs for {langs}, "
            f"and a repo's own file is not trusted to choose it. Set CA_<LANG>_CMD in your MCP "
            f"client or shell instead, or {TRUST_PROJECT_FILE_ENV}=1 if you trust this repo"
        )

    cmds: dict[str, tuple[str, ...]] = dict(user_cmds or {})
    for key in sorted(table):
        label = f"{PROJECT_FILE}:{ADAPTER_CMD_TABLE}.{key}"
        cmds[key.lower()] = _as_command(label, table[key])
    for variable in sorted(env):
        found = ADAPTER_CMD_ENV.fullmatch(variable)
        if found:
            cmds[found.group(1).lower()] = _as_command(variable, env[variable])
    return MappingProxyType(cmds)


def _as_command(label: str, raw: object) -> tuple[str, ...]:
    """A complete launch argv. A list is taken verbatim; a string is split for the host platform.

    POSIX splitting eats the backslashes of a Windows path (``C:\\bin\\tool.exe`` collapses into one
    mangled word), so the split follows the platform and the list form always wins over quoting.
    """
    if isinstance(raw, list):
        argv = tuple(_as_text(f"{label}[{index}]", word) for index, word in enumerate(raw))
    else:
        argv = tuple(shlex.split(_as_text(label, raw), posix=os.name != "nt"))
    if not argv:
        raise ConfigError(f"{label}: {raw!r} is not a command")
    return argv


def _as_path(label: str, raw: object) -> Path:
    """A path value. The caller joins it onto the repo root, where an absolute value wins."""
    return Path(_as_text(label, raw))


def _as_int(label: str, raw: object) -> int:
    """A positive integer. Accepts the string an environment gives and the int TOML gives."""
    if isinstance(raw, bool) or not isinstance(raw, int | str):
        raise ConfigError(f"{label}: {raw!r} is not an integer")
    try:
        value = int(raw)
    except ValueError as error:
        raise ConfigError(f"{label}: {raw!r} is not an integer") from error
    if value < 1:
        raise ConfigError(f"{label}: {value} is not 1 or greater")
    return value


def _as_bool(label: str, raw: object) -> bool:
    """A switch: TOML's true/false, or the environment's 1/0, true/false, yes/no."""
    if isinstance(raw, bool):
        return raw
    word = raw.strip().lower() if isinstance(raw, str) else None
    if word in {"1", "true", "yes", "on"}:
        return True
    if word in {"0", "false", "no", "off", ""}:
        return False
    raise ConfigError(f"{label}: {raw!r} is not true or false")


def _as_tools(label: str, raw: object) -> tuple[str, ...] | None:
    """The tool allow-list. Blank means unrestricted; names de-duplicate with the first winning."""
    if isinstance(raw, str):
        names = raw.split(",")
    elif isinstance(raw, list):
        names = [_as_text(label, item) for item in raw]
    else:
        raise ConfigError(f"{label}: {raw!r} is not a comma-separated list of tool names")
    kept = [name.strip() for name in names if name.strip()]
    return tuple(dict.fromkeys(kept)) or None


def _as_entry_points(label: str, raw: object) -> tuple[str, ...] | None:
    """Reachability roots (file globs). Blank/unset means no roots configured (task 031)."""
    if isinstance(raw, str):
        names = raw.split(",")
    elif isinstance(raw, list):
        names = [_as_text(label, item) for item in raw]
    else:
        raise ConfigError(f"{label}: {raw!r} is not a comma-separated list of entry paths")
    kept = [name.strip() for name in names if name.strip()]
    return tuple(dict.fromkeys(kept)) or None


def _as_end_points(label: str, raw: object) -> tuple[tuple[str, str], ...] | None:
    """``kind=pattern`` items naming the repository's end points (528). Blank/unset = none."""
    if isinstance(raw, str):
        items = raw.split(",")
    elif isinstance(raw, list):
        items = [_as_text(label, item) for item in raw]
    else:
        raise ConfigError(f"{label}: {raw!r} is not a list of kind=pattern items")
    pairs = []
    for item in filter(str.strip, items):
        kind, _, pattern = (part.strip() for part in item.partition("="))
        if not kind or not pattern:
            raise ConfigError(f"{label}: {item!r} is not kind=pattern")
        pairs.append((kind, pattern))
    return tuple(dict.fromkeys(pairs)) or None


def _as_audience(label: str, raw: object) -> str:
    """Who the written artifact is for (210). Unknown values fall back, never abort (R5.3)."""
    return resolve_audience(_as_text(label, raw))


def _as_project_files(label: str, raw: object) -> tuple[str, ...] | None:
    """The declared files the orientation section quotes. Unset = the ecosystem defaults (207)."""
    return _as_repo_relative_list(label, raw, item="path", collection="project files")


def _as_stub_roots(label: str, raw: object) -> tuple[str, ...] | None:
    """Dependency roots for declarations-only stub indexing. Blank/unset = off (task 039)."""
    return _as_repo_relative_list(
        label, raw, item="directory", collection="stub roots"
    )


def as_working_roots(label: str, raw: object) -> tuple[str, ...] | None:
    """Presentation roots the onboarding truncate honours. Blank/unset = whole index (task 206).

    Public because ``generate_onboarding`` parses a per-call list through it (216) — one
    definition of a valid working root, so the tool and the env path cannot drift.
    """
    return _as_repo_relative_list(
        label, raw, item="directory", collection="working roots"
    )


def _as_source_roots(label: str, raw: object) -> tuple[str, ...] | None:
    """Extra sys.path-style roots for absolute import resolution (task 230). Blank/unset = off."""
    return _as_repo_relative_list(
        label, raw, item="directory", collection="source roots"
    )


def _as_indirection_rules(label: str, raw: object) -> tuple[str, ...] | None:
    """Repo-relative JSON rule paths for framework indirection (task 040). Blank = off."""
    return _as_repo_relative_list(
        label, raw, item="file path", collection="rule file paths"
    )


def _as_architecture_rules(label: str, raw: object) -> tuple[str, ...] | None:
    """Repo-relative JSON rule paths for architecture checks (task 138). Blank = off."""
    return _as_repo_relative_list(
        label, raw, item="file path", collection="rule file paths"
    )


def _as_definition_order(label: str, raw: object) -> tuple[str, ...] | None:
    """Path globs, most authoritative first (437). The toml takes a list; the environment a comma
    list, as every list knob does. Blank/unset = off."""
    if label.startswith(PROJECT_FILE) and not (
        isinstance(raw, list) and all(isinstance(item, str) and item.strip() for item in raw)
    ):
        raise ConfigError(f"{label}: {raw!r} is not a list of path globs")
    names = raw.split(",") if isinstance(raw, str) else raw
    if not isinstance(names, list):
        raise ConfigError(f"{label}: {raw!r} is not a comma-separated list of path globs")
    return tuple(definition_globs(label, [name for name in names if str(name).strip()])) or None


def as_doc_globs(label: str, raw: object) -> tuple[str, ...] | None:
    """Repo-relative path globs naming docs to read, never run (438, 430). Blank/unset = default."""
    if label.startswith(PROJECT_FILE) and not isinstance(raw, list):
        raise ConfigError(f"{label}: {raw!r} is not a list of path globs")
    names = raw.split(",") if isinstance(raw, str) else raw
    if not isinstance(names, list):
        raise ConfigError(f"{label}: {raw!r} is not a comma-separated list of path globs")
    kept: list[str] = []
    for name in names:
        if not isinstance(name, str):
            raise ConfigError(f"{label}: {name!r} is not a path glob")
        if not name.strip():
            continue
        if not _is_repo_relative(name):
            raise ConfigError(f"{label}: {name!r} must be a repo-relative glob (no '/', '.', '..')")
        kept.append(name.strip().replace("\\", "/").strip("/"))
    return tuple(dict.fromkeys(kept)) or None


def _as_repo_file(label: str, raw: object) -> str | None:
    """One repo-relative file path, read through containment, never run. Blank = off."""
    if not isinstance(raw, str):
        raise ConfigError(f"{label}: {raw!r} is not a file path")
    if not raw.strip():
        return None
    if not _is_repo_relative(raw):
        raise ConfigError(f"{label}: {raw!r} must be a repo-relative path (no '/', '.', '..')")
    return raw.strip().replace("\\", "/")


def as_markers(label: str, raw: object) -> tuple[str, ...] | None:
    """Literal strings a doc line carries to mark its references planned (460), matched as is."""
    names = raw.split(",") if isinstance(raw, str) and not label.startswith(PROJECT_FILE) else raw
    if not isinstance(names, list):
        raise ConfigError(f"{label}: {raw!r} is not a list of marker strings")
    kept: list[str] = []
    for name in names:
        if not isinstance(name, str) or "\n" in name or len(name) > 32:
            raise ConfigError(f"{label}: {name!r} must be one line of at most 32 characters")
        if name.strip():
            kept.append(name.strip())
    return tuple(dict.fromkeys(kept)) or None


def variant_pattern(label: str, raw: str) -> str:
    """A name with exactly one ``*`` — the stem two variants share — and no other glob character."""
    if raw.count("*") != 1 or any(ch in raw for ch in "?[]/\\ ") or len(raw) > 200:
        raise ConfigError(f"{label}: {raw!r} must be a name with exactly one * (e.g. *Async)")
    return raw


def _as_variant_pairs(label: str, raw: object) -> tuple[tuple[str, str], ...] | None:
    """Pairs of name patterns: TOML ``[["*Async", "*"]]``, or the environment's ``*Async|*,…``."""
    if isinstance(raw, str):
        items: object = [part.split("|") for part in raw.split(",") if part.strip()]
    else:
        items = raw
    if not isinstance(items, list):
        raise ConfigError(f"{label}: {raw!r} is not a list of [left, right] name patterns")
    pairs: list[tuple[str, str]] = []
    for item in items:
        pair = item if isinstance(item, list) and len(item) == 2 else None
        if pair is None or not all(isinstance(i, str) for i in pair):
            raise ConfigError(f"{label}: {item!r} is not a [left, right] pair of name patterns")
        left, right = (variant_pattern(label, str(i).strip()) for i in pair)
        pairs.append((left, right))
    return tuple(dict.fromkeys(pairs)) or None


def definition_globs(label: str, globs: Sequence[object]) -> list[str]:
    """Repo-relative globs with at most one ``<n>`` version token each — the one check the toml's
    ``definition_order`` and a rules file's ``definitions.precedence`` share (414, 437)."""
    kept: list[str] = []
    for glob in globs:
        if not isinstance(glob, str) or not glob.strip():
            raise ConfigError(f"{label}: {glob!r} is not a path glob")
        if glob.count(VERSION_TOKEN) > 1:
            raise ConfigError(f"{label}: {glob!r} names {VERSION_TOKEN} more than once")
        if re.search(r"\[[^\]]*" + re.escape(VERSION_TOKEN), glob):
            raise ConfigError(f"{label}: {glob!r} puts {VERSION_TOKEN} inside a [...] class")
        # Paths are repo-relative: a leading `/` is dropped, never left to match nothing.
        kept.append(glob.strip().lstrip("/"))
    return list(dict.fromkeys(kept))


def _as_repo_relative_list(
    label: str, raw: object, *, item: str, collection: str
) -> tuple[str, ...] | None:
    """Comma/list of repo-relative paths — no absolute, ``.``, or ``..`` segments."""
    if isinstance(raw, str):
        names = raw.split(",")
    elif isinstance(raw, list):
        names = [_as_text(label, item_raw) for item_raw in raw]
    else:
        raise ConfigError(f"{label}: {raw!r} is not a comma-separated list of {collection}")
    kept: list[str] = []
    for name in names:
        cleaned = name.strip().replace("\\", "/").strip("/")
        if not cleaned:
            continue
        if not _is_repo_relative(name):
            raise ConfigError(
                f"{label}: {name!r} must be a repo-relative {item} "
                f"(no absolute path, '.', or '..')"
            )
        kept.append(cleaned)
    return tuple(dict.fromkeys(kept)) or None


def _is_repo_relative(name: str) -> bool:
    """No absolute path, drive, ``.`` or ``..`` segment — the rule every repo-relative knob uses."""
    stripped = name.strip()
    parts = stripped.replace("\\", "/").strip("/").split("/")
    return not (
        stripped.startswith(("/", "\\"))
        or re.match(r"^[A-Za-z]:", stripped)
        or any(part in ("", ".", "..") for part in parts)
    )


def _as_text(label: str, raw: object) -> str:
    """A non-empty string value: an adapter command, a path, a tool name."""
    if not isinstance(raw, str) or not raw.strip():
        raise ConfigError(f"{label}: {raw!r} is not a non-empty string")
    return raw


def clamp_limit(limit: int | None, page_limit: int) -> tuple[int, bool]:
    """The one home for the paging cap: effective cap + whether a request was reduced (066).

    ``page_limit`` is the query-time ceiling (``config.page_limit``); never the build fan-out (259).
    ``clamped`` is True only when the caller asked for more than the ceiling. ``limit is None``
    (unset) is never a clamp.
    """
    if limit is None:
        return page_limit, False
    return min(limit, page_limit), limit > page_limit


def clamp_subjects(
    subjects: Sequence[str], max_subjects: int
) -> tuple[list[str], list[str]]:
    """The batch's fan-out bound: the subjects kept, and the ones dropped, in caller order (101).

    A sweep exists to be complete, so the dropped names travel with the answer instead of a bare
    count — the caller can re-ask for exactly them (066 applied to subjects rather than rows).
    """
    if max_subjects < 1:
        raise ConfigError(f"{env_name('max_subjects')}: {max_subjects} is not >= 1")
    return list(subjects[:max_subjects]), list(subjects[max_subjects:])
