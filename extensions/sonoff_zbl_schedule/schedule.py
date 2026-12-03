"""Read and save a selected ZBL week through an explicitly bound transport."""

import asyncio
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from .wire import (
    DAYS, DaySchedule, ScheduleError, WeekSchedule,
    check_write_status, read_request, read_week, validate_day, write_request,
)


class ScheduleTransport(Protocol):
    """Only the selected device's heating schedule operations are available."""

    async def active_group(self) -> int:
        """Return the device's currently active group from a fresh read."""
        ...

    async def week_response(self, command: bytes) -> Iterable[bytes]:
        """Read all day responses correlated to this request and the bound device."""
        ...

    async def activate(self, group: int) -> None:
        """Write only the approved active group, without restarting the device."""
        ...

    async def write_day(self, command: bytes) -> bytes:
        """Send one encoded 0x13 schedule write and return its correlated status."""
        ...


@dataclass(frozen=True)
class ScheduleSnapshot:
    """Bind an editable week to the target group and original active group."""

    group: int
    active: int
    week: WeekSchedule


@dataclass(frozen=True)
class SaveResult:
    """Return a verified outcome or the exact attempted effects for recovery."""

    state: str
    activation: str
    attempted_days: tuple[int, ...]
    verified_days: tuple[int, ...]
    error: str | None = None


def copy_days(week: WeekSchedule, source: int, destination: tuple[int, ...]) -> WeekSchedule:
    """Apply the selected day's points to other days without touching the device."""
    if len(week) != DAYS or len(destination) > DAYS or type(source) is not int or not 0 <= source < DAYS:
        raise ScheduleError("invalid_schedule")
    draft = list(week)
    validate_day(draft[source])
    for day in destination:
        if type(day) is not int or not 0 <= day < DAYS:
            raise ScheduleError("invalid_schedule")
        draft[day] = draft[source]
    return tuple(draft)


class DeviceSchedule:
    """Serialize reads and approved writes sharing one selected device."""

    def __init__(self, transport: ScheduleTransport, *, timeout: float = 60) -> None:
        """Keep transport and lock scoped to a single selected device."""
        if not 0 < timeout <= 120:
            raise ValueError("invalid_schedule_timeout")
        self._transport = transport
        self._timeout = timeout
        self._lock = asyncio.Lock()

    async def _read(self, group: int) -> ScheduleSnapshot:
        """Read the selected week without changing the active group."""
        command = read_request(group)
        active = await self._transport.active_group()
        read_request(active)  # Require a valid fresh active-group response.
        week = read_week(group, await self._transport.week_response(command))
        if await self._transport.active_group() != active:
            raise ScheduleError("active_group_changed")
        return ScheduleSnapshot(group, active, week)

    async def read(self, group: int) -> ScheduleSnapshot:
        """Return a complete consistent snapshot or a bounded safe failure."""
        async with self._lock:
            try:
                async with asyncio.timeout(self._timeout):
                    return await self._read(group)
            except TimeoutError:
                raise ScheduleError("schedule_timeout") from None
            except OSError:
                raise ScheduleError("device_unavailable") from None

    async def save(self, original: ScheduleSnapshot, replacement: WeekSchedule, *, allow_activation: bool) -> SaveResult:
        """Verify the original week, apply explicit writes once and read the device back."""
        if len(replacement) != DAYS:
            raise ScheduleError("invalid_schedule")
        for points in replacement:
            validate_day(points)
        attempted: list[int] = []
        activation = "not_requested"
        async with self._lock:
            try:
                async with asyncio.timeout(self._timeout):
                    if await self._read(original.group) != original:
                        raise ScheduleError("schedule_changed")
                    changed = [day for day in range(DAYS) if replacement[day] != original.week[day]]
                    if not changed:
                        return SaveResult("verified", activation, (), tuple(range(DAYS)))
                    if original.active != original.group:
                        if allow_activation is not True:
                            raise ScheduleError("activation_confirmation_required")
                        activation = "unconfirmed"
                        await self._transport.activate(original.group)
                        if await self._transport.active_group() != original.group:
                            raise ScheduleError("activation_not_verified")
                        activation = "verified"

                    # Combine only equivalent edits and record the attempt before radio I/O.
                    groups: dict[DaySchedule, list[int]] = {}
                    for day in changed:
                        groups.setdefault(replacement[day], []).append(day)
                    for points, days in groups.items():
                        if await self._transport.active_group() != original.group:
                            raise ScheduleError("active_group_changed")
                        attempted.extend(days)
                        mask = sum(1 << day for day in days)
                        ack = await self._transport.write_day(write_request(original.group, mask, points))
                        check_write_status(original.group, ack)

                    observed = await self._read(original.group)
                    verified = tuple(day for day in range(DAYS) if observed.week[day] == replacement[day])
                    if len(verified) != DAYS or observed.active != original.group:
                        return SaveResult("verification_failed", activation, tuple(attempted), verified, "verification_failed")
                    return SaveResult("verified", activation, tuple(attempted), verified)
            except (TimeoutError, OSError, ScheduleError) as error:
                code = ("schedule_timeout" if isinstance(error, TimeoutError) else
                        "device_unavailable" if isinstance(error, OSError) else str(error))
                if attempted or activation != "not_requested":
                    # Never repeat writes after a partial or unconfirmed device response.
                    return SaveResult("unconfirmed", activation, tuple(attempted), (), code)
                raise ScheduleError(code) from None
