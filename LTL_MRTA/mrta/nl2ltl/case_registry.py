from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict


FormulaRenderer = Callable[[int | None], str]


def _fixed_formula(value: str) -> FormulaRenderer:
    return lambda robot_count=None: value


def _case_9_formula(robot_count: int | None) -> str:
    if robot_count is None:
        raise ValueError("case 9 requires robot_count")
    return (
        "[]<> l2_1_{0}_0 && []<> l3_1_{1}_0 && [] <> l4_1_{2}_0 && "
        "(!l4_1_1 U (l5_1_1_0 && l6_1_1_0))"
    ).format(robot_count, robot_count // 2, robot_count // 2)


def _case_10_formula(robot_count: int | None) -> str:
    if robot_count is None:
        raise ValueError("case 10 requires robot_count")
    return (
        "[]<> l3_1_{0}_0 && []<> (l2_1_{1}_1 && <> l4_1_{2}_1) &&  "
        "<> (l5_1_3_0 || l6_1_3_0) &&[] ! l6_1_4"
    ).format(robot_count // 4, robot_count // 2, robot_count // 2)


@dataclass(frozen=True)
class CaseSpec:
    case_id: int
    workspace_name: str
    english_task: str
    formula_renderer: FormulaRenderer
    default_robot_count: int | None = None
    region_aliases: Dict[str, str] = field(default_factory=dict)

    def render_formula(self, robot_count: int | None = None) -> str:
        effective_count = (
            self.default_robot_count if robot_count is None else robot_count
        )
        return self.formula_renderer(effective_count)


def build_default_case_registry() -> Dict[int, CaseSpec]:
    return {
        1: CaseSpec(
            case_id=1,
            workspace_name="case1",
            english_task=(
                "Eventually, the same two type-1 robots visit region l2 and later "
                "the same two type-1 robots visit region l3. Eventually one type-2 "
                "robot visits region l4. Region l3 must stay unsatisfied until l4 is satisfied."
            ),
            formula_renderer=_fixed_formula(
                "<> ((l2_1_2_1 && ! l3_1_2) && <> l3_1_2_1) && <> l4_2_1_0 && (! l3_1_2 U l4_2_1_0)"
            ),
        ),
        2: CaseSpec(
            case_id=2,
            workspace_name="case1",
            english_task="Infinitely often, one type-1 robot visits l2 and later the same robot visits l3.",
            formula_renderer=_fixed_formula("[] <> (l2_1_1_1 && <> l3_1_1_1)"),
        ),
        3: CaseSpec(
            case_id=3,
            workspace_name="case2",
            english_task="Infinitely often, the same two type-1 robots visit l2, then l3, then l4, then l5 in sequence.",
            formula_renderer=_fixed_formula(
                "[]<> (l2_1_2_1 && <> (l3_1_2_1 && <> (l4_1_2_1 && <> l5_1_2_1)))"
            ),
        ),
        4: CaseSpec(
            case_id=4,
            workspace_name="case2",
            english_task="Infinitely often, the same two type-1 robots visit l2 and later l3. Whenever l5_1_1_2 becomes true, it must keep holding until l4_2_1_0 after the next step. Region l4_1_2 must never hold.",
            formula_renderer=_fixed_formula(
                "[]<> (l2_1_2_1 && <> (l3_1_2_1)) && [] (l5_1_1_2 -> X (l5_1_1_2 U l4_2_1_0)) && []! l4_1_2"
            ),
        ),
        5: CaseSpec(
            case_id=5,
            workspace_name="case2",
            english_task="Eventually l4_2_1_1 holds and from the next step it remains true until l3_1_2_0. Also infinitely often l4_2_1_1 holds and later the same team reaches l3_2_1_1.",
            formula_renderer=_fixed_formula(
                "<> (l4_2_1_1 && X (l4_2_1_1 U l3_1_2_0)) && [] <> (l4_2_1_1 && <> l3_2_1_1)"
            ),
        ),
        6: CaseSpec(
            case_id=6,
            workspace_name="case2",
            english_task="Infinitely often either l3_1_1_1 or l5_1_1_1 holds, infinitely often either l3_2_2_0 or l5_2_2_0 holds, and infinitely often l2_1_1_1 holds. Regions l4_1_2 and l4_2_2 must always stay false.",
            formula_renderer=_fixed_formula(
                "[]<> (l3_1_1_1 || l5_1_1_1) && []<> (l3_2_2_0 || l5_2_2_0) && []<> l2_1_1_1&& []! l4_1_2 && []! l4_2_2"
            ),
        ),
        7: CaseSpec(
            case_id=7,
            workspace_name="case2",
            english_task="Infinitely often l4_2_1_0 holds and later becomes false again; infinitely often l5_1_1_0 holds and later becomes false again; eventually l3_1_3_0 and l3_2_2_0 hold together.",
            formula_renderer=_fixed_formula(
                "[]<> (l4_2_1_0 && X (<> !l4_2_1)) && []<> (l5_1_1_0 && X (<> !l5_1_1)) && <> (l3_1_3_0 && l3_2_2_0) "
            ),
        ),
        8: CaseSpec(
            case_id=8,
            workspace_name="case2",
            english_task="Infinitely often the same two type-2 robots visit l4, later l2, and later l5. l2_2_1 and l5_2_1 must remain false until l4_2_2_1 first becomes true. Also either l5_1_2_0 or l3_1_2_0 must hold infinitely often.",
            formula_renderer=_fixed_formula(
                "[]<> (l4_2_2_1 && <> (l2_2_2_1 && <> l5_2_2_1)) && !l2_2_1 U l4_2_2_1 && !l5_2_1 U l4_2_2_1 && ([]<> l5_1_2_0  || [] <> l3_1_2_0)"
            ),
        ),
        9: CaseSpec(
            case_id=9,
            workspace_name="case3",
            english_task="Infinitely often all robots visit l2, infinitely often half of them visit l3, infinitely often half of them visit l4, and l4_1_1 must remain false until l5_1_1_0 and l6_1_1_0 hold together.",
            formula_renderer=_case_9_formula,
            default_robot_count=8,
            region_aliases={
                "x0": "l1",
                "b1": "l2",
                "b2": "l3",
                "b3": "l4",
                "g1": "l5",
                "g2": "l6",
            },
        ),
        10: CaseSpec(
            case_id=10,
            workspace_name="case3",
            english_task="Infinitely often one quarter of the robots visit l3. Infinitely often the same half of the robots visit l2 and later l4. Eventually either l5_1_3_0 or l6_1_3_0 holds, and l6_1_4 must always stay false.",
            formula_renderer=_case_10_formula,
            default_robot_count=8,
            region_aliases={
                "x0": "l1",
                "b1": "l2",
                "b2": "l3",
                "b3": "l4",
                "g1": "l5",
                "g2": "l6",
            },
        ),
    }
