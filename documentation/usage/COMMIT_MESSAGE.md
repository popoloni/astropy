# Why the Vespera mosaic field differs from a single image

The first mosaic update added an instrument-specific planning field. Older examples used sizes that belonged to a different camera or acquisition mode. AstroScope now reads the profiles in the project’s [scope_data.json](../../scope_data.json).

## Check the selected instrument

| Setup | Native imaging field | Mosaic planning preset |
| --- | --- | --- |
| Vespera Passenger, Alt/Az | 2.40° × 1.80° | 4.16° × 4.16° square composition |
| Dwarf Mini, Alt/Az | 2.135° × 1.201° | Automatic groups disabled |
| Dwarf Mini, EQ | 2.135° × 1.201° | 3.844° × 2.162° |

The native field describes one image. A mosaic spans several pointings. The preset represents a possible composition, and the planner estimates the panels needed for an individual target. On the Dwarf Mini, the wide finder has a different field from the telephoto imaging camera.

Check the selected field, framing and overlap in the telescope’s own app before starting a long session. Real stacking, rotation and edge cropping can reduce usable coverage.

See [instrument measurements and sources](../INSTRUMENTS.md) and [how groups are selected](INTEGRATION_SUMMARY.md).

---

[Legacy scripts](../usage/LEGACY_SCRIPTS.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/usage/COMMIT_MESSAGE.md)
