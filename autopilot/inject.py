#!/usr/bin/env python3
"""Re-inject review.js script tag into all .html files (idempotent).
Used after a RESTORE/UNDO to ensure review mode stays active on the review site."""
import glob
import re
for f in glob.glob("*.html"):
    s = open(f).read()
    if 'assets/review.js' in s:
        continue
    # insert before </head>
    s2 = s.replace('</head>', '<script src="assets/review.js" defer></script></head>', 1)
    if s2 != s:
        open(f, "w").write(s2)
        print("injected:", f)
