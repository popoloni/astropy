# AstroScope release history

## AstroScope 1.5.0 beta 1 · RC5 · 24 December 2026

[iOS package and SHA-256](https://popoloni.github.io/astropy/#beta) · [Illustrated field guides in English and Italian](guide/README.md) · [Transfer workflows](night-plans/README.md)

- Added the Vespera Passengers V2.6 workflow to the beta alongside Mini Sync RC4. The owner verified creation and visibility of all three Singularity drafts on iPhone: generic (A), instrument and filter linked (B), and linked with new multi-night captures (C). Starting a plan remains a separate action in Singularity.
- Applied the integration minimum, nightly limit and evening window before scheduling Passenger fields. Targets and Sky keep showing viewable groups even when they cannot be scheduled.
- Added profile readback, sync diagnostics and a separate, optional cleanup with selection, backup and confirmation. A successful server readback does not establish that a specific phone has synced. Cleanup was useful in one field test, not a required setup step.
- Kept direct DWARF Mini Alt/Az scheduling separate from the Vaonis profile. The iOS ZIP contains the four new field guides and needs no desktop packages.

## AstroScope 1.5.0 beta 1 · Mini Sync RC4 · 24 December 2026

- Integrated the tested standalone Mini Sync RC4 into the mobile app and its normal entry point.
- All seven Mini Alt/Az strategies apply a continuous imaging minimum and a nightly cap. Saved choices, visible windows, setup time, full-minute exposure cycles and existing bookings are included.
- Inspect the local queue, recalculate after the last booking and verify local night dates across midnight. A one-use confirmation is valid for three minutes. A separate readback can recover an uncertain result without another write.
- Added [illustrated English](guide/AstroScope_Mini_Sync_RC4_EN.pdf) and [Italian](guide/AstroScope_Mini_Sync_RC4_IT.pdf) chapters and offline tests with simulated Mini responses.

## AstroScope Balcony 1.4.2

[AstroScope 1.4.2 iOS ZIP](https://popoloni.github.io/astropy/downloads/AstroScope-Balcony-1.4.2-iOS.zip) · [Website](https://popoloni.github.io/astropy/) · [Illustrated manual](guide/AstroScope_Guide.pdf)

- **Setup → Observatories** manages locations, balconies and tripod positions. Use device coordinates or enter them manually, then check the time zone suggested by the offline map.
- Each tripod position saves separate [openings](BALCONY.md), imaging settings and history for each telescope and mount. Upgrades retain the original records at **Main balcony → Main position**.
- **Duplicate** starts a new setup without double-counting observations. **Export** and **Import as new** transfer a whole location, including its history. [Back up](CLEANUP_README.md) before deleting. Milano, Lozio, Cavriglia and configured defaults are protected.
- The [three desktop planners](user-guides/QUICK_START.md) accept `--list-observatories` and `--position`. The [release checks](guide/README.md) cover protected locations, separate histories, imports, simulated GPS and time-zone selection. Manual pages 56–61 illustrate the new controls.

## Main branch review · 19 December 2026

The review covered **1.4.1**. Existing users can keep their [observing history and preferences](CLEANUP_README.md).

- The [illustrated app manual](guide/AstroScope_Guide.pdf) is included in the repository and portable package. The [documentation index](README.md) lists the manual pages for each task.
- The [seasonal planner](user-guides/trajectory_analysis_quick_reference.md) now checks the same site, camera, opening and catalogue as the night planner. It selects Thursdays by calendar date, including week 53 where applicable. Moon illumination, clear intervals and mosaic counts come from the selected evening. Text output runs without plotting packages.
- The [command shortcuts](../wrappers/README.md) pass along the requested evening and setup. Telescope and mosaic utilities explain incompatible options. The [constellation guide](visualization/README.md) shows how to export maps from the current catalogue.
- The [cleanup utility](CLEANUP_README.md) supports a preview and limits removal to generated caches within the checkout.
- [Tests](../tests/README.md) run from the project root without launching retired interfaces. They compare the planners and app across three twilight choices and check the packaged manual and documentation links.

## AstroScope Balcony 1.4.1

The [consolidated source](https://github.com/popoloni/astropy/commit/15e7fe2d21896a1e5d332936d7b92191c4af769a) contains the Pythonista and Juno interface, desktop planners and shared calculation code. Reports omit site coordinates. The local server serves the bundled interface scripts by name.

- A fresh app opens **Sky** for Milano with Vespera Passenger in Alt/Az. **First visible** is the initial target order. Saved settings take priority on later launches.
- Select an object in **Targets** or **Sky**, inspect the frame, return with **Restore** or **Default**, or explore the full sky. **Full screen** expands the map within the host. **Night** switches the app to red.
- Use [Balcony](BALCONY.md) or [Photo fit](PHOTO.md) to define the opening for each setup. Review [imaging estimates](EXPOSURE.md), exposure history and the [night's schedule](SESSION_PLANNING_GUIDE.md).

## Earlier desktop releases

The 2024–2025 work introduced catalogue filters, visibility plots, mosaic groups, scheduling choices and configurable twilight. Some early releases used a different desktop version sequence. The [original changelog](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/CHANGELOG.md) preserves those records. For working commands use the [current quick start](user-guides/QUICK_START.md) or [look up an old script name](usage/LEGACY_SCRIPTS.md).
