"""Which tools the server serves (§12), importable without ``fastmcp`` (545).

``code-atlas query`` checks ``CA_TOOLS`` in every mode, and most of its modes ask no MCP tool.
"""

from __future__ import annotations

from code_atlas.config import ConfigError
from code_atlas.tools import (
    architecture_overview,
    build_or_update_index,
    check_architecture_rules,
    check_column_defaults,
    class_diagram,
    compute,
    diff_architecture,
    explain_path,
    file_outline,
    find_callers,
    find_implementations,
    find_orphans,
    find_references,
    find_view_data,
    generate_onboarding,
    get_index_status,
    guided_tour,
    impact,
    impact_modules,
    include_graph,
    reachable_from,
    read_symbol,
    search_symbol,
    subtree_dependencies,
    trace_capability,
    verify_refs,
)

# Every tool this server knows how to serve, in the order a client is offered them (§12).
TOOL_NAMES: tuple[str, ...] = (
    get_index_status.NAME,
    build_or_update_index.NAME,
    search_symbol.NAME,
    file_outline.NAME,
    read_symbol.NAME,
    find_callers.NAME,
    find_references.NAME,
    find_implementations.NAME,
    find_view_data.NAME,
    include_graph.NAME,
    impact.NAME,
    impact_modules.NAME,
    subtree_dependencies.NAME,
    reachable_from.NAME,
    find_orphans.NAME,
    compute.NAME,
    verify_refs.NAME,
    explain_path.NAME,
    architecture_overview.NAME,
    guided_tour.NAME,
    trace_capability.NAME,
    generate_onboarding.NAME,
    check_architecture_rules.NAME,
    check_column_defaults.NAME,
    diff_architecture.NAME,
    class_diagram.NAME,
)

# Opt-in field-round-18 keep-list — set CA_TOOLS to this comma-join (268). Default stays TOOL_NAMES.
FIELD18_TOOLS: tuple[str, ...] = (
    get_index_status.NAME,
    search_symbol.NAME,
    read_symbol.NAME,
    find_callers.NAME,
    find_references.NAME,
    impact.NAME,
)


def allowed_tools(tools: tuple[str, ...] | None) -> tuple[str, ...]:
    """Resolve the ``CA_TOOLS`` allow-list against what exists; unset or blank means every tool.

    ``config.py`` validates the list's shape but cannot know tool names, so membership is checked
    here — an allow-list of typos would otherwise serve nothing and look like a working server.
    """
    if tools is None:
        return TOOL_NAMES
    unknown = sorted(set(tools) - set(TOOL_NAMES))
    if unknown:
        raise ConfigError(
            f"CA_TOOLS names unknown tool(s) {', '.join(unknown)} "
            f"(this server serves {', '.join(TOOL_NAMES)})"
        )
    return tuple(name for name in TOOL_NAMES if name in tools)


def tools_not_served(tools: tuple[str, ...] | None) -> tuple[str, ...]:
    """The tools ``CA_TOOLS`` leaves out, in serving order — a list written for an older release
    freezes the surface, so every tool added since is named here (464)."""
    if tools is None:
        return ()
    return tuple(name for name in TOOL_NAMES if name not in tools)
