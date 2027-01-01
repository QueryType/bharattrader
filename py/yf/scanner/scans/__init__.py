"""Registry of all scans, in the order they appear on the site.

Any other module in this folder that defines SCANS is picked up too, so a scan can be added locally
without being part of this repo.
"""
import pkgutil
from importlib import import_module

from . import bases, breakouts, rs, trend, volume

_KNOWN = {"base", "bases", "breakouts", "rs", "trend", "volume"}
_LOCAL = [s for m in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name) if m.name not in _KNOWN
          for s in getattr(import_module(f"{__name__}.{m.name}"), "SCANS", [])]

SCANS = breakouts.SCANS + bases.SCANS + _LOCAL + trend.SCANS + volume.SCANS + rs.SCANS
BY_ID = {s.id: s for s in SCANS}
