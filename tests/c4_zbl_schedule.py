"""Verify the ZBL read, confirmation and write/read-back state machine."""

import asyncio
import unittest

from extensions.sonoff_zbl_schedule.schedule import DeviceSchedule, copy_days
from extensions.sonoff_zbl_schedule.wire import ScheduleError, Transition, read_day, write_request


BASE = (Transition(0, 1600),)
EDIT = (Transition(0, 1600), Transition(365, 2100))


class SimulatedValve:
    """Expose the firmware constraints with controlled acknowledgements and failures."""

    def __init__(self):
        """Keep independent group contents and observe every mutation."""
        self.active = 0
        self.groups = [list((BASE,) * 7) for _ in range(3)]
        self.writes = []
        self.activations = []
        self.fail_write_number = None
        self.drop_updates = False
        self.stall = False

    async def active_group(self):
        """Report just the simulator's current active group."""
        return self.active

    async def week_response(self, command):
        """Return seven frames without implicitly switching active group."""
        if self.stall:
            await asyncio.sleep(3)
        assert command[:2] == b"\x01\x00"
        group = command[2]
        responses = []
        for day, points in enumerate(self.groups[group]):
            raw = write_request(group, 1 << day, points)
            responses.append(raw[:1] + b"\x00" + raw[2:])
        return responses

    async def activate(self, group):
        """Record each explicit activation."""
        self.activations.append(group)
        self.active = group

    async def write_day(self, command):
        """Reject out-of-group writes and permit injected ack or persistence faults."""
        group = command[2]
        mask = command[4]
        self.writes.append(mask)
        if group != self.active or len(self.writes) == self.fail_write_number:
            return command[:3] + b"\x01"
        if not self.drop_updates:
            for day in range(7):
                if mask & (1 << day):
                    response = command[:1] + b"\x00" + command[2:4] + bytes((1 << day,)) + command[5:]
                    self.groups[group][day] = read_day(group, response)[1]
        return command[:3] + b"\x00"


class ScheduleWorkflowTests(unittest.IsolatedAsyncioTestCase):
    """Verify non-mutating reads and meaningful effects after failures."""

    async def test_read_and_consent(self):
        """Read a non-active group, require consent, then save and verify a weekday copy."""
        valve = SimulatedValve()
        schedule = DeviceSchedule(valve)
        current = await schedule.read(2)
        self.assertEqual(current.active, 0)
        self.assertEqual(valve.activations, [])
        draft = (BASE, EDIT, BASE, BASE, BASE, BASE, BASE)
        edited = copy_days(draft, 1, (2, 3, 4, 5))
        with self.assertRaisesRegex(ScheduleError, "^activation_confirmation_required$"):
            await schedule.save(current, edited, allow_activation=False)
        self.assertEqual(valve.writes, [])
        result = await schedule.save(current, edited, allow_activation=True)
        self.assertEqual(result.state, "verified")
        self.assertEqual(result.activation, "verified")
        self.assertEqual(valve.activations, [2])
        self.assertEqual(valve.writes, [0x3E])
        self.assertEqual((await schedule.read(2)).week, edited)
        with self.assertRaisesRegex(ScheduleError, "^schedule_changed$"):
            await schedule.save(current, edited, allow_activation=True)
        self.assertEqual(valve.writes, [0x3E])

    async def test_partial_without_retry_and_failed_readback(self):
        """A rejected later day and an acknowledged lost write cannot pass verification."""
        valve = SimulatedValve()
        schedule = DeviceSchedule(valve)
        current = await schedule.read(0)
        draft = (EDIT, (Transition(0, 1700),), BASE, BASE, BASE, BASE, BASE)
        valve.fail_write_number = 2
        result = await schedule.save(current, draft, allow_activation=False)
        self.assertEqual((result.state, result.error), ("unconfirmed", "write_rejected"))
        self.assertEqual(result.attempted_days, (0, 1))
        self.assertEqual(valve.writes, [1, 2])
        valve.drop_updates = True
        current = await schedule.read(0)
        result = await schedule.save(current, draft, allow_activation=False)
        self.assertEqual(result.state, "verification_failed")
        self.assertEqual(result.attempted_days, (1,))
        self.assertEqual(result.verified_days, (0, 2, 3, 4, 5, 6))

    async def test_timeout(self):
        """Abort a stalled read without issuing a device mutation."""
        valve = SimulatedValve()
        valve.stall = True
        schedule = DeviceSchedule(valve, timeout=0.01)
        with self.assertRaisesRegex(ScheduleError, "^schedule_timeout$"):
            await schedule.read(2)
        self.assertEqual(valve.activations, [])
        self.assertEqual(valve.writes, [])
