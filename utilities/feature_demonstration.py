#!/usr/bin/env python3
"""Compare planner modes without launching subprocesses or requiring plots."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import astronightplanner
from models import SchedulingStrategy


def main():
    """Run a repeatable example and read counts directly from the night plans."""
    options = ['--report-only', '--location', 'milano', '--scope', 'vespera_passenger',
               '--date', '2026-12-17']
    print("Milano · Vespera Passenger · 17 Dec 2026")
    print("Multi-night rows allow partial integrations during this same night.")
    for label, multi, flags, strategy in (
        ('Single night', False, [], SchedulingStrategy.BEST_IMAGING_WINDOW),
        ('Multi-night with members', True, ['--mosaic'], SchedulingStrategy.BEST_IMAGING_WINDOW),
        ('Multi-night without duplicates', True, ['--mosaic', '--no-duplicates'],
         SchedulingStrategy.BEST_IMAGING_WINDOW),
        ('Multi-night groups only', True, ['--mosaic-only'], SchedulingStrategy.MOSAIC_GROUPS),
    ):
        with redirect_stdout(StringIO()):
            plan = astronightplanner.main(
                [*options, *flags, '--schedule', strategy.value], multi_night=multi)
        print(f"\n{label}")
        print(f"  {len(plan.targets)} targets including {len(plan.groups)} mosaic groups")
        blocks = len(plan.schedules[strategy])
        unit = 'block' if blocks == 1 else 'blocks'
        print(f"  {len(plan.schedules)} strategies · {strategy.value} scheduled {blocks} {unit}")


if __name__ == "__main__":
    main()
