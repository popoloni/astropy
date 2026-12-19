# The older Kivy prototype

**For iPhone or iPad, run [main.py](main.py).** The current AstroScope planner runs in Pythonista 3.4 or Juno 5 using a local browser view. No Kivy installation is needed. See [the quick start](README.md) and [illustrated app manual (PDF)](../documentation/guide/AstroScope_Guide.pdf).

## Which file did I open?

| File | What it does |
| --- | --- |
| [main.py](main.py) | Starts the current planner and reloads the correct project files on repeated runs. Use this file in shortcuts. |
| [kivy_main.py](kivy_main.py) | Starts the earlier graphical prototype in a desktop environment with Kivy. |
| [astroscope_mobile.py](astroscope_mobile.py) and [main_fixed.py](main_fixed.py) | Older entry points. When run directly without Kivy installed, they delegate to the local browser planner. With Kivy installed they follow their prototype paths. |

If you see **Targets**, **Sky**, **Charts**, **Plan**, **Balcony** and **Report**, you have the current planner. If you see a Kivy import error, check the script target first.

## Move your observing setup

Keep the old project as a backup. Recreate your site, telescope and frame settings in the new planner. The prototype's `astroscope_settings.json` has a different format. Keep its original name and use it as a reference. If you already have `observatory.json` from the browser planner, follow the [upgrade instructions](EVOLUTION_PLAN.md).

## For maintainers of the prototype

The full repository retains the [Kivy dependency list](requirements-kivy.txt), widgets, screens and utilities for desktop experiments. They are outside the [portable iOS package](../documentation/MOBILE_APP_DEPLOYMENT_GUIDE.md). Use a separate desktop environment with a display if you need to inspect that interface. Its historical features and settings can differ from the current planner.

To check the older utilities without starting a graphical session, run the following from the repository root.

```sh
python3 -S -m unittest tests.test_ux_features tests.test_ux_integration
```

These tests exercise helper behaviour with simulated dependencies. Use the [mobile verification guide](../documentation/guide/README.md) for the current interface and on-device checks.
