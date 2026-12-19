# Running the app or a script on iOS

For the interactive app, extract the full project into a writable folder and run [mobile_app/main.py](../../mobile_app/main.py). In Pythonista use the script’s Run button. In Juno 5 open the folder containing `config.json`, select that script as the target and use the Browser tab in **Output**. Leave the script running during the session.

For the illustrated walkthrough, open the [app manual](../guide/AstroScope_Guide.pdf).

For a text report with the full repository, use [wrappers/run_report_only.py](../../wrappers/run_report_only.py). A wrapper starts one predefined task. It does not open the complete AstroScope interface.

## Why the wrapper design changed

The earliest wrappers attempted to start another Python interpreter with a subprocess. That failed in the iOS host. The wrappers now call Python modules in the current interpreter. Desktop plotting utilities can still need extra packages. The app and a text report are the simplest starting points for iOS.

## If launch fails

- Check that the project finished downloading and that `config.json`, `scope_data.json`, `catalogs` and the Python packages are present together.
- Run the chosen script from the extracted project. Opening an individual file from a ZIP preview can separate it from its data.
- After upgrading, stop the old session and start the new copy. See the [app guide](../../mobile_app/README.md) before moving saved setup and logbook files.

See [Pythonista instructions](../user-guides/README_PYTHONISTA.md) or [the wrapper guide](../user-guides/WRAPPERS_GUIDE.md).

---

[Legacy scripts](../usage/LEGACY_SCRIPTS.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/usage/IOS_COMPATIBILITY_FIX.md)
