"""Device-scoped C4 panel operations with explicit, short-lived write approval."""

from asyncio import Task, create_task, gather, shield
from dataclasses import asdict, dataclass
from time import monotonic
from uuid import uuid4

from .schedule import DeviceSchedule, SaveResult, ScheduleSnapshot
from .wire import DAYS, MAX_POINTS, ScheduleError, Transition, WeekSchedule, validate_day


PANEL_API = 1
_SNAPSHOT_TTL = 600
_APPROVAL_TTL = 120
_MAX_TOKENS = 16


@dataclass(frozen=True)
class _Snapshot:
    """Keep the exact original values server-side for the authorizing administrator."""

    owner: str
    schedule: ScheduleSnapshot
    expires: float


@dataclass(frozen=True)
class _Approval:
    """Freeze the draft and activation requirement at the point of confirmation."""

    owner: str
    original: ScheduleSnapshot
    draft: WeekSchedule
    activate: bool
    expires: float


def _draft_week(raw: object) -> WeekSchedule:
    """Decode the bounded, integer-only panel API shape into immutable values."""
    if not isinstance(raw, list) or len(raw) != DAYS:
        raise ScheduleError("invalid_schedule")
    days = []
    for day in raw:
        if not isinstance(day, list) or not 1 <= len(day) <= MAX_POINTS or any(
            not isinstance(point, list) or len(point) != 2 for point in day
        ):
            raise ScheduleError("invalid_schedule")
        points = tuple(Transition(minute, heat) for minute, heat in day)
        validate_day(points)
        days.append(points)
    return tuple(days)


class ZblScheduleController:
    """Keep server-side panel sessions and share one operation lock per valve."""

    def __init__(self, schedule: DeviceSchedule) -> None:
        """Use one instance per currently bound native device."""
        self._schedule = schedule
        self._snapshots: dict[str, _Snapshot] = {}
        self._approvals: dict[str, _Approval] = {}
        self._writes: set[Task[SaveResult]] = set()
        self._closed = False

    def _check_open(self) -> None:
        """Reject new actions during panel unload or device replacement."""
        if self._closed:
            raise ScheduleError("device_unavailable")

    async def async_read(self, owner: str, group: int) -> dict:
        """Read and retain the exact week used as the editing baseline."""
        self._check_open()
        schedule = await self._schedule.read(group)
        self._check_open()
        now = monotonic()
        self._snapshots = {key: item for key, item in self._snapshots.items()
                           if item.expires > now and item.owner != owner}
        if len(self._snapshots) >= _MAX_TOKENS:
            raise ScheduleError("too_many_sessions")
        # Moving to a fresh editing baseline also abandons the owner's previous confirmation.
        self._approvals = {key: item for key, item in self._approvals.items() if item.owner != owner}
        token = uuid4().hex
        self._snapshots[token] = _Snapshot(owner, schedule, now + _SNAPSHOT_TTL)
        return {"api": PANEL_API, "snapshot_id": token, "group": schedule.group, "active_group": schedule.active,
                "week": [[[point.minute, point.heat_x100] for point in day] for day in schedule.week]}

    def prepare(self, owner: str, snapshot_id: str, raw: object) -> dict:
        """Return the scope and activation effect to be confirmed by the panel."""
        self._check_open()
        now = monotonic()
        snapshot = self._snapshots.get(snapshot_id)
        if snapshot is None or snapshot.owner != owner or snapshot.expires <= now:
            raise ScheduleError("invalid_snapshot")
        draft = _draft_week(raw)
        original = snapshot.schedule
        changed = [day for day in range(DAYS) if draft[day] != original.week[day]]
        activate = bool(changed) and original.active != original.group
        self._approvals = {key: item for key, item in self._approvals.items()
                           if item.expires > now and item.owner != owner}
        if len(self._approvals) >= _MAX_TOKENS:
            raise ScheduleError("too_many_sessions")
        token = uuid4().hex
        self._approvals[token] = _Approval(owner, original, draft, activate, min(now + _APPROVAL_TTL, snapshot.expires))
        return {"api": PANEL_API, "approval_id": token, "group": original.group, "active_group": original.active,
                "requires_activation": activate, "changed_days": changed}

    async def async_approve(self, owner: str, approval_id: str, *, activate: bool) -> dict:
        """Consume a confirmation once and wait for verification, even if the caller disconnects."""
        self._check_open()
        plan = self._approvals.get(approval_id)
        if plan is None or plan.owner != owner or plan.expires <= monotonic():
            raise ScheduleError("invalid_approval")
        if type(activate) is not bool or activate != plan.activate:
            raise ScheduleError("activation_confirmation_required")
        del self._approvals[approval_id]
        task = create_task(self._schedule.save(plan.original, plan.draft, allow_activation=activate))
        self._writes.add(task)
        task.add_done_callback(self._write_done)
        return {"api": PANEL_API, **asdict(await shield(task))}

    def _write_done(self, task: Task[SaveResult]) -> None:
        """Release completed tasks and retrieve errors after a possible disconnect."""
        self._writes.discard(task)
        if not task.cancelled():
            task.exception()

    async def async_close(self) -> None:
        """Revoke unused approvals and drain already confirmed operations."""
        self._closed = True
        self._snapshots.clear()
        self._approvals.clear()
        await shield(gather(*self._writes, return_exceptions=True))
