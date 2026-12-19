# Using AstroScope on a small screen

The [app manual](guide/AstroScope_Guide.pdf) illustrates the controls. Open [mobile_app/main.py](../mobile_app/main.py) to use the current interface.

| I want to… | What to do |
| --- | --- |
| Find Setup after scrolling | Tap the active tab. The six tabs stay above the scrolling content. |
| Keep the time scale in view | In **Targets**, read the ruler below the tabs as you scroll. Times refer to the observing site. |
| Follow one target | Expand its row, then choose **Sky**. You can also tap its name or ring on the map. Use the picker to separate overlapping markers. |
| Inspect a field | Drag to pan, pinch or use **+** and **−** to zoom. **Lock** keeps the target centred. **Fit FOV** frames the sensor. |
| Undo a zoom | Use **Restore** to return from a fitted field, **Default** for the standard view or **All sky** for the full dome. Choose the empty target option for an unselected sky. |
| Expand the map | Choose **Full screen**, then **Exit** to return. Juno and Pythonista control the area around the planner. |
| Read an exact position | Under **Charts**, select a target and open **Time, altitude and azimuth**. |
| Protect night vision | Tap **Night** at the top. **Colour** restores the original palette. External articles, file pickers and system controls can be bright. |

## If the screen looks wrong

- **Yesterday's evening appears.** After midnight, the active session is usually labelled by the previous evening. Use **Setup → Auto** to release a fixed date.
- **The view is different after changing telescope.** Check the mount and the camera field. Balcony measurements are separate for each tripod position, telescope and mount. Choose the correct location, balcony and position in **Setup → Observatories**.
- **A link does nothing.** Leave map full screen first. In Pythonista, hold the Wikipedia link and copy it to Safari if automatic opening fails.
- **An update failed.** Keep the host running and retry the refresh. If a save was interrupted, check the log or profile before repeating it. See [launch and recovery](../mobile_app/README.md).

The older [Kivy prototype](../mobile_app/KIVY_README.md) uses different controls.
