from __future__ import annotations

from datetime import datetime
import os
import pickle
from typing import Iterable

import networkx as nx
import numpy as np

from mrta.result_types import SolveResult
from mrta.task import Task
from mrta.workspace_case1 import Workspace as WorkspaceCase1
from mrta.workspace_case3 import Workspace as WorkspaceCase3
from mrta.workspace_supermarket import Workspace as WorkspaceSupermarket


def build_workspace(workspace_name: str, robot_count: int | None = None):
    if workspace_name in {"case1", "case2"}:
        return WorkspaceCase1()
    if workspace_name == "case3":
        if robot_count is None:
            raise ValueError("case3 workspace requires robot_count")
        return WorkspaceCase3(robot_count)
    if workspace_name == "supermarket":
        return WorkspaceSupermarket()
    raise ValueError(f"Unknown workspace: {workspace_name}")


def _get_candidate_modes(workspace_name: str, candidate_modes: Iterable[str] | None) -> list[str]:
    if candidate_modes is not None:
        return list(candidate_modes)
    if workspace_name == "case1":
        return ["sequential", "simultaneous"]
    return ["simultaneous"]


def solve_formula(
    formula: str,
    workspace_name: str,
    robot_count: int | None = None,
    *,
    loop: bool = True,
    partial_or_full: str = "f",
    show: bool = False,
    draw: bool = False,
    only_first: bool = False,
    candidate_modes: Iterable[str] | None = None,
):
    from mrta import milp
    from mrta import milp_suf
    from mrta import poset
    from mrta import weighted_ts
    from mrta import weighted_ts_suffix
    from mrta.GMAPP import compute_path_cost, mapp, return_to_initial
    from mrta.buchi_parse import Buchi
    from mrta.vis import vis

    os.makedirs("./data", exist_ok=True)

    workspace = build_workspace(workspace_name, robot_count=robot_count)
    with open("data/workspace", "wb") as file_handle:
        pickle.dump(workspace, file_handle)

    type_robot_location = workspace.type_robot_location.copy()
    task = Task(formula=formula)
    buchi = Buchi(task, workspace)
    start = datetime.now()
    collision = {"simultaneous": True, "sequential": False}
    candidate_modes_list = _get_candidate_modes(workspace_name, candidate_modes)

    try:
        buchi.construct_buchi_graph()
    except Exception as exc:  # pragma: no cover - planner dependency path
        return SolveResult(
            formula=formula,
            workspace_name=workspace_name,
            feasible=False,
            error_message=str(exc),
        )

    best_cost = np.inf
    best_horizon = None
    best_mode = None
    success_count = 0
    init_acpt = buchi.get_init_accept()

    for mode in candidate_modes_list:
        for pair, _ in init_acpt:
            init_state, accept_state = pair[0], pair[1]
            pruned_subgraph, _, paths = buchi.get_subgraph(init_state, accept_state, "prefix")
            edge2element, element2edge = buchi.get_element(pruned_subgraph)
            if not edge2element:
                continue

            element_component2label = buchi.element2label2eccl(element2edge, pruned_subgraph)
            hasse_graphs = buchi.map_path_to_element_sequence(edge2element, paths)

            for _, poset_relation, pos, hasse_diagram in hasse_graphs:
                workspace.type_robot_location = type_robot_location.copy()
                workspace.update_after_prefix()
                buchi.atomic_prop = workspace.atomic_prop
                buchi.regions = workspace.regions

                robot2eccl = poset.element2robot2eccl(pos, element2edge, pruned_subgraph)
                incomparable_element, larger_element, _, strict_larger_element = poset.incomparable_larger(
                    pos, poset_relation, hasse_diagram
                )
                (
                    init_type_robot_node,
                    element_component_clause_literal_node,
                    node_location_type_component_element,
                    num_nodes,
                ) = weighted_ts.construct_node_set(
                    pos, element2edge, pruned_subgraph, workspace.type_robot_label
                )

                edge_set = weighted_ts.construct_edge_set(
                    pos,
                    element_component_clause_literal_node,
                    element2edge,
                    pruned_subgraph,
                    element_component2label,
                    init_type_robot_node,
                    incomparable_element,
                    strict_larger_element,
                    larger_element,
                    buchi.imply,
                )
                ts = weighted_ts.construct_graph(
                    num_nodes,
                    node_location_type_component_element,
                    edge_set,
                    workspace.p2p,
                )
                maximal_element = [
                    node for node in hasse_diagram.nodes() if hasse_diagram.in_degree(node) == 0
                ]
                (
                    robot_waypoint_pre,
                    robot_time_pre,
                    id2robots,
                    _,
                    robot_waypoint_axis,
                    robot_time_axis,
                    _,
                    acpt_run,
                ) = milp.construct_milp_constraint(
                    ts,
                    workspace.type_num,
                    pos,
                    pruned_subgraph,
                    element2edge,
                    element_component_clause_literal_node,
                    poset_relation,
                    init_type_robot_node,
                    strict_larger_element,
                    incomparable_element,
                    larger_element,
                    robot2eccl,
                    init_state,
                    buchi,
                    maximal_element,
                    show,
                )
                if not robot_waypoint_pre:
                    continue

                for robot, time in list(robot_time_pre.items()):
                    if time[-1] == 0 and len(time) == 1:
                        del robot_time_pre[robot]
                        del robot_waypoint_pre[robot]
                for robot, time in list(robot_time_axis.items()):
                    if not time:
                        del robot_time_axis[robot]
                        del robot_waypoint_axis[robot]

                robot_path_pre = mapp(
                    workspace,
                    buchi,
                    acpt_run,
                    robot_waypoint_axis,
                    robot_time_axis,
                    mode,
                    show,
                    partial_or_full,
                    collision_avoidance=collision[mode],
                )
                workspace.type_robot_location = {
                    robot: path[-1] for robot, path in robot_path_pre.items()
                }
                workspace.update_after_prefix(loop)
                buchi.atomic_prop = workspace.atomic_prop
                buchi.regions = workspace.regions

                last_subtask = acpt_run[-1]
                if buchi.remove_init_attr:
                    nx.set_node_attributes(pruned_subgraph, {init_state: buchi.remove_init_attr})

                if buchi.ap_sat_label(
                    pruned_subgraph.nodes[accept_state]["label"],
                    pruned_subgraph.nodes[accept_state]["neg_label"],
                ):
                    cost_pre = compute_path_cost(robot_path_pre)
                    horizon = len(robot_path_pre[next(iter(robot_path_pre))])
                    if cost_pre < best_cost:
                        best_cost = cost_pre
                        best_horizon = horizon
                        best_mode = mode
                    success_count += 1
                    if draw:
                        vis(
                            0,
                            workspace,
                            robot_path_pre,
                            {robot: [len(path)] * 2 for robot, path in robot_path_pre.items()},
                            [],
                        )
                    if only_first:
                        break
                    continue

                pruned_subgraph_suf, _, paths_suf = buchi.get_subgraph(
                    accept_state, accept_state, "suffix", last_subtask
                )
                if not pruned_subgraph_suf or not paths_suf:
                    continue

                edge2element_suf, element2edge_suf = buchi.get_element(pruned_subgraph_suf)
                element_component2label_suf = buchi.element2label2eccl(
                    element2edge_suf, pruned_subgraph_suf
                )
                hasse_graphs_suf = buchi.map_path_to_element_sequence(edge2element_suf, paths_suf)

                for _, poset_relation_suf, pos_suf, hasse_diagram_suf in hasse_graphs_suf:
                    robot2eccl_suf = poset.element2robot2eccl(
                        pos_suf, element2edge_suf, pruned_subgraph_suf
                    )
                    (
                        incomparable_element_suf,
                        larger_element_suf,
                        _,
                        strict_larger_element_suf,
                    ) = poset.incomparable_larger(pos_suf, poset_relation_suf, hasse_diagram_suf)
                    minimal_element_suf = [
                        node
                        for node in hasse_diagram_suf.nodes()
                        if hasse_diagram_suf.out_degree(node) == 0
                    ]
                    (
                        init_type_robot_node_suf,
                        element_component_clause_literal_node_suf,
                        node_location_type_component_element_suf,
                        num_nodes_suf,
                        final_element_type_robot_node,
                    ) = weighted_ts_suffix.construct_node_set(
                        pos_suf,
                        element2edge_suf,
                        pruned_subgraph_suf,
                        workspace.type_robot_label,
                        minimal_element_suf,
                        last_subtask,
                        loop,
                    )
                    edge_set_suf = weighted_ts_suffix.construct_edge_set(
                        pos_suf,
                        element_component_clause_literal_node_suf,
                        element2edge_suf,
                        pruned_subgraph_suf,
                        element_component2label_suf,
                        init_type_robot_node_suf,
                        incomparable_element_suf,
                        strict_larger_element_suf,
                        larger_element_suf,
                        buchi.imply,
                        minimal_element_suf,
                        final_element_type_robot_node,
                    )
                    ts_suf = weighted_ts_suffix.construct_graph(
                        num_nodes_suf,
                        node_location_type_component_element_suf,
                        edge_set_suf,
                        workspace.p2p,
                    )
                    maximal_element_suf = [
                        node
                        for node in hasse_diagram_suf.nodes()
                        if hasse_diagram_suf.in_degree(node) == 0
                    ]
                    (
                        robot_waypoint_suf,
                        robot_time_suf,
                        _,
                        _,
                        robot_waypoint_axis_suf,
                        robot_time_axis_suf,
                        _,
                        acpt_run_suf,
                    ) = milp_suf.construct_milp_constraint(
                        ts_suf,
                        workspace.type_num,
                        pos_suf,
                        pruned_subgraph_suf,
                        element2edge_suf,
                        element_component_clause_literal_node_suf,
                        poset_relation_suf,
                        init_type_robot_node_suf,
                        strict_larger_element_suf,
                        incomparable_element_suf,
                        larger_element_suf,
                        robot2eccl_suf,
                        id2robots,
                        accept_state,
                        buchi,
                        minimal_element_suf,
                        final_element_type_robot_node,
                        workspace.type_robot_label,
                        maximal_element_suf,
                        last_subtask,
                        show,
                        loop,
                    )
                    if not robot_waypoint_suf:
                        continue

                    for robot, time in list(robot_time_suf.items()):
                        if time[-1] == 0 and len(time) == 1:
                            del robot_time_suf[robot]
                            del robot_waypoint_suf[robot]
                    for robot, time in list(robot_time_axis_suf.items()):
                        if not time:
                            del robot_time_axis_suf[robot]
                            del robot_waypoint_axis_suf[robot]

                    robot_path_suf = mapp(
                        workspace,
                        buchi,
                        acpt_run_suf,
                        robot_waypoint_axis_suf,
                        robot_time_axis_suf,
                        mode,
                        show,
                        partial_or_full,
                        collision_avoidance=collision[mode],
                    )

                    if not loop:
                        horizon = workspace.longest_time(
                            {robot: path[-1] for robot, path in robot_path_suf.items()},
                            workspace.type_robot_location,
                        )
                        acpt_run_return = {
                            "subtask": "return",
                            "time_element": [horizon, -1],
                            "essential_robot_edge": {
                                label: [type_robot]
                                for type_robot, label in workspace.type_robot_label.items()
                            },
                            "essential_clause_edge": last_subtask["essential_clause_edge"],
                            "neg_edge": last_subtask["neg_edge"],
                            "essential_robot_vertex": last_subtask["essential_robot_edge"],
                            "neg_vertex": last_subtask["neg_edge"],
                        }
                        robot_path_return = return_to_initial(
                            workspace,
                            acpt_run_return,
                            {robot: path[-1] for robot, path in robot_path_suf.items()},
                            show,
                        )
                        for robot, path in robot_path_suf.items():
                            path += robot_path_return[robot][1:]

                    cost_pre = compute_path_cost(robot_path_pre)
                    cost_suf = compute_path_cost(robot_path_suf)
                    total_cost = cost_pre + cost_suf
                    horizon = len(robot_path_pre[next(iter(robot_path_pre))]) + len(
                        robot_path_suf[next(iter(robot_path_suf))]
                    )
                    if total_cost < best_cost:
                        best_cost = total_cost
                        best_horizon = horizon
                        best_mode = mode
                    success_count += 1
                    if draw:
                        robot_path = {
                            robot: path + robot_path_suf[robot][1:] + robot_path_suf[robot][1:]
                            for robot, path in robot_path_pre.items()
                        }
                        vis(
                            0,
                            workspace,
                            robot_path,
                            {robot: [len(path)] * 2 for robot, path in robot_path.items()},
                            [],
                        )
                    if only_first:
                        break

    runtime_seconds = (datetime.now() - start).total_seconds()
    if success_count == 0:
        return SolveResult(
            formula=formula,
            workspace_name=workspace_name,
            feasible=False,
            runtime_seconds=runtime_seconds,
            error_message="No feasible path found.",
        )
    return SolveResult(
        formula=formula,
        workspace_name=workspace_name,
        feasible=True,
        best_cost=float(best_cost),
        runtime_seconds=runtime_seconds,
        horizon=best_horizon,
        mode=best_mode,
        path_count=success_count,
    )
