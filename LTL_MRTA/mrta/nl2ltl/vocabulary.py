from __future__ import annotations

from typing import Dict, Set


WORKSPACE_REGIONS: Dict[str, Set[str]] = {
    "case1": {"l1", "l2", "l3", "l4", "l5", "l6"},
    "case2": {"l1", "l2", "l3", "l4", "l5", "l6"},
    "case3": {"l1", "l2", "l3", "l4", "l5", "l6"},
    "supermarket": {"p0", "p1", "p2", "p3", "p4", "p5", "p6", "p7"},
}

WORKSPACE_ALIASES: Dict[str, Dict[str, str]] = {
    "case3": {
        "x0": "l1",
        "b1": "l2",
        "b2": "l3",
        "b3": "l4",
        "g1": "l5",
        "g2": "l6",
    }
}


def get_workspace_regions(workspace_name: str) -> Set[str]:
    if workspace_name not in WORKSPACE_REGIONS:
        raise ValueError(f"Unknown workspace: {workspace_name}")
    return WORKSPACE_REGIONS[workspace_name]


def resolve_region_alias(workspace_name: str, region_name: str) -> str:
    aliases = WORKSPACE_ALIASES.get(workspace_name, {})
    return aliases.get(region_name, region_name)
