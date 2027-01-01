# Changelog

All notable changes to Attendance Report Automator are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] — Unreleased

First public release, covering the initial tool and the overnight-shift fix
merged in PR #1.

### Added

- Convert a raw attendance CSV export (`employee_id`, `name`, `date`,
  `check_in`, `check_out`, `status`) into a per-person summary: present,
  late and absent counts, attendance percentage, and average hours.
- A short "needs attention" list flagging late/absence patterns.
- `summary.csv` output for Excel/Sheets and `report.md` output ready to share.
- `--late-after` option to set the late threshold (for example `09:15`).
- Synthetic sample data in `sample/` and a test suite in `tests/`.
- Python 3.10+ standard library only — no dependencies to install.

### Fixed

- Overnight shifts are now counted correctly: a `check_out` earlier than
  `check_in` (for example `22:00` → `06:00`) is treated as ending the next
  day instead of counting as 0 hours (PR #1, merge commit `abea543`).
- Times in `HH:MM:SS` format are accepted alongside `HH:MM`, instead of
  failing to parse (PR #1).
