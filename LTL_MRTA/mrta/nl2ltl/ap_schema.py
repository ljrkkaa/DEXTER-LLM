from __future__ import annotations

from dataclasses import dataclass
import re


AP_PATTERN = re.compile(
    r"^(?P<region>[A-Za-z]\d+)_(?P<robot_type>\d+)_(?P<robot_count>\d+)_(?P<same_robot_group>\d+)$"
)


@dataclass(frozen=True)
class APAtom:
    region: str
    robot_type: int
    robot_count: int
    same_robot_group: int


def parse_ap(token: str) -> APAtom:
    match = AP_PATTERN.fullmatch(token.strip())
    if not match:
        raise ValueError(f"Invalid atomic proposition: {token}")

    return APAtom(
        region=match.group("region"),
        robot_type=int(match.group("robot_type")),
        robot_count=int(match.group("robot_count")),
        same_robot_group=int(match.group("same_robot_group")),
    )


def format_ap(atom: APAtom) -> str:
    return (
        f"{atom.region}_{atom.robot_type}_{atom.robot_count}_{atom.same_robot_group}"
    )
