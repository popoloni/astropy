# Why an individual target may appear only in a mosaic

The multi-night planner groups suitable nearby targets and normally hides their duplicate individual entries. This keeps the list shorter and avoids suggesting the same field twice. A hidden object is still a member of its group.

## Find a group

In **Setup**, look for **Hide duplicate mosaic members**. Turn it off and apply the update to compare a group with its individual members. You can also search the target list by a member name.

From the repository root, list only the groups for a fixed night.

```sh
python3 -S astromultinightplanner.py --report-only --location milano --date 2026-12-17 --scope vespera_passenger --mount altaz --mosaic-only
```

With the supplied settings, look for M45 and NGC 1435 together. Saved balcony or exposure settings can change eligibility. Replace `--mosaic-only` with `--show-members` to include standalone entries as well. In `astronightplanner.py`, use `--mosaic --no-duplicates` to group targets and hide individual members.

## A group and a panel count describe different things

A group contains multiple catalogue objects. A large single object can also require several camera pointings. Check the estimated panels and integration in the exposure details before assigning time. See [mosaic planning](../usage/INTEGRATION_SUMMARY.md), [instrument fields](../INSTRUMENTS.md) and the [change history](../CHANGELOG.md).

---

[Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/features/RECENT_UPDATES.md)
