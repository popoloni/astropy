# AstroScope documentation

## AstroScope 1.5.0 beta 1 · RC5

| Telescope | English · PDF | Italiano · PDF |
|---|---|---|
| DWARFLAB · DWARF Mini | [Mini field guide](guide/DWARF_Mini_EN.pdf) | [Manuale Mini](guide/DWARF_Mini_IT.pdf) |
| Vaonis · Vespera Passengers | [Passengers field guide](guide/Vespera_Passengers_EN.pdf) | [Manuale Passengers](guide/Vespera_Passengers_IT.pdf) |

Use these field guides instead of the earlier transfer chapters. **DWARF Mini** receives schedules directly over local Wi-Fi. **Vespera Passengers** uses an optional online draft in the owner's Singularity profile, with separate activation in the official app. The supervised iPhone test confirmed generic, linked and multi-night draft creation, not telescope execution for those drafts.

[Beta download and general guides](https://popoloni.github.io/astropy/#beta) · [Transfer workflows](night-plans/README.md) · [Technical findings (IT)](night-plans/vaonis-passengers.md)

## Stable 1.4.2

**[Read the illustrated app manual](guide/AstroScope_Guide.pdf)** · [iPhone and iPad guides](mobile-app/README.md) · [Run the scripts](user-guides/QUICK_START.md)

Start with the [AstroScope 1.4.2 iOS ZIP](https://popoloni.github.io/astropy/downloads/AstroScope-Balcony-1.4.2-iOS.zip) or [visit the website](https://popoloni.github.io/astropy/). For a first session, choose a location, balcony and tripod position in **Setup → Observatories**, select your equipment and measure the clear area in **Balcony**. A target's centre can be visible while part of the frame is already behind a wall.

## Find a task in the manual

The 62-page manual contains 59 illustrated lessons. Use the contents on page 2 or the PDF bookmarks to jump to a task.

| Pages | Task | Related guide |
| --- | --- | --- |
| 3–10 | Install, change setup, read local time and use night mode | [App setup](mobile-app/SETUP_GUIDE.md) |
| 11–16 | Sort and filter targets, inspect mosaic members and open Wikipedia | [Filtering](ADVANCED_FILTERING_GUIDE.md) |
| 17–22 | Explore the sky, fit the sensor, restore a view and play the night | [Controls](UX_IMPROVEMENTS_GUIDE.md) |
| 23–25 | Read altitude, azimuth and mosaic charts | [Chart guide](../plots/README.md) |
| 26–31 | Set Bortle, filter and gain and estimate exposure per panel | [Exposure](EXPOSURE.md) |
| 32–37 | Choose a schedule, keep a log and export a report | [Session planning](SESSION_PLANNING_GUIDE.md) |
| 38–46 | Measure the opening, exclude obstructions and save the profile | [Balcony geometry](BALCONY.md) |
| 47–52 | Register a photo using measured directions, stars or a plate solution | [Photo calibration](PHOTO.md) |
| 53–55 | Check edges, refine a profile and recover a failed update | [Troubleshooting](../mobile_app/README.md) |
| 56–57 | Add a location and check its time zone | [App setup](mobile-app/SETUP_GUIDE.md) |
| 58–59 | Add a balcony and tripod position, then choose a setup | [Balcony guide](BALCONY.md) |
| 60–61 | Export, import, duplicate and delete safely | [Data and backups](CLEANUP_README.md) |
| 62 | Understand the verification checks | [Release checks](guide/README.md) |

For a shorter walkthrough, try [the six tabs](../mobile_app/SOLUTION_DESCRIPTION.md). To run a text report on your device, see [Pythonista and Juno](user-guides/README_PYTHONISTA.md) and [the iOS launcher choices](usage/IOS_COMPATIBILITY_FIX.md).

## Use a computer

- [Quick start](user-guides/QUICK_START.md) covers the single-night, multi-night and seasonal commands. [Seasonal planning](user-guides/trajectory_analysis_quick_reference.md) explains the weekly comparison. [Find each script](usage/REORGANIZATION_SUMMARY.md) or choose a [shortcut](../wrappers/README.md).
- [Catalogues](user-guides/CATALOG_USER_GUIDE.md) explains the object list. [Mosaics](user-guides/MOSAIC_FEATURES_SUMMARY.md) explains grouping and framing.
- [Desktop charts](../plots/README.md) and [constellation charts](visualization/README.md) explain the two plotting workflows. See [chart troubleshooting](usage/TRAJECTORY_IMPROVEMENTS_SUMMARY.md) for missing labels or broken paths.
- [Project files and backups](CLEANUP_README.md) explains what to keep during an upgrade.

## Understand a prediction

| Question | Read |
| --- | --- |
| Which field will my telescope cover? | [Sensors and mount limits](INSTRUMENTS.md) and [native versus mosaic fields](usage/COMMIT_MESSAGE.md) |
| Why does a filter change the estimate? | [Gain and filter references](GAIN_FILTER_SOURCES.md) |
| How can the Moon affect a target if the balcony hides it? | [Scattered moonlight](MOON_SKY.md) |
| Why does one target get scheduled ahead of another? | [Scoring, strategies and integration history](IMAGING.md) |
| Which evening should I enter after midnight? | [Twilight settings](features/CONFIGURABLE_TWILIGHT_SYSTEM.md) |

## Maintain the project

Start with the [architecture](architecture/SYSTEM_OVERVIEW.md), [test instructions](../tests/README.md) and [verification scope](TESTING_VERIFICATION_SUMMARY.md). The [manual build guide](guide/README.md) explains how to regenerate screenshots and validate the PDF. For older project names and prototypes, see [release history](CHANGELOG.md), [documentation history](DOCUMENTATION_ORGANIZATION_SUMMARY.md) and [archived scripts](../legacy/README.md).
