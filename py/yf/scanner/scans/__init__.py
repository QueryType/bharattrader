"""Registry of all scans, in the order they appear on the site."""
from . import bases, breakouts, rs, trend, volume

SCANS = breakouts.SCANS + bases.SCANS + trend.SCANS + volume.SCANS + rs.SCANS
BY_ID = {s.id: s for s in SCANS}
