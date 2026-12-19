# Check a report shortcut

If you want the six-tab planner, run [mobile_app/main.py](../../mobile_app/main.py) and follow [the iOS setup guide](SETUP_GUIDE.md). The [wrappers](../../wrappers/README.md) are shortcuts for running the desktop planner with preset options. They are available in the full repository. The smaller iOS ZIP contains the interactive planner.

## Compare a shortcut with the script

From the repository root, run these two commands separately in a desktop terminal.

```sh
python3 -S wrappers/run_report_only.py
python3 -S astronightplanner.py --report-only
```

Look for **NIGHT OBSERVATION REPORT** in the terminal. Check the site, telescope, evening, twilight and visibility intervals in both reports. The shortcut calls [astronightplanner.py](../../astronightplanner.py) directly and adds `--report-only`. Neither command should open a chart. The `-S` option lets you check this text-only route without loading installed site packages.

If you compare with the app, match the settings first. Desktop defaults and the last setup saved on your phone can differ. The app can also combine several objects into a mosaic and hide the individual rows.

## If you need a different check

- **No report.** Confirm the directory contains `config.json`, `catalogs/` and `wrappers/`. Run `python3 astronightplanner.py --help` to see which options the script accepts.
- **Missing plotting package.** Start with the report above. For desktop charts use the [project setup instructions](../../README.md) and run with site packages enabled.
- **Phone launch or touch controls.** Use the [app verification steps](../guide/README.md). Printing a report exercises a different interface.
