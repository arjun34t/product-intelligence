"""Timestamp formatting for the wire.

The dashboard sorts records by comparing `created_at` as *strings*
(`b.created_at.localeCompare(a.created_at)` in dashboard-screen.tsx). That only
produces correct ordering if every timestamp is the same width and uses the same
UTC suffix, so all `created_at` values are funnelled through here.

`datetime.isoformat()` is deliberately not used: it emits `+00:00` rather than
`Z`, and drops the microsecond component entirely when it happens to be zero —
both of which break string ordering against values that have them.
"""

from datetime import datetime, timezone

#: Matches JavaScript's `new Date().toISOString()` — millisecond precision, `Z`.
_WIRE_FORMAT = "%Y-%m-%dT%H:%M:%S"


def _format(value: datetime) -> str:
    value = value.astimezone(timezone.utc)
    return f"{value.strftime(_WIRE_FORMAT)}.{value.microsecond // 1000:03d}Z"


def utc_now_iso() -> str:
    """Current UTC time in the frontend's expected wire format."""
    return _format(datetime.now(timezone.utc))


def to_wire_iso(value: str | datetime | None) -> str:
    """Normalise a timestamp from storage into the wire format.

    Postgres hands back `timestamptz` as `2026-08-12T10:00:00+00:00`, which
    sorts incorrectly against `Z`-suffixed values, so it is re-emitted rather
    than passed through.
    """
    if value is None:
        return utc_now_iso()
    if isinstance(value, datetime):
        return _format(value)

    text = value.strip()
    try:
        # fromisoformat handles the `+00:00` form; swap `Z` in for it first.
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        # Unparseable values are passed through rather than raising: a bad
        # timestamp should not take down the whole product list.
        return text
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return _format(parsed)
