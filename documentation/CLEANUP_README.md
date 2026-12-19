# Keep your data when upgrading or clearing caches

## Move to a new version

Stop the running planner and keep a copy of the old folder. Extract the new project into a separate writable folder. Open it once to check the installation, stop it again, then transfer your settings.

| File in the project root | What to keep |
| --- | --- |
| `observatory.json` | Locations added in the app, balconies, tripod positions, openings, saved observing conditions, imaging settings and integration history. Copy it before using the new installation. |
| `astroscope-display.json` | Optional. Copy this to restore your last setup, tab and display preferences. Leave it behind to start with the supplied app defaults. |
| `config.json`, `scope_data.json` and files in `catalogs/` | If you edited them, transfer your own entries while retaining new fields and model corrections. Preserve the IDs used by the saved profiles. |

Existing 1.4.1 openings and history belong to **Main balcony → Main position**. Renaming them keeps those records. Open **Setup**, select a familiar location, balcony, position, telescope and mount, then check **Balcony** and the time logged for a familiar target. Keep the backup until you have checked all the setups you use. If you have data in both installations, replacing one file with the other will discard the destination history.

For a new device, read the [iOS instructions](../mobile_app/README.md). The [iOS ZIP builder](../utilities/build_ios.py) omits both personal JSON files. It does include the sites and coordinates in your local configuration, so review them before sharing a custom build.

## Transfer one location without replacing the others

1. Open **Setup → Observatories**, select the location and choose **Export → Save JSON**. If downloads are blocked, use **Copy JSON** and save the complete text. The export contains precise coordinates and observing history. Keep it private.
2. On the receiving device, open **Observatories → Import** and select the file or paste the export. Choose **Import as new**. Matching names get a number. This creates a separate copy with all its balconies, positions, openings and observing records. Camera and display preferences remain local.
3. Choose **Use this position**. Check equipment, gain and filter in **Setup**. Tap **View updated night**, then check the opening and logbook. Keep the original until the copy is verified.

**Duplicate** is useful when trying a new arrangement. It copies openings and imaging settings but leaves previous openings, edge checks and log entries with the original. For a backup, use **Export**.

Before confirming **Delete**, check the selected name and export the location. Removing a balcony removes all its positions and their records. Removing a location removes all its balconies. The app protects Milano, Lozio, Cavriglia and configured defaults against deletion. It also keeps at least one balcony per location and one position per balcony.

## Clear generated files on a computer

Most upgrades need no cleanup. To inspect old bytecode or test caches, run the preview in the folder containing `config.json`.

```sh
python3 utilities/clean_cache.py --dry-run
```

Check the paths. Run `python3 utilities/clean_cache.py` to remove those caches. On macOS or Linux, `sh utilities/clean.sh --dry-run` and `sh utilities/clean.sh` do the same thing.

The script looks for `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.pyc` and `.pyo` inside this checkout. It skips symbolic links, virtual environments and nested Git projects. Keep user files outside the cache directories. The command leaves your observing data, plots, logs, backups, editor settings and home directory caches alone. A nonzero exit means you should review the reported errors.
