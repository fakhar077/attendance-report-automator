import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from attendance_report import summarise  # noqa: E402


def test_late_absent_and_hours():
    rows = [
        {"employee_id": "E1", "name": "Ali", "check_in": "09:30",
         "check_out": "17:30", "status": "present"},
        {"employee_id": "E1", "name": "Ali", "check_in": "",
         "check_out": "", "status": "absent"},
        {"employee_id": "E1", "name": "Ali", "check_in": "09:00",
         "check_out": "17:00", "status": "present"},
    ]
    [ali] = summarise(rows, late_after="09:15")
    assert (ali.present, ali.late, ali.absent) == (2, 1, 1)
    assert ali.avg_hours == 8.0
    assert ali.attendance_pct == 66.7


def test_overnight_shift_and_seconds_format():
    rows = [
        {"employee_id": "E1", "name": "Night Owl", "check_in": "22:00:00",
         "check_out": "06:00:00", "status": "present"},
        {"employee_id": "E1", "name": "Night Owl", "check_in": "22:30",
         "check_out": "06:30", "status": "present"},
    ]
    [owl] = summarise(rows, late_after="22:15")
    assert (owl.present, owl.late, owl.absent) == (2, 1, 0)
    assert owl.avg_hours == 8.0


def test_sorted_by_attendance():
    rows = [
        {"employee_id": "E2", "name": "B", "check_in": "",
         "check_out": "", "status": "absent"},
        {"employee_id": "E1", "name": "A", "check_in": "09:00",
         "check_out": "17:00", "status": "present"},
    ]
    assert [p.name for p in summarise(rows)] == ["A", "B"]
