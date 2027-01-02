import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from attendance_report import main, summarise  # noqa: E402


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


def test_human_readable_headers():
    # Excel/HRMS exports often use "Employee ID" / "Check In" instead of
    # snake_case; those rows used to be skipped silently (0 people).
    rows = [
        {"Employee ID": "E1", "Name": "Ali", "Check In": "09:00",
         "Check Out": "17:00", "Status": "present"},
        {"\ufeffemployee_id": "E2", "name": "Sara", "check-in": "09:30",
         "check-out": "17:30", "status": "present"},
    ]
    people = summarise(rows, late_after="09:15")
    assert [(p.name, p.present, p.late) for p in people] == [
        ("Ali", 1, 0), ("Sara", 1, 1)]


def test_excel_bom_file_and_missing_column(tmp_path):
    bom = tmp_path / "bom.csv"
    bom.write_bytes(
        b"\xef\xbb\xbfemployee_id,name,date,check_in,check_out,status\n"
        b"E1,Ali,2027-01-01,09:00,17:00,present\n")
    assert main([str(bom), "--out-dir", str(tmp_path)]) == 0
    assert "E1,Ali,1,0,0,100.0,8.0" in (tmp_path / "summary.csv").read_text()

    bad = tmp_path / "bad.csv"
    bad.write_text("id,name\nE1,Ali\n", encoding="utf-8")
    assert main([str(bad), "--out-dir", str(tmp_path)]) == 1
