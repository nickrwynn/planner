# WP-P2-INTG-01 Stage 3 evidence

Local `python3 -m pytest -q` → **206 passed**. INTG tests: 5 passed. ICS import unfolds folded lines, honors TZID and DURATION, keeps date-only dues on the local day, expands weekly RRULE occurrences, and skips duplicate UIDs in the same feed.

Canvas cookie/QR routes were not modified. ICS import uses pasted feed bodies; live fetch is disabled. Syllabus extract stays draft until approve. Grade forecast refuses empty scores.

CI not claimed. Merge waits on earlier packages.
