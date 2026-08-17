"""Confidence thresholds.

These mirror `src/shared/lib/confidence.ts`, which the UI uses to colour badges
and to decide which rows are eligible for bulk approval. Keeping the backend on
the same numbers means a record the backend calls high-confidence is also the
one the dashboard offers to bulk-approve.

If these change, change them there too.
"""

#: At or above this, a value is treated as trustworthy (green badge, bulk
#: approvable, needs_review = False).
CONFIDENCE_HIGH = 0.85

#: Below this, a value is treated as weak evidence (red badge).
CONFIDENCE_LOW = 0.6
