"""Check the TRV-ZBL heating schedule codec against known protocol bytes."""

import unittest

from extensions.sonoff_zbl_schedule.wire import (
    ScheduleError, Transition, check_write_status, read_day, read_request, read_week, write_request,
)


DRAFT = (Transition(0, 500), Transition(1439, 3000))


class ZBLWireTests(unittest.TestCase):
    """Exercise each operation without accessing HA or hardware."""

    def test_read_header_and_write_bytes(self):
        """Encode a complete heating write and a three-byte non-mutating read."""
        self.assertEqual(read_request(2), b"\x01\x00\x02")
        self.assertEqual(write_request(2, 0x22, DRAFT).hex(), "0101020222010000f4019f05b80b")
        with self.assertRaisesRegex(ScheduleError, "^invalid_group$"):
            read_request(True)
        with self.assertRaisesRegex(ScheduleError, "^invalid_day_mask$"):
            write_request(0, 0x80, DRAFT)

    def test_padding_and_week_assembly(self):
        """Strip firmware padding and accept seven out-of-order day replies."""
        body = bytes.fromhex("0000f4019f05b80b") + bytes.fromhex("9f05b80b") * 10
        frames = [bytes((1, 0, 2, 12, 1 << day, 1)) + body for day in range(7)]
        self.assertEqual(read_day(2, frames[6]), (6, DRAFT))
        self.assertEqual(read_week(2, [*reversed(frames), frames[0]]), (DRAFT,) * 7)
        with self.assertRaisesRegex(ScheduleError, "^incomplete_week$"):
            read_week(2, frames[:6])
        other = bytes.fromhex("0100020101010000f401")
        with self.assertRaisesRegex(ScheduleError, "^conflicting_reply$"):
            read_week(2, [*frames, other])

    def test_ranges_and_malformed_payload(self):
        """Reject unsupported mode, malformed length, time and temperatures."""
        for points in ((), (Transition(1440, 500),), (Transition(0, 499),),
                       (Transition(0, 3001),), (Transition(1, 500), Transition(1, 500))):
            with self.subTest(points=points), self.assertRaisesRegex(ScheduleError, "^invalid_schedule$"):
                write_request(0, 1, points)
        with self.assertRaisesRegex(ScheduleError, "^unsupported_schedule_mode$"):
            read_day(0, bytes.fromhex("0100000101020000f401"))
        with self.assertRaisesRegex(ScheduleError, "^unexpected_reply$"):
            read_day(0, bytes.fromhex("0100000101010000f40100"))

    def test_write_ack(self):
        """Require the selected group and reject a failed status."""
        check_write_status(1, b"\x01\x01\x01\x00")
        with self.assertRaisesRegex(ScheduleError, "^write_rejected$"):
            check_write_status(1, b"\x01\x01\x01\x01")
        with self.assertRaisesRegex(ScheduleError, "^unexpected_reply$"):
            check_write_status(2, b"\x01\x01\x01\x00")


if __name__ == "__main__":
    unittest.main(verbosity=2)
