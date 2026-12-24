# Planning a balcony imaging session

## DWARF Mini Alt/Az in the mobile beta

[Illustrated RC4 guide](guide/AstroScope_Mini_Sync_RC4_EN.pdf) · [Manuale RC4](guide/AstroScope_Mini_Sync_RC4_IT.pdf)

In **Setup**, set the observing date to the evening of the session. **Min. visible (h)** filters total visibility. **Min. integrazione** sets the shortest useful continuous imaging block. Setup time is separate. Two 50-minute windows can pass a one-hour visibility filter while neither can hold a 90-minute block.

**Auto** uses 90 minutes at Bortle 8–9 and 60 minutes otherwise. A measured moonless SQM replaces the Bortle test, with 18.1 or lower selecting 90 minutes. A higher visibility threshold raises the automatic floor. Fixed choices of 60, 90, 120, 150, 180 or 240 minutes override the automatic floor. Single-frame duration and gain stay independent.

All seven strategies enforce the minimum on remaining integration and on the scheduled block after rounding to full minutes and exposure cycles. **Best imaging window** with **Allow multi-night integration** may schedule part of a larger goal. The other strategies require the whole remaining goal. The mobile Mini profile excludes cropped fields, mosaics and repeat targets from automatic plans.

**Max oggetti / notte** is a ceiling of one to six fields, initially six. Read **Piani sul Mini** and use **Ricalcola dopo l’ultimo piano** to allow for existing bookings and setup time. Review the refreshed selection before confirming. Fewer fields can fit when visibility, the Moon, available time or remaining exposure constrain the night.

## Before dusk

1. In **Setup** choose the location, balcony, tripod position, telescope, mount and local evening. The observing date belongs to dusk, even if the best opportunity starts after midnight. Pick the twilight level and the minimum number of visible hours.
2. In **Balcony** check the opening, camera angle and clearance. A different telescope height or a tilted equatorial base can change the opening. Refer to [Balcony setup](BALCONY.md).
3. In **Plan → Imaging** enter the duration of a single exposure and the seconds you need for a change of target. Include repositioning, settling and refocusing in that allowance. The planner also reserves one allowance at dusk. Leave extra time for any longer initialization.
4. Open **Targets**. The first launch uses **First visible**. Switch to **Best imaging** to compare scores or **Longest block** for uninterrupted time. Expand a target to see individual opportunities, the edge that ends each one, the predicted integration and any crop warning. Inspect **Charts → Altitude / time** and the camera field in **Sky** before choosing.
5. In **Plan → Tonight** compare strategies. The slots are planning suggestions. Set up the final sequence in the telescope's own controller. Check mechanical travel and overheads independently.

The visibility threshold uses the sum of clear intervals. A booking always fits in one uninterrupted interval. A target with two 40-minute windows passes a one-hour visibility threshold. It cannot complete a 60-minute integration in one such window. Select **Allow multi-night integration** for a partial booking with **Best imaging window**.

## Choosing a strategy

| Strategy | How it chooses |
| --- | --- |
| Best imaging window | Combines uninterrupted time, completion, altitude, Moon proximity, framing and your priority. May allocate a partial session. |
| Longest duration | Gives precedence to the largest total clear time. |
| Most objects | Chooses the earliest finish among eligible integrations, then advances the clock. |
| Optimal SNR | Ranks estimated SNR² accumulated per second across the scheduled grid. |
| Fewest mosaic panels | Favors fields requiring fewer pointings. |
| Balanced difficulty | Compares available time with outstanding integration, magnitude and number of panels. |
| Mosaic groups | Prefers groups sharing the same clear field and time. |

All strategies respect the selected field, accepted time, complete frames, setup time, the observation window and other bookings. They omit finished targets and objects without a magnitude or custom feature estimate. Each listed target can receive one block per plan. A schedule is a heuristic choice among many possible plans.

The six original strategies require the entire outstanding exposure and prefer objects unaffected by the Moon. When clear alternatives are eligible, these strategies exclude objects with any affected period. **Best imaging window** scores the actual Moon overlap of each candidate booking. It can therefore use a target's clear hours even if the Moon affects its later track.

## Tuning Best imaging window

The number beside a target estimates its best unconstrained opportunity on a scale from 0 to 100. It is a preference score. The scheduler first ranks targets, then tries each one in the remaining free intervals. A later choice may receive a shorter or differently timed block than its original score suggests.

| Default weight | Input |
| ---: | --- |
| 30 | Length of the uninterrupted opportunity, reaching full credit at four hours |
| 25 | Fraction of the remaining exposure completed by this block |
| 15 | Mean altitude at start, midpoint and end, divided by 90° |
| 15 | Fraction of the block outside predicted Moon interference |
| 10 | Framing preference, with full credit for a known single field, reduced credit for stitching, unknown dimensions or cropping |
| 5 | Personal priority from 1 to 5 |

Weights can total any positive number. Increase the Moon weight to protect faint broadband targets. Increase priority for a personal project. Setting one weight to zero removes its score contribution. Physical obstructions always apply.

The planner compares early, middle and late placements and alternatives touching a Moon interference boundary. It can reserve a partial integration of at least five minutes when multi-night mode is enabled. A finishing exposure can be shorter. The duration is always rounded to a complete cycle of frames across the panels.

## Understanding exposure and framing

See [Exposure time](EXPOSURE.md) for Bortle, filters, gain, calibration, the Moon, panel counts and the signal-to-noise calculation. The [instrument table](INSTRUMENTS.md) gives native and configured fields. A native crop means one centred photograph covering only part of the target. For example, a 3° × 2° target needs a crop in DWARF mini Alt/Az mode. With the Mini in EQ it can use four panels. Check the actual framing and exposure settings in the telescope app.

## Recording an existing project

Choose **Log time** on a target or scheduled block. Enter only the accepted integration actually acquired. In **Plan → Logbook** check the entry and adjust personal priority. The history is local to the selected position at that site, telescope and mount. Only entries under the chosen filter through the selected local evening count towards its plan. Old entries use Astro or broadband. Keep the same target name, field and image orientation when continuing a project. Record a mosaic against the exact group. Progress on an individual keeps it out of new automatic groups. A changed grouping represents a different photographic field.

The estimate assumes accepted time is equally distributed across all panels. For a four-panel mosaic, 40 minutes logged means 10 minutes per panel. The ledger values past time at the mean sky quality for this plan and deducts accepted light-frame seconds before rounding the remainder to whole cycles at the current exposure setting. For a target needing 3,600 seconds, 100 seconds already accepted leaves 3,500 seconds, or exactly 500 seven-second frames. A completed project stays visible and takes no further scheduling time.

All timestamps follow the selected site's time zone. Elapsed time, bookings and changeovers use UTC so a skipped or repeated local hour does not change exposure lengths. The report includes seconds and local zone labels for scheduled blocks.

## Offline verification

From the full project folder, run the focused unit tests and the live catalog matrix. Both use the standard library with system time-zone data.

```sh
python3 -S -m unittest tests.test_imaging tests.test_planning_precision
python3 -S -m tests.check_imaging_matrix
```

The matrix uses an empty temporary observation history and exercises each supported telescope and mount combination. It checks all seven schedules for changeover spacing, full cycles, remaining integration, containment in a clear interval and field clearance at 30-second samples. It cycles through the three configured Italian locations, the summer and winter examples and both Italian clock changes. These checks cover model consistency. Actual balcony dimensions and telescope behavior need field verification.
