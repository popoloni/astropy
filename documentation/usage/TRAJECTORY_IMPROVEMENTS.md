# Reading a night chart

A night chart combines **where** a target moves, **how high** it gets and **when** you have time to photograph it. In [AstroScope](../guide/AstroScope_Guide.pdf), select a target and open **Charts**. On a desktop, use the example below from the repository root with Matplotlib installed.

```sh
python3 astromultinightplanner.py --location milano --date 2026-12-17 --scope vespera_passenger --mount altaz --quarters
```

Omit `--quarters` for one whole-night trajectory. The `--quarters` option splits the sky tracks into four equal parts of elapsed time. The altitude and schedule panels still cover the whole night. Use `--report-only` when you want text output alone.

## Read the desktop figure

1. **Find a target.** The name and time bar share a colour with its curves. Scheduled targets appear first, followed by the remaining targets in score order. Use **Next** and **Previous** to browse up to eight targets per page.
2. **Follow its track.** The shaded opening shows the raw limits before camera clearance. The bright parts of the trajectory represent usable intervals. An outline illustrates the imaging field during the pass. A faint segment may put a corner beyond a wall or the ceiling.
3. **Choose an altitude.** The altitude plot follows the local clock. The dashed curve shows the Moon. A target’s highest point may fall outside the clear interval.
4. **Read the booking.** A faint bar marks available time. A solid bar marks the scheduled slot. A thin gold line marks a Moon proximity warning. Check [moonlight](../MOON_SKY.md) before interpreting this as a change in exposure time.

## A clock change during the night

Horizontal distances represent elapsed time. In autumn, a repeated local hour is labelled with its time zone. In spring, the clock skips an hour. Use the report for the exact start and end of a short slot.

See also [balcony clearance](../BALCONY.md), [crowded tracks](LABEL_POSITIONING_IMPROVEMENTS.md) and [the plotting overview](../../plots/README.md).

---

[Legacy scripts](../usage/LEGACY_SCRIPTS.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/usage/TRAJECTORY_IMPROVEMENTS.md)
