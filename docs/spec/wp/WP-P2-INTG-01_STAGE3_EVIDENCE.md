# WP-P2-INTG-01 Stage 3 evidence

Local `python3 -m pytest -q` → **268 passed**. ICS import unfolds folded lines, honors TZID and DURATION, keeps date-only dues on the local day, expands weekly, monthly, and yearly RRULE occurrences, removes cancelled and excluded occurrences, and matches Canvas assignments by exact id without overwriting a precise Canvas due time.

Canvas cookie/QR routes were not modified. ICS import uses pasted feed bodies; live fetch is disabled. Syllabus extract stays draft until approve. Grade forecast refuses empty scores.

CI not claimed. Merge waits on earlier packages.
