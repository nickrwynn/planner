from __future__ import annotations

import os
import random
from datetime import datetime, timedelta, timezone

from app.scheduling.feasibility import workload_feasibility
from app.scheduling.objectives import PROFILE_WEIGHTS, weights_for
from app.scheduling.solver import solve
from app.scheduling.types import Interval, SchedulableTask, SchedulingProblem
from app.scheduling.validator import validate_schedule


UTC = timezone.utc


def _horizon():
    start = datetime(2026, 4, 6, 12, 0, tzinfo=UTC)  # Monday 12:00 UTC
    end = datetime(2026, 4, 7, 12, 0, tzinfo=UTC)
    return start, end


def _problem(**kwargs) -> SchedulingProblem:
    start, end = _horizon()
    defaults = dict(
        horizon_start=start,
        horizon_end=end,
        timezone="UTC",
        min_sleep_minutes=480,
        sleep_start_local="23:00",
        timeout_seconds=5.0,
    )
    defaults.update(kwargs)
    return SchedulingProblem(**defaults)


def test_solver_runs_without_llm_provider_env():
    os.environ.pop("CURSOR_API_KEY", None)
    os.environ.pop("OPENAI_API_KEY", None)
    problem = _problem(
        tasks=[
            SchedulableTask(task_id="hw", title="Homework", remaining_minutes=60, deadline=datetime(2026, 4, 7, 11, 0, tzinfo=UTC))
        ]
    )
    result = solve(problem)
    assert result.status in {"OPTIMAL", "FEASIBLE"}
    report = validate_schedule(problem, result)
    assert report["ok"], report["errors"]
    assert sum(int((s.end - s.start).total_seconds() // 60) for s in result.sessions if s.task_id == "hw") >= 60


def test_overlap_with_fixed_class_is_infeasible_or_avoided():
    start, end = _horizon()
    problem = _problem(
        tasks=[SchedulableTask(task_id="hw", title="Homework", remaining_minutes=60)],
        fixed=[
            Interval(
                start=start,
                end=end,
                title="All-day class",
                locked=True,
                kind="fixed_commitment",
            )
        ],
    )
    result = solve(problem)
    assert result.status == "INFEASIBLE"
    assert any("hard constraint" in e.lower() or "no legal" in e.lower() or "no schedule" in e.lower() for e in result.explanation)


def test_locked_session_is_preserved():
    start, _ = _horizon()
    locked = Interval(
        start=start + timedelta(hours=1),
        end=start + timedelta(hours=2),
        title="Locked study",
        task_id="old",
        locked=True,
        kind="work_session",
        block_id="lock-1",
    )
    problem = _problem(
        tasks=[SchedulableTask(task_id="hw", title="Homework", remaining_minutes=60)],
        existing_sessions=[locked],
        scope="everything",
    )
    result = solve(problem)
    assert result.status in {"OPTIMAL", "FEASIBLE"}
    assert any(s.block_id == "lock-1" and s.start == locked.start and s.end == locked.end for s in result.sessions)
    assert validate_schedule(problem, result)["ok"]


def test_find_a_spot_moves_nothing():
    start, _ = _horizon()
    existing = Interval(
        start=start + timedelta(hours=1),
        end=start + timedelta(hours=2),
        title="Existing",
        task_id="old",
        kind="work_session",
        block_id="ex-1",
    )
    problem = _problem(
        tasks=[SchedulableTask(task_id="new", title="New task", remaining_minutes=60)],
        existing_sessions=[existing],
        scope="find_a_spot",
        insert_task_ids=["new"],
    )
    result = solve(problem)
    assert result.status in {"OPTIMAL", "FEASIBLE"}
    assert any(s.block_id == "ex-1" and s.start == existing.start for s in result.sessions)
    assert validate_schedule(problem, result)["ok"]


def test_non_splittable_is_one_session():
    problem = _problem(
        tasks=[
            SchedulableTask(
                task_id="examprep",
                title="Exam prep",
                remaining_minutes=90,
                splittable=False,
                min_session_minutes=90,
                max_session_minutes=90,
            )
        ]
    )
    result = solve(problem)
    assert result.status in {"OPTIMAL", "FEASIBLE"}
    placed = [s for s in result.sessions if s.task_id == "examprep"]
    assert len(placed) == 1
    assert validate_schedule(problem, result)["ok"]


def test_splittable_task_can_use_multiple_sessions():
    problem = _problem(
        tasks=[
            SchedulableTask(
                task_id="read",
                title="Reading",
                remaining_minutes=120,
                splittable=True,
                min_session_minutes=30,
                max_session_minutes=60,
                preferred_session_minutes=60,
            )
        ]
    )
    result = solve(problem)
    assert result.status in {"OPTIMAL", "FEASIBLE"}
    placed = [s for s in result.sessions if s.task_id == "read"]
    assert len(placed) >= 2
    assert validate_schedule(problem, result)["ok"]


def test_frozen_predecessor_blocks_early_successor():
    start, end = _horizon()
    frozen = Interval(
        start=start + timedelta(hours=3),
        end=start + timedelta(hours=4),
        title="Locked A",
        task_id="a",
        block_id="lock-a",
        locked=True,
        kind="work_session",
    )
    problem = _problem(
        tasks=[
            SchedulableTask(task_id="a", title="A", remaining_minutes=0, splittable=False),
            SchedulableTask(task_id="b", title="B", remaining_minutes=60, splittable=False, depends_on=["a"]),
        ],
        existing_sessions=[frozen],
    )
    result = solve(problem)
    assert result.status in {"OPTIMAL", "FEASIBLE"}
    b_start = min(s.start for s in result.sessions if s.task_id == "b")
    assert b_start >= frozen.end
    assert validate_schedule(problem, result)["ok"]


def test_completed_predecessor_does_not_block_successor():
    problem = _problem(
        tasks=[
            SchedulableTask(task_id="b", title="B", remaining_minutes=60, splittable=False, depends_on=["a"]),
        ]
    )
    result = solve(problem)
    assert result.status in {"OPTIMAL", "FEASIBLE"}
    assert any(s.task_id == "b" for s in result.sessions)


def test_dependency_order():
    problem = _problem(
        tasks=[
            SchedulableTask(task_id="a", title="A", remaining_minutes=60, splittable=False),
            SchedulableTask(task_id="b", title="B", remaining_minutes=60, splittable=False, depends_on=["a"]),
        ]
    )
    result = solve(problem)
    assert result.status in {"OPTIMAL", "FEASIBLE"}
    a_end = max(s.end for s in result.sessions if s.task_id == "a")
    b_start = min(s.start for s in result.sessions if s.task_id == "b")
    assert b_start >= a_end
    assert validate_schedule(problem, result)["ok"]


def test_travel_buffer_is_respected():
    start, _ = _horizon()
    problem = _problem(
        tasks=[SchedulableTask(task_id="hw", title="Homework", remaining_minutes=60)],
        fixed=[
            Interval(
                start=start + timedelta(hours=2),
                end=start + timedelta(hours=3),
                title="Appointment",
                locked=True,
                travel_minutes=30,
                kind="fixed_commitment",
            )
        ],
    )
    result = solve(problem)
    assert result.status in {"OPTIMAL", "FEASIBLE"}
    appt_busy_end = start + timedelta(hours=3, minutes=30)
    appt_busy_start = start + timedelta(hours=2)
    for session in result.sessions:
        if session.task_id == "hw":
            assert session.end <= appt_busy_start or session.start >= appt_busy_end
    assert validate_schedule(problem, result)["ok"]


def test_sleep_constraint():
    problem = _problem(
        horizon_start=datetime(2026, 4, 6, 22, 0, tzinfo=UTC),
        horizon_end=datetime(2026, 4, 7, 8, 0, tzinfo=UTC),
        tasks=[SchedulableTask(task_id="hw", title="Homework", remaining_minutes=180, splittable=False)],
        min_sleep_minutes=480,
        sleep_start_local="23:00",
    )
    result = solve(problem)
    assert result.status == "INFEASIBLE"


def test_deadline_conflict():
    start, _ = _horizon()
    problem = _problem(
        tasks=[
            SchedulableTask(
                task_id="hw",
                title="Homework",
                remaining_minutes=180,
                splittable=False,
                deadline=start + timedelta(hours=1),
            )
        ]
    )
    result = solve(problem)
    assert result.status == "INFEASIBLE"


def test_invalid_duration():
    problem = _problem(tasks=[SchedulableTask(task_id="hw", title="Homework", remaining_minutes=-5)])
    result = solve(problem)
    assert result.status == "INVALID_INPUT"


def test_timeout_is_not_infeasible():
    start = datetime(2026, 4, 6, 8, 0, tzinfo=UTC)
    end = datetime(2026, 4, 13, 8, 0, tzinfo=UTC)
    tasks = [
        SchedulableTask(task_id=f"t{i}", title=f"T{i}", remaining_minutes=90, splittable=True)
        for i in range(18)
    ]
    problem = SchedulingProblem(
        horizon_start=start,
        horizon_end=end,
        timezone="UTC",
        tasks=tasks,
        timeout_seconds=0.05,
    )
    result = solve(problem)
    assert result.status != "INVALID_INPUT"
    if result.status in {"TIMEOUT", "UNKNOWN"}:
        assert result.status != "INFEASIBLE"
        assert any("timeout" in e.lower() or "did not establish" in e.lower() for e in result.explanation)
    elif result.status in {"OPTIMAL", "FEASIBLE"}:
        assert validate_schedule(problem, result)["ok"]
    else:
        # True infeasibility is allowed only when the solver established it with more time.
        relaxed = solve(
            SchedulingProblem(
                horizon_start=start,
                horizon_end=end,
                timezone="UTC",
                tasks=tasks,
                timeout_seconds=8.0,
            )
        )
        if result.status == "INFEASIBLE":
            assert relaxed.status == "INFEASIBLE"


def test_dst_spring_forward_sleep_uses_local_clock():
    # America/New_York springs forward 2026-03-08 02:00 -> 03:00.
    problem = SchedulingProblem(
        horizon_start=datetime(2026, 3, 8, 4, 0, tzinfo=UTC),  # 23:00 previous evening EST? 04:00 UTC = 23:00 EST on Mar 7
        horizon_end=datetime(2026, 3, 8, 16, 0, tzinfo=UTC),
        timezone="America/New_York",
        min_sleep_minutes=480,
        sleep_start_local="23:00",
        tasks=[SchedulableTask(task_id="hw", title="Homework", remaining_minutes=60)],
        timeout_seconds=5.0,
    )
    result = solve(problem)
    assert result.status in {"OPTIMAL", "FEASIBLE"}
    report = validate_schedule(problem, result)
    assert report["ok"], report["errors"]
    from zoneinfo import ZoneInfo

    ny = ZoneInfo("America/New_York")
    for session in result.sessions:
        local = session.start.astimezone(ny)
        assert not (local.hour >= 23 or local.hour < 7)


def test_workload_shortfall_does_not_consume_sleep():
    start, end = _horizon()
    problem = _problem(
        tasks=[SchedulableTask(task_id="big", title="Big", remaining_minutes=20 * 60)],
    )
    feas = workload_feasibility(problem)
    assert feas["required_effort_minutes"] == 20 * 60
    assert feas["shortfall_minutes"] > 0
    assert feas["feasible_load"] is False
    assert feas["protected_sleep_minutes"] > 0
    result = solve(problem)
    assert result.status == "INFEASIBLE"
    assert result.feasibility["shortfall_minutes"] > 0


def test_profile_weights_documented_and_distinct():
    assert set(PROFILE_WEIGHTS) >= {"balanced", "front_loaded", "performance", "low_stress", "deep_work", "custom"}
    assert weights_for("front_loaded")["P"] > weights_for("balanced")["P"]
    problem = _problem(tasks=[SchedulableTask(task_id="hw", title="Homework", remaining_minutes=60)], profile="deep_work")
    result = solve(problem)
    assert result.weights == weights_for("deep_work")


def test_hard_relaxation_is_rejected():
    problem = _problem(
        tasks=[SchedulableTask(task_id="hw", title="Homework", remaining_minutes=60)],
        allow_hard_relaxation=True,
    )
    result = solve(problem)
    assert result.status == "INVALID_INPUT"


def test_generated_combinatorial_instances():
    rng = random.Random(20261231)
    start, end = _horizon()
    for i in range(12):
        n = rng.randint(1, 4)
        tasks = []
        for j in range(n):
            tasks.append(
                SchedulableTask(
                    task_id=f"g{i}-{j}",
                    title=f"G{i}-{j}",
                    remaining_minutes=rng.choice([30, 45, 60]),
                    splittable=rng.choice([True, False]),
                    min_session_minutes=30,
                    max_session_minutes=60,
                )
            )
        problem = SchedulingProblem(
            horizon_start=start,
            horizon_end=end,
            timezone="UTC",
            tasks=tasks,
            timeout_seconds=5.0,
        )
        result = solve(problem)
        if result.status in {"OPTIMAL", "FEASIBLE"}:
            report = validate_schedule(problem, result)
            assert report["ok"], (i, report["errors"], result.as_dict())
        else:
            assert result.status in {"INFEASIBLE", "TIMEOUT", "UNKNOWN"}
            if result.status in {"TIMEOUT", "UNKNOWN"}:
                assert result.status != "INFEASIBLE"


def test_today_scope_keeps_new_sessions_inside_window():
    start, _ = _horizon()
    problem = _problem(
        horizon_end=start + timedelta(hours=1),
        tasks=[SchedulableTask(task_id="hw", title="Homework", remaining_minutes=90, splittable=False)],
        scope="today",
    )
    result = solve(problem)
    assert result.status == "INFEASIBLE"
    for session in result.sessions:
        assert session.end <= start + timedelta(hours=1)


def test_preserved_completed_session_does_not_count_as_split():
    start, _ = _horizon()
    done = Interval(
        start=start,
        end=start + timedelta(minutes=30),
        title="Partial",
        task_id="examprep",
        completed=True,
        kind="work_session",
        block_id="done-1",
    )
    problem = _problem(
        tasks=[
            SchedulableTask(
                task_id="examprep",
                title="Exam prep",
                remaining_minutes=60,
                splittable=False,
                min_session_minutes=60,
                max_session_minutes=60,
            )
        ],
        existing_sessions=[done],
    )
    result = solve(problem)
    assert result.status in {"OPTIMAL", "FEASIBLE"}, result.explanation
    assert validate_schedule(problem, result)["ok"]
    assert any(s.block_id == "done-1" for s in result.sessions)


def test_unassigned_work_session_is_preserved():
    start, _ = _horizon()
    loose = Interval(
        start=start + timedelta(hours=2),
        end=start + timedelta(hours=3),
        title="Unassigned",
        kind="work_session",
        block_id="loose-1",
    )
    problem = _problem(
        tasks=[SchedulableTask(task_id="hw", title="Homework", remaining_minutes=60)],
        existing_sessions=[loose],
        scope="everything",
    )
    result = solve(problem)
    assert result.status in {"OPTIMAL", "FEASIBLE"}
    assert any(s.block_id == "loose-1" and s.start == loose.start for s in result.sessions)
    assert validate_schedule(problem, result)["ok"]


def test_validator_rejects_overlap_independently():
    problem = _problem(tasks=[SchedulableTask(task_id="hw", title="Homework", remaining_minutes=60)])
    from app.scheduling.types import PlacedSession, SolveResult

    start, _ = _horizon()
    fake = SolveResult(
        status="OPTIMAL",
        sessions=[
            PlacedSession(task_id="hw", title="A", start=start, end=start + timedelta(hours=1)),
            PlacedSession(task_id="hw", title="B", start=start + timedelta(minutes=30), end=start + timedelta(hours=2)),
        ],
    )
    report = validate_schedule(problem, fake)
    assert report["ok"] is False
    assert any("Overlap" in e for e in report["errors"])
