# DWARF Mini · Schedule a night with AstroScope

**AstroScope Balcony Edition 1.5.0 beta 1 · Mini Sync RC4 · iPhone and iPad**

Use **Mini Sync · RC4** to plan offline and add a schedule to the DWARF Mini over Wi-Fi. One schedule can contain several targets. **Invia al Mini** (Send to Mini) authorizes automatic capture, not just a local save.

**Already tapped Invia al Mini but lost the confirmation?** Do not tap it again. Reconnect to the same Mini, open the same AstroScope installation and choose **Verifica ultimo invio** (Verify last transfer). See section 8.

[Italiano](DWARF_Mini_IT.md) · [Illustrated RC4 examples](AstroScope_Mini_Sync_RC4_EN.pdf) · [iOS setup](../../mobile_app/README.md)

## 1. Sending a plan to the Mini

![AstroScope sends directly to the DWARF Mini over Wi-Fi within 12 hours of the first field. DWARFLAB reads the same queue and can sync an edited schedule back to the Mini.](DWARF_Mini_EN.svg)

**When to send.** Plan as far ahead as you like. If the first selected field starts at **04:53 on the 25th**, you can send from **16:53 on the 24th** until just before 04:53. After **Invia al Mini**, no separate start in DWARFLAB is needed. The Mini can start automatically.

### Need to change a pending schedule?

1. Connect DWARFLAB to the same Mini. Open **Schedule Shooting → This Device** and check the date and fields. Stop here if you only want to inspect the schedule.
2. If available, **Edit Schedule → Continue Editing** cancels the previous sync. Make your changes, save and tap **Sync** again. Saving alone does not reschedule the Mini.
3. Wait for **Sync Complete** and check for **To Be Commenced**. Read **Piani sul Mini** again in AstroScope. Do not send the original version again.

## 2. Start the beta and check your observing position

Extract the entire integrated beta ZIP into a writable folder. If you use iCloud, wait for every file to download. No package installation or standalone RC4 script is needed. Resolve any uncertain transfer in the original installation before changing folders or versions.

| iOS host | How to start |
|---|---|
| Pythonista 3.4 | Copy the folder into Pythonista’s files. Open [main.py](../../mobile_app/main.py) inside `mobile_app` and tap Run. |
| Juno 5 | Open the folder containing `config.json` as a project. Set `mobile_app/main.py` as the script target, then use **Run → Output → Browser**. |

1. Leave the script running. If **Setup** is out of sight, tap the active tab to return to the top.
2. In **Setup → Observatories**, choose the location, balcony and tripod position. Check the site coordinates and time zone, then tap **Use this position**.
3. Choose **Telescope → Dwarf Mini** and **Mount → Alt/Az**. Set **Evening date** to the evening of the session, even for a first exposure after midnight. Choose **Twilight** and tap **View updated night**.
4. In **Balcony → Opening**, check the opening from the imaging lens and save with **Apply & replan**. The example limits do not describe your balcony. [How to measure the opening](../BALCONY.md).

RC4 transfer is experimental and supports only the Mini in Alt/Az, with one native field per target. Use DWARFLAB for EQ, mosaics or crops. The separate **Passenger V2.6** module in this beta creates drafts in a Singularity profile. Neither a Vaonis account nor the Passenger lead-time setting is needed for the Mini.

## 3. Set the camera, useful exposure time and nightly limit

In **Setup**, select the actual filter and enter the gain. You can plan with a blank value, but **sending requires manual gain**. Tap **View updated night**. In **Plan → Imaging**, enter the times in seconds, then tap **Save and recalculate**.

| Setting | Values for sending to the Mini in Alt/Az |
|---|---|
| Filter | Astro or Duo-Band HO |
| Gain | 40 to 240 in steps of 10. These are DWARFLAB dial values, not dB. |
| Frame (seconds) | 1 · 1.3 · 1.6 · 2 · 2.5 · 3.2 · 4 · 5 · 6 · 8 · 10 · 13 · 15 |
| Setup (seconds) | Allow for slewing, settling and refocusing. For example, 120 s. |

A 10 s frame, gain 60 and Astro filter are an example for checking the controls, not universal settings. The planner already reserves setup time before the first block and between blocks. Do not subtract it again.

- **Min. visible (h)** filters by total visibility. Two 50-minute windows pass a one-hour filter, but neither gives you 90 continuous minutes.
- **Min. integrazione → Auto** sets a minimum of 90 minutes at Bortle 8–9 and 60 elsewhere. A **Moonless SQM** measurement takes precedence: 18.1 or lower gives 90 minutes. A higher **Min. visible** raises the automatic minimum, rounded up to the next whole minute when necessary.
- **Min. integrazione** (minimum integration) can instead be fixed at 60, 90, 120, 150, 180 or 240 minutes. This replaces Auto, not the visibility filter. Both the estimated time still needed and a single continuous block must reach this minimum, excluding setup.
- **Max oggetti / notte** (maximum targets per night) ranges from 1 to 6 and starts at 6. It is a ceiling, not a quota.

## 4. Read the queue before adding fields

Open **Plan → Tonight → Mini Sync · RC4**. Planning is local. To read or program the Mini, connect the iPhone or iPad to the telescope’s Wi-Fi or the same local network. Allow Pythonista or Juno to access your local network.

1. Check the Mini’s IPv4 address. The beta suggests `192.168.88.1`; your home network may assign a different address. Enter only the address, without a prefix or port.
2. Tap **Piani sul Mini** (Plans on the Mini). This does not change the queue. Check names, status, synchronization and dates in the indicated time zone. Compare with **Schedule Shooting** in DWARFLAB.
3. If there is a plan for this night, tap **Ricalcola dopo l’ultimo piano** (Recalculate after the last plan) when available. AstroScope starts after the latest end time, reserves setup time and tries to avoid recognized targets. Check for duplicates with different names.
4. A new calculation selects all proposed fields. **Tutta la notte** (Whole night) restores the full local calculation without deleting anything on the Mini. Read the queue again after restarting or changing it.

The limit counts fields, not plan names. It includes waiting, running and completed fields for the same night, from one local noon to the next. With two fields already booked and a limit of five, you can add at most three. Recalculation may be unavailable if there is no plan for that night, the cap has been reached or too little time remains.

**Empty queue and no reference plan?** To authorize a transfer, RC4 must recognize an existing plan synchronized to this Mini through DWARFLAB. A completed plan can qualify. A phone-only draft cannot. If there is no suitable reference, use DWARFLAB for the first real schedule. Do not synchronize a dummy plan as a connection test.

## 5. Choose targets and check the date across midnight

In **Plan → Tonight**, choose a **Scheduling strategy**. For long projects, **Best imaging window** with **Allow multi-night integration** enabled in Setup can schedule part of the remaining exposure. That part must still meet the continuous minimum. The other strategies require the entire estimated remainder to fit. The “parziale” percentage estimates progress, not the number of images taken.

**Simulated example · Milan, 24–25 December 2026, CET.** On [page 4 of the illustrated chapter](AstroScope_Mini_Sync_RC4_EN.pdf#page=4), NGC 1746 is already scheduled until 19:51 on the 24th. With 120 s of setup time, M78 can start at 19:53. Tap **Nessuno** (None), then select M78 and M67. The last block ends at 02:20 on the **25th**. The evening date stays on the **24th**.

- **Tutti** (All) selects every proposed field. Clearing a checkbox does not move the remaining blocks. Check every selection again after recalculation.
- Inspect the start and end of each block in **Sky** and **Charts**. Mini slots use whole-minute boundaries inside the clear window and contain complete exposures. Keep the gaps needed for setup.
- If a block has already started, deselect it and check the remaining times. The Mini does not use the Passenger lead-time selector. The first new block must still be in the future.

## 6. Review the plan without sending it

Tap **Review plan**. Under **MINI SYNC · anteprima ai minuti interi** (whole-minute preview), check the night, time zone, site, mount, filter, frame length, gain, duration and dates for each field. **Invio dalle** is the earliest time you can send, not the start of capture. Scroll down to the original calculation to check coordinates.

| Control | Result |
|---|---|
| Copy sheet | Copies the text. If automatic copying fails, choose Copy on the selected text. |
| Save draft | Saves your selection as a local JSON file in the project’s `Exports/` folder. |
| Open saved → Read draft | Opens a saved draft. It restores checkboxes only if the draft matches the current calculation and strategy. Otherwise it is read-only. |

None of these controls programs the Mini. You do not need to save a draft before sending. The JSON is for AstroScope; it is not a file to open in DWARFLAB. Repeat **Review plan** after any change or after reopening a draft.

**If you prefer DWARFLAB**, use the sheet to recreate the plan in **Schedule Shooting**. Check times, right ascension in hours and the sign of declination. Save and synchronize in the official app only when you intend to schedule the capture. Do not send the same plan from AstroScope as well. [Official-app workflow in Italian](../night-plans/importazione-ios-telescopi.md#mini).

## 7. Check the device and confirm once

**For a test without programming the Mini, stop after Check device.** This reads status and the queue. It does not set the clock or establish whether the mount has room to move.

1. Tap **Check device** after **Review plan**, within 12 hours before the first selected field. For a start at 04:53 on 25 December, the window opens at 16:53 on the 24th. Leave time before the scheduled start.
2. Match the displayed Mini to the physical telescope. Check the clock, site, night, times, power, storage, calibration and room for movement. Check that the Mini is not already capturing and locate the control for stopping an active capture in DWARFLAB.
3. If there is a conflict, consider the entire interval from the first to the last selected field, including gaps. RC4 does not replace existing schedules. If the queue changes, read **Piani sul Mini** again and recalculate.
4. Only when **Pronto per la conferma** (Ready to confirm) appears, tick the consent box and tap **Invia al Mini** once before the roughly three-minute countdown ends. If it expires or you switch apps before confirming, repeat the check. Expiry sends nothing.

The new schedule includes your site coordinates and target pointings. Fields may appear as **Manual** in DWARFLAB. Compare coordinates and times, not just names. Keep AstroScope open and the connection stable until readback finishes. Stay with the Mini throughout the test: closing AstroScope does not cancel a schedule the telescope has already received.

## 8. Check the result and recover an interrupted transfer

| Message | What to do |
|---|---|
| VERIFICATO SUL MINI | AstroScope read the saved plan and fields back from the device. Check whether it is waiting, capturing or completed. Do not resend. |
| ESITO INCERTO or no reply after sending | The plan may already be on the Mini. Do not send again. Follow the recovery steps below. |
| RIFIUTATO or Invio non eseguito | The request was refused or not sent. Read the reason, check the queue in DWARFLAB and correct the problem before a new preview. |
| Nessun blocco compatibile | No block fits. Check the opening, continuous window, remaining exposure in Logbook, minimum and places left. For a long project, try Best imaging window with multi-night integration. |

**Recovery.** Reconnect to the same Mini. If necessary, restart the script from the original folder. Under **Plan → Tonight → Mini Sync · RC4**, check the IPv4 address and tap **Verifica ultimo invio**. You do not need to reconstruct the selection. This compares the device with the latest local receipt without creating another schedule. Keep `.night-transfer/latest.json` in the project folder. An uncertain transfer can block new ones until its scheduled end. Do not bypass this by changing installations.

If the receipt is missing or the result remains uncertain, check **Piani sul Mini** and **Schedule Shooting → This Device** in DWARFLAB. Verify the name, field count, times and date beside 00:00. To withdraw a waiting schedule, use **Unsync** in DWARFLAB and check the result. It is not the stop control for a running capture.

**After the session.** Reading back the schedule does not verify the images. Check each target in DWARFLAB. In **Plan → Logbook**, choose the target and local evening, verify the position, mount and filter, enter only usable minutes in **Add minutes** and tap **Save and replan**.

## 9. FAQ · Troubleshooting the Mini

### The Mini is not responding. Where do I start?

Join the Mini’s Wi-Fi or the same local network. Allow local network access for Pythonista or Juno. Check the IPv4 address: `192.168.88.1` is a suggestion, not the address on every network. Try **Piani sul Mini** without sending.

### I can read the queue. Why can’t I send?

Check **Invio dalle**: the window opens 12 hours before the first selected field. You also need Alt/Az, manual gain and a recognizable schedule synced to this Mini, even a completed one. If none exists, schedule your first real night in DWARFLAB.

### The queue changed or there is a conflict. What next?

Read **Piani sul Mini** again and use **Ricalcola dopo l’ultimo piano**. Gaps between selected fields count when checking conflicts. With a limit of six and two fields already booked, you can add at most four.

### Did confirmation expire or did the transfer fail?

If you have not tapped **Invia al Mini**, repeat **Check device**. If you have, do not resend. Reconnect to the same Mini and use **Verifica ultimo invio** in the original installation. If still uncertain, compare with **This Device** in DWARFLAB.

### I see “Pending Sync” after editing. Is the change active?

The edit has not synced. Check times and the queue, then complete **Sync** in DWARFLAB. Read **Piani sul Mini** again. **Verifica ultimo invio** checks AstroScope’s original receipt, not your later edits.

### Is “Manual” or a new date after midnight an error?

Compare coordinates, times and field count, not just names. The evening of the 24th includes 00:00 on the 25th. If the actual date is wrong, correct it in DWARFLAB before the scheduled start.
