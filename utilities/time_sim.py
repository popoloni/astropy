"""Simulation helpers shared by command-line planners."""
from datetime import datetime, time
from astronomy.time_utils import localize

SIMULATED_DATETIME = None


def get_simulated_datetime(simulation_time_str, timezone=None, day=None):
    """Interpret a clock reading on the site's date, independent of the host."""
    if not simulation_time_str:
        return None
    clock = time.fromisoformat(simulation_time_str)
    if clock.tzinfo is not None:
        raise ValueError("Provide a local clock time without a UTC offset")
    wall = datetime.combine(day or datetime.now(timezone).date(), clock)
    return localize(wall, timezone) if timezone is not None else wall


def get_current_datetime(timezone=None):
    """Get current datetime, using simulated time if set, otherwise actual time."""
    if SIMULATED_DATETIME is not None:
        if timezone is None:
            return SIMULATED_DATETIME
        return SIMULATED_DATETIME.astimezone(timezone)
    return datetime.now(timezone)
