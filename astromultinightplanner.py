#!/usr/bin/env python3
"""Multi-night imaging candidates and mosaics for one dusk-to-dawn session.

Run without options for the current/next night or supply --date YYYY-MM-DD.
All regular planner options, including --report-only, are forwarded.
"""
import sys


def main(argv=None):
    import astronightplanner
    arguments = sys.argv[1:] if argv is None else argv
    return astronightplanner.main(
        ['--mosaic', '--no-duplicates', *arguments], multi_night=True)


if __name__ == '__main__':
    main()
