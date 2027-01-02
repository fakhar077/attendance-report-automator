# Attendance Report Automator

A small Python tool that turns a raw attendance CSV export — the kind a
GPS attendance / HRMS system produces — into a clean per-person summary:
present, late, absent, attendance %, and average hours, plus a short
"needs attention" list.

No dependencies. Python 3.10+ standard library only.

## Run it

```bash
python3 attendance_report.py sample/attendance.csv --late-after 09:15 --out-dir sample
```

This writes `summary.csv` (for Excel/Sheets) and `report.md` (ready to share).

## Input format

```csv
employee_id,name,date,check_in,check_out,status
E001,Ali Raza,2026-12-21,09:02,17:10,present
E002,Sara Khan,2026-12-23,,,absent
```

Header names are matched loosely, so Excel exports with a UTF-8 BOM or
human-readable headers (`Employee ID`, `Check In`) work too; a file with
no `employee_id` column fails with a clear error instead of an empty
report. Times are 24h `HH:MM` or `HH:MM:SS`. An empty `check_in` or
`status=absent` counts as absent. Overnight shifts are supported: a
`check_out` earlier than `check_in` (e.g. `22:00` → `06:00`) is treated
as ending the next day.

## Why

Manual attendance reports eat admin time every week. This is the reporting
layer I pair with GPS-based attendance systems: capture automatically,
summarise automatically, flag late/absence patterns early.

## Tests

```bash
python3 -m pytest tests/ -q
```
