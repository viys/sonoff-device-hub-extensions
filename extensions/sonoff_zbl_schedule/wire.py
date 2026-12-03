"""Encode the pinned TRV-ZBL heating schedule and check correlated replies."""

from collections.abc import Iterable
from dataclasses import dataclass
from struct import Struct


GROUPS = 3
DAYS = 7
MAX_POINTS = 12
HEATING = 1
_SCHEDULE_KIND = 1
_DAY_MASK = (1 << DAYS) - 1
_TRANSITION = Struct("<Hh")


class ScheduleError(ValueError):
    """A fixed schedule protocol failure that exposes no device values."""


@dataclass(frozen=True)
class Transition:
    """A minute after midnight and a heat setpoint in hundredths of a degree Celsius."""

    minute: int
    heat_x100: int


type DaySchedule = tuple[Transition, ...]
type WeekSchedule = tuple[DaySchedule, ...]


def _check_group(group: int) -> None:
    """Require the device's unsigned zero-based group, with no bool coercion."""
    if type(group) is not int or not 0 <= group < GROUPS:
        raise ScheduleError("invalid_group")


def validate_day(points: DaySchedule) -> None:
    """Accept only ordered, unpadded points within firmware limits."""
    if not 1 <= len(points) <= MAX_POINTS:
        raise ScheduleError("invalid_schedule")
    previous = -1
    for point in points:
        if (
            not isinstance(point, Transition)
            or type(point.minute) is not int or not previous < point.minute <= 1439
            or type(point.heat_x100) is not int or not 500 <= point.heat_x100 <= 3000
        ):
            raise ScheduleError("invalid_schedule")
        previous = point.minute


def read_request(group: int) -> bytes:
    """Request all seven days for a group without writing the active-group attribute."""
    _check_group(group)
    return bytes((_SCHEDULE_KIND, 0, group))


def write_request(group: int, day_mask: int, points: DaySchedule) -> bytes:
    """Encode one approved day or set of equivalent days for the active group."""
    _check_group(group)
    if type(day_mask) is not int or not 1 <= day_mask <= _DAY_MASK:
        raise ScheduleError("invalid_day_mask")
    validate_day(points)
    return bytes((_SCHEDULE_KIND, 1, group, len(points), day_mask, HEATING)) + b"".join(
        _TRANSITION.pack(point.minute, point.heat_x100) for point in points
    )


def read_day(group: int, frame: bytes) -> tuple[int, DaySchedule]:
    """Decode exactly one returned day and strip repeated firmware padding."""
    _check_group(group)
    if len(frame) < 6 or tuple(frame[:3]) != (_SCHEDULE_KIND, 0, group):
        raise ScheduleError("unexpected_reply")
    count, mask, mode = frame[3:6]
    if not 0 < mask <= _DAY_MASK or mask.bit_count() != 1:
        raise ScheduleError("unexpected_reply")
    if mode != HEATING:
        raise ScheduleError("unsupported_schedule_mode")
    if not 1 <= count <= MAX_POINTS or len(frame) != 6 + count * _TRANSITION.size:
        raise ScheduleError("unexpected_reply")
    points = [Transition(*pair) for pair in _TRANSITION.iter_unpack(frame[6:])]
    # Equal trailing copies from the firmware carry no separate transition.
    while len(points) > 1 and points[-1] == points[-2]:
        points.pop()
    normalized = tuple(points)
    validate_day(normalized)
    return mask.bit_length() - 1, normalized


def read_week(group: int, frames: Iterable[bytes]) -> WeekSchedule:
    """Require all seven days and reject any contradictory duplicate frame."""
    _check_group(group)
    days = {}
    for count, frame in enumerate(frames, 1):
        if count > 2 * DAYS:
            raise ScheduleError("unexpected_reply")
        day, points = read_day(group, frame)
        if day in days and days[day] != points:
            raise ScheduleError("conflicting_reply")
        days[day] = points
    if len(days) != DAYS:
        raise ScheduleError("incomplete_week")
    return tuple(days[day] for day in range(DAYS))


def check_write_status(group: int, frame: bytes) -> None:
    """Check the private command acknowledgement before a separate fresh read-back."""
    _check_group(group)
    if len(frame) != 4 or tuple(frame[:3]) != (_SCHEDULE_KIND, 1, group):
        raise ScheduleError("unexpected_reply")
    if frame[3] != 0:
        raise ScheduleError("write_rejected")
