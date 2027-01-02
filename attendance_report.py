#!/usr/bin/env python3
"""Turn raw attendance CSV exports into a clean per-person summary.

Built as a small, dependency-free Python companion to GPS/HRMS attendance
systems: export attendance to CSV, run this, get a summary CSV + Markdown
report (present / late / absent / average hours) ready to share.

Input columns: employee_id,name,date,check_in,check_out,status
Header names are matched loosely, so Excel exports with a UTF-8 BOM or
human-readable headers ("Employee ID", "Check In") work too. Times are
HH:MM or HH:MM:SS (24h). Empty check_in or status=absent counts as
absent. A check_out earlier than check_in is treated as an overnight
shift ending the next day.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path


@dataclass
class Person:
    employee_id: str
    name: str
    present: int = 0
    late: int = 0
    absent: int = 0
    hours: list[float] = field(default_factory=list)

    @property
    def avg_hours(self) -> float:
        return round(sum(self.hours) / len(self.hours), 2) if self.hours else 0.0

    @property
    def attendance_pct(self) -> float:
        total = self.present + self.absent
        return round(100 * self.present / total, 1) if total else 0.0


def parse_time(value: str) -> datetime | None:
    value = (value or "").strip()
    if not value:
        return None
    for fmt in ("%H:%M:%S", "%H:%M"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unrecognised time {value!r}; expected HH:MM or HH:MM:SS")


_HEADER_ALIASES = {
    "employeeid": "employee_id",
    "emp_id": "employee_id",
    "checkin": "check_in",
    "checkout": "check_out",
}


def normalise_header(header: str) -> str:
    """Map an export header to its canonical column name.

    Excel and HRMS exports vary: a UTF-8 BOM on the first column, spaces
    or hyphens instead of underscores, and mixed case are all common.
    Without this, ``employee_id`` is never found and every row is
    silently skipped.
    """
    key = re.sub(r"[\s\-]+", "_", (header or "").strip().lstrip("\ufeff").lower())
    return _HEADER_ALIASES.get(key.replace("_", ""), key)


def normalise_row(row: dict) -> dict:
    return {normalise_header(k): v for k, v in row.items() if k is not None}


def summarise(rows: list[dict], late_after: str = "09:15") -> list[Person]:
    threshold = parse_time(late_after)
    people: dict[str, Person] = {}
    for raw_row in rows:
        row = normalise_row(raw_row)
        emp_id = (row.get("employee_id") or "").strip()
        if not emp_id:
            continue
        person = people.setdefault(
            emp_id, Person(emp_id, (row.get("name") or emp_id).strip())
        )
        status = (row.get("status") or "").strip().lower()
        check_in = parse_time(row.get("check_in", ""))
        check_out = parse_time(row.get("check_out", ""))
        if status == "absent" or check_in is None:
            person.absent += 1
            continue
        person.present += 1
        if threshold and check_in.time() > threshold.time():
            person.late += 1
        if check_out and check_out != check_in:
            if check_out < check_in:  # overnight shift, ends next day
                check_out += timedelta(days=1)
            person.hours.append((check_out - check_in).total_seconds() / 3600)
    return sorted(people.values(), key=lambda p: (-p.attendance_pct, p.name))


def write_csv(people: list[Person], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            ["employee_id", "name", "present", "late", "absent",
             "attendance_pct", "avg_hours"]
        )
        for p in people:
            writer.writerow([p.employee_id, p.name, p.present, p.late,
                             p.absent, p.attendance_pct, p.avg_hours])


def write_markdown(people: list[Person], path: Path, late_after: str) -> None:
    lines = [
        "# Attendance Summary",
        "",
        f"Late threshold: after {late_after}. Generated from raw attendance export.",
        "",
        "| Name | Present | Late | Absent | Attendance % | Avg hours |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for p in people:
        lines.append(
            f"| {p.name} | {p.present} | {p.late} | {p.absent} | "
            f"{p.attendance_pct}% | {p.avg_hours} |"
        )
    flagged = [p for p in people if p.late >= 2 or p.attendance_pct < 80]
    lines += ["", "## Needs attention", ""]
    if flagged:
        lines += [
            f"- **{p.name}** — {p.late} late day(s), {p.absent} absent, "
            f"{p.attendance_pct}% attendance"
            for p in flagged
        ]
    else:
        lines.append("- Nobody crossed the late/absence flag this period.")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Raw attendance CSV export")
    parser.add_argument("--late-after", default="09:15",
                        help="Check-ins after this HH:MM count as late")
    parser.add_argument("--out-dir", default=".",
                        help="Where to write summary.csv and report.md")
    args = parser.parse_args(argv)

    with open(args.input, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        headers = [normalise_header(h) for h in (reader.fieldnames or [])]
        rows = list(reader)
    if "employee_id" not in headers:
        found = ", ".join(h for h in (reader.fieldnames or []) if h) or "none"
        print(
            f"No employee_id column found (headers seen: {found}). "
            "Expected columns: employee_id,name,date,check_in,check_out,status",
            file=sys.stderr,
        )
        return 1
    if not rows:
        print("No rows found in input.", file=sys.stderr)
        return 1

    people = summarise(rows, args.late_after)
    if not people:
        print("No rows had an employee_id; nothing to summarise.",
              file=sys.stderr)
        return 1
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(people, out / "summary.csv")
    write_markdown(people, out / "report.md", args.late_after)
    print(f"Summarised {len(rows)} rows for {len(people)} people "
          f"-> {out / 'summary.csv'}, {out / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
