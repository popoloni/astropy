# Vespera Passengers · iOS field guide

AstroScope Balcony Edition 1.5.0 beta 1 · Passenger V2.6 · Mini Sync RC4

**To import a night, find it in Plan My Night and check its blocks. Stop before Start plan.** Activation is a separate step. It can erase previous results and cause the telescope to move automatically at the scheduled time.

## 1. From draft to Vespera

![AstroScope creates a draft in your remote Vaonis profile. Singularity syncs it over the internet. Only Start plan sends it to Vespera over the telescope’s Wi-Fi and activates it.](Vespera_Passengers_EN.svg)

**To import, stop at step 3.** Use the same account and stay online until the draft appears in **Plan My Night**. No need to open the Vaonis website or upload a file manually. The telescope can stay off.

**To observe, proceed to step 4 only in the field.** Save any results you want to keep first. If prompted, **Delete and start** can erase the previous results. **Standby** means the plan is already scheduled, not that another step is needed.

## 2. Choose where to save the plan

- **In AstroScope only, even offline.** Use **Review plan** to read the night sheet and **Save draft** to save a local draft in `Exports/`. Use **Open saved → Read draft** to view it again. The selection is restored only if it matches the current calculation. Singularity cannot import this file.
- **In your Vaonis profile, over the internet.** **Bozza in Singularity** creates a new plan. AstroScope reads it back from the server; you then check that it appears in the app. The telescope can stay off.
- **On the Passengers, through Singularity.** When ready to observe, connect the app to the instrument and activate the plan. Mini Sync RC4 transfer controls are for the DWARF Mini, not the Passengers.

In the iPhone test, all three drafts described here, A, B and C, were created and appeared in Singularity after the library was cleaned up. This does not establish what caused the earlier problem, make cleanup a prerequisite or demonstrate that the telescope executed those plans.

The instructions retain the Italian button names you will see in the beta.

## 3. Prepare your night in AstroScope

1. Close the previous session. Extract the integrated beta into a separate writable folder and keep the project together. In **Pythonista 3.4**, run [main.py](../../mobile_app/main.py). In **Juno 5**, open the project folder, select the same script and use **Run → Output → Browser**. Leave the script running.
2. In **Setup → Observatories**, choose the site, balcony and tripod position. Tap **Use this position**. Check the [visible opening](../BALCONY.md), time zone and obstructions along the entire path. Select **Vespera Passenger** and **Alt/Az**.
3. Set **Evening date** to the date the night begins, even if imaging starts after midnight. For example, a 23:40–01:10 block ends the next day. Set twilight, filter, exposure, gain and preparation time. Tap **View updated night** after any changes.
4. Open **Plan → Tonight**, choose a **Scheduling strategy** and expand **Vespera Passengers · Singularity V2.6 → Bozza in Singularity**. If the panel is missing, check the installed version and selected telescope.

### How the times are calculated

- **Min. visible (h)** filters by total visibility. **Min. integrazione** requires both enough remaining integration time and a long enough continuous window, excluding preparation. **Auto** sets a minimum of 90 minutes at Bortle 8–9 and 60 elsewhere. A **Moonless SQM** measurement takes precedence: 18.1 or lower gives 90 minutes. A higher visibility threshold can raise the automatic minimum.
- You can set a fixed minimum of 60, 90, 120, 150, 180 or 240 minutes. **Max oggetti / notte** allows 1–6 objects. **Anticipo minimo per stasera · Passenger** leaves 0–120 minutes before the first block tonight, initially 60, in addition to preparation time. It is not added between objects.
- Only **Best imaging window** with **Allow multi-night integration** can schedule part of the remaining integration while respecting the minimum. This affects the calculation; it does not create a multi-night capture.
- AstroScope restricts blocks to its estimate of the Singularity night, with the Sun about 10° below the horizon. The site in your profile may have different limits. Check observatory-local times in the preview and in Singularity, particularly across midnight or a daylight-saving change.

## 4. Choose A, B or the C variation

Create just the draft you need. You do not have to run all three tests.

### A · Generico — generic

The default choice. The plan is not linked to any instrument or filter and does not start new multi-night captures. The filter chosen in **Setup** influences the calculation but is not enforced on the telescope.

### B · Legato al Passenger — linked

Select **B · Legato al Passenger**. After signing in, choose **Passenger · nome Wi-Fi** or **Inserisci nome Wi-Fi…** to enter it yourself. Use the exact name of the telescope’s network, not the password, model name or a name followed by a filter.

Under **Collegamento da un piano funzionante**, select a working reference for the same instrument and filter, or **Codice standard**. A reference supplies only the link, not the objects from the old plan. **Broadband** means no additional filter (`NONE`), **CLS** uses `CLS` and **Dual band** uses `DUAL`. The last instrument reading is not a live check.

For a single night, leave the multi-night capture box unchecked. In Singularity, check **Advanced observation**, instrument and filter. An invalid instrument warning does not mean the draft failed to arrive. Confirm you are connected to the correct Passengers and check the physical filter before proceeding.

### C · Linked with new multi-night captures

**C is the name of the test, not a third button.** Start from B and tick **Crea nuove riprese multi-notte per tutti i campi**. If you have already created B for that site and evening, use a different name, for example one ending in **V2.6 C**. The name does not enable the feature.

Each selected field needs a free slot for a new capture. The Passengers profile examined has 10 slots in total, not necessarily 10 available. Check free slots in Singularity while connected to the instrument. Creating the draft does not reserve them or resume an archived capture. To continue an existing capture, use Singularity’s multi-night feature with the same instrument and filter.

## 5. Select fields and create the draft

1. Use a network with internet access. Under **Bozza in Singularity**, enter the credentials for the same account you use in the app, only in AstroScope’s local interface. **Accedi e leggi il profilo** signs in and reads the profile. AstroScope sends the credentials over HTTPS to the Vaonis service shown on screen. This is a non-public service and may change. AstroScope does not save passwords or tokens to disk. The local session lasts 15 minutes; **Disconnetti** ends it without signing you out of Singularity.
2. Choose **Osservatorio Singularity** and give the draft a distinctive name. Check the link for B or C. Turn off **Target manuali** to use the catalogue only. **Seleziona campi compatibili** replaces your selection. Open **Esclusi** to see why fields were left out. You can uncheck more fields without changing the calculated night.
3. Tap **Anteprima Singularity**. Check the site distance, date, start of the night, time blocks, centres, exposure and gain. This preview does not write to the profile. If available, **Rimuovi solo gli incompatibili dalla selezione** removes only incompatible fields, preserving other choices. Preview again after a change.
4. Confirm the plan and, when prompted, the new manual targets. Within **5 minutes**, tap **Crea bozza in Singularity** once. If confirmation expires, preview again.
5. Look for **Bozza generica presente sul server Vaonis** or **Bozza legata al Passenger presente sul server Vaonis**. These confirm a matching draft on the server. With internet access, open **Singularity → Plan My Night**, find the name and check every block. **For import only, stop here.**

### Fields without a Vaonis ID

**Target manuali** is initially enabled. For compatible clusters, galaxies and nebulae, AstroScope looks for a matching entry and previews any new ones. A group of the same object class that fits in one frame becomes a single pointing at the group centre, not a CovalENS mosaic. Multiple panels, cropping, unsupported rotations, uncertain centres, past starts and out-of-window blocks are excluded.

For custom camera settings use whole-second exposures of 1–15 seconds and gain of 1–27 dB. With default gain, catalogue entries use Singularity’s camera settings. For new manual targets AstroScope specifies your chosen exposure and 20 dB, or 15 dB with Dual. Check the values, not just the name.

New entries begin with **AS** and are created and read back before the plan. They may remain in your profile if the transfer stops. Check them before retrying and keep any targets referenced by other plans.

## 6. If the draft does not appear

- **Uncertain result or mismatched draft:** do not submit again. Use **Rileggi ultimo invio** to recheck the last submission in the same session. If the session has expired, sign in again and use **Diagnosi libreria · sola lettura** for a fresh read-only check. The count shown at sign-in does not refresh automatically.
- **On the server but missing in the app:** check the account and internet connection, switch tabs in Singularity and return to **Plan My Night** after the app has had time to update. No maximum sync time has been verified on iOS. **Plan finished** refers to the last run, not library sync.
- **Two devices disagree:** first preserve information visible only on each device. Close Singularity on both, run a library check and save a copy. Bring one device online at a time and repeat the check in the same AstroScope session. The fingerprint compares IDs and versions, not every field. A failed read does not mean the library is empty.

To isolate the effect of linking, **Prova A/B con un solo oggetto → Seleziona il primo campo di catalogo** selects one catalogue field in A and turns off manual and multi-night targets. It sends nothing. To run the test, create A and then B without recalculating or changing the site or fields. Keep the suggested names ending in **V2.6 A** and **V2.6 B**. The **Prova A/B** report compares the two server drafts. Check iPhone visibility separately. Do not start either plan.

### Why are fields very short or times shifted?

Recalculate in RC5 with **Min. integrazione** and check the evening date and site time zone. Compare the preview with the editor. The 88-minute shift seen for M44 in an early test is not a universal correction.

## 7. Keep a copy before making changes

**Salva copia locale dei piani del server** saves the last server reading in `Exports/OrionBackups/`. The JSON may contain personal data. It excludes credentials, images, manual target records and drafts stored only on the phone. It is not an automatic restore.

**Removal is optional and destructive.** If you only need a check or a backup, stop here. For certain old V2.1/V2.2 drafts, **Correzione facoltativa** may offer a separate repair. With your confirmation it backs up the original and changes the filter and version. Do not apply it to working plans.

1. Only if you actually want to delete plans, close Singularity on other devices and open **Gestisci rimozione dal server**. Nothing is selected initially. Pick individual drafts. **Solo AstroScope** matches a name prefix, not a verified author. **Tutti** includes native plans as well.
2. **Verifica selezione e salva backup** rereads the library and creates a verified copy of all server plans. Nothing has been deleted yet. Check the names and the number of plans that will remain. **Annulla** returns to the library check.
3. Only to proceed, type the exact phrase shown within **3 minutes** and tap **Elimina le bozze selezionate**. Deletions can reach other devices. Plans are removed individually: after an interruption, repeat the check, not the deletion. Removing a draft does not stop a plan on the telescope.

## 8. Field activation and read-only checks

**Before activation:** save any images you want to keep from the previous night in Singularity. Check the sky, weather, power, clearance for movement, tripod stability and levelling, filter and future start times. Make sure you know how to stop the plan in Singularity.

1. Power on the Passengers outdoors. Connect the iPhone to its Wi-Fi and allow local network access. In Singularity confirm that you control the right instrument, that it is idle and in standby. Open the draft and check the site, targets and times again.
2. **Start plan → Delete and start** transfers and activates the plan. This may erase previous results. Initialisation is automatic; a plan waiting for its start time is already scheduled. Do not repeat the command or rely on disconnecting to stop it.
3. On the same network, open **Plan → Tonight → Vespera Passengers** in AstroScope. Check the suggested IPv4 address, normally `10.0.0.1`. **Stato Passenger** reads the current and previous plans in UTC without requiring a block selection. History does not confirm the new transfer.
4. Select the same blocks and use **Review plan → Confronta**. Times now use the site’s time zone. The comparison checks the current plan’s time blocks and catalogue IDs, not its version, framing or camera settings. It may be partial for manual targets. The 60-minute test margin on both clocks is not a firmware constraint.

If status is missing or inconsistent, or you need to make changes, return to Singularity. Use its stop-plan control to interrupt the programme and verify that it has stopped before rescheduling. At the end, check the results for each object and save your images before activating the next night.

## 9. FAQ · When a draft goes missing

### AstroScope reads it back but Singularity does not show it. Resend?

No. **Rileggi ultimo invio** checks the server, not the iPhone. If the session has expired, sign in and use **Diagnosi libreria · sola lettura**. Check your account and internet connection, switch tabs in Singularity and return to **Plan My Night**. Do not use **Start plan** to force a sync.

### Two devices show different lists. Which one is current?

In testing, two matching server reads did not mean the app was up to date. Preserve any information visible only on each device. Close Singularity on both and back up the server list. Reopen Singularity online on one device at a time and repeat the check (section 6).

### Should I empty the profile?

No. A, B and C appeared after cleanup, but the cause was not isolated. The server copy excludes local-only drafts. Before removing individual drafts, back up your data and review the selection (section 7). Deletion may propagate to other devices.

### “Invalid instrument”: should I add “/ No filter” to the name?

No. Connect Singularity to the right Vespera, check the installed filter and enter the exact Wi-Fi name without a suffix. **No filter** is the label; **NONE** is the standard code. Where available, use a working plan for that instrument and filter as a reference.

### Where is C? How do I enable multi-night capture?

Choose **B** and check **Crea nuove riprese multi-notte per tutti i campi**. Each field needs a free slot. **Allow multi-night integration** alone changes the calculation, not the capture mode.

### Does “Plan finished” mean images were taken?

Not necessarily. In the M45 test, **Start plan** led to **Standby**. After the stop, the app showed **Plan finished** but the telescope reported zero attempts. Check each target’s results. History does not confirm the transfer of a new draft.
