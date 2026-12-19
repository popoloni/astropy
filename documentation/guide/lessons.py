"""Guide data. Each screen key resolves to the corresponding browser test."""
sections=[]
def section(name):
    sections.append([name,[]])
def lesson(key,title,intro,a,b,c,check):
    sections[-1][1].append((key,title,intro,[v.split('|',1) for v in (a,b,c)],check))

section('Start here')
lesson('launch-sky','Install or update AstroScope',
'Choose one launcher. Keep the entire project together so the local web interface can find the catalogs, optics and planning engine.',
'Keep your measurements|Stop the script. Keep the old folder and extract 1.4.2 separately. Copy observatory.json beside the new config.json. To resume your view, also copy astroscope-display.json. For custom sites added by hand, see page 56.',
'Pythonista|Copy the entire folder containing config.json into Pythonista. Run mobile_app/main.py. The app opens its own local view. No package installation is required.',
'Juno 5|Open the project root. Run mobile_app/main.py as the script target. Choose Output → Browser. Keep Juno running. Full screen expands the map within this pane.',
'The first launch opened Sky at Milano with Vespera Passenger in Alt/Az. No target was selected. At 19:45 CET on 17 December 2026 the map followed the local clock. Tap the active Sky tab to reveal Setup.')
lesson('targets','Start with tonight’s sky',
'On the first launch, the map fills the main part of the screen. Tap the active tab to return to the header. The example below shows Targets after changing telescopes.',
'Find the right night|Auto uses the site’s local observing night. After midnight the evening date can still be yesterday. During the night the overview follows Live. Outside it, Midpoint previews the middle of the planned night.',
'Choose or clear a target|Start from No target · night sky. Tap a target name, a ring or use the selector. To return to an unselected overview, choose the first entry in the selector. All sky alone keeps the selected object.',
'Try a second setup|Tap Sky again to reach Setup. Select Dwarf Mini in Alt/Az, then View updated night. Open Targets and choose Best imaging to reproduce this example. The score appears on the left.',
'At Milano on 17 December the Mini Alt/Az setup returned 83 targets. The same test date with the Passenger produced 57 rows, including mosaics. Each setup uses its own opening and field.')
lesson('setup','Choose the site, telescope and mount',
'Select the physical setup you will actually use. The Mini on an EQ wedge and the same Mini on a level base have independent profiles.',
'Select your equipment|Choose the observing site and, when shown, the balcony and tripod position. Select the telescope and mount. The Passenger uses Alt/Az. The Mini supports Alt/Az and EQ. To add a place, open Observatories (page 56).',
'Set the evening|Leave the date blank for Auto or choose the local date of dusk. Civil, Nautical and Astronomical start with the Sun 6°, 12° or 18° below the horizon. A deeper twilight shortens the planning window.',
'Choose the threshold|Min. visible uses total clear time. Set it to 0 to see brief opportunities. Allow multi-night integration permits partial imaging. Hide duplicate members keeps grouped objects from filling the list twice.',
'With the Passenger selected, the preview showed the IMX585, a 2.4° × 1.8° imaging field and a 4.16° × 4.16° mosaic preset. Tap View updated night.')
lesson('updated','Check a changed setup',
'The planner previews a new site, position, scope or mount. View updated night saves exposure edits and retries a failed preview.',
'Check the heading first|Verify the site, tripod position, instrument and mount before measuring or recording time. Use Milano · Vespera Passenger returns to the original rig. The previously active tab stays selected.',
'While calculating|The six tabs become dim until the latest night is ready. You can still change Setup. If an earlier result arrives late, the app discards it. There is no need to tap the button repeatedly.',
'Move between views|Tap a tab to open it. Tap the active tab again to return to the header. On Targets, the clock stays directly under the tabs. Only the content below it scrolls.',
'The test changed from a Mini in EQ at Lozio to the Passenger at Milano. The opening, sensor, schedule, report, charts and sky all reflected the new setup.')
lesson('resume','Continue where you left off',
'Stop and rerun the script in the same project folder. AstroScope reads the last working setup and recalculates the night.',
'Read the restored view|The app remembers your site and position, telescope, mount, tab, subviews, sorting, target type, map layers and strategy. It also keeps the search, hour and target for the same setup and evening.',
'Choose Auto or a date|Auto follows the next night. A date chosen in Setup or with the arrows stays selected until Setup → Auto. A new evening or different rig clears the old target, search and time filter. Zoom and full screen are temporary.',
'Reset only the view|Stop the app. Move astroscope-display.json to a backup to reset the display, including red mode. Leave observatory.json in place to keep your openings, exposure settings and logbook.',
'After a new server and browser started, Targets reopened at Lozio with the Mini in EQ. Individual, Name, the NGC search and 21:00 CET were restored. Auto then advanced to 18 December and cleared the search and hour.')
lesson('night-facts','Read the night summary',
'An observing night starts on the selected evening and continues past midnight. Use the arrows to compare adjacent evenings.',
'Expand the Moon line|See the phase, illuminated fraction, moonrise and moonset, sunset, sunrise and Bortle index. A dash indicates a missing event for this window. Twilight and sunset are separate events.',
'Check the instrument|Here the IMX662 uses a 30 mm aperture, 150 mm focal length and a 2.135° × 1.201° imaging field. The Mini wide camera is a calibration aid. Mosaics require EQ on this instrument.',
'Check the active opening|This example uses the starting angles and a 0.5° inward buffer. These values are estimates. Replace them with measurements taken at the imaging lens.',
'Milano on 17 December shows 17:14 CET to 07:24 CET and a 55% illuminated Moon. The planner uses unrounded times internally, so rounded labels can differ by one minute.')
lesson('clock','Observe across a clock change',
'The clock belongs to the site. AstroScope positions bars using elapsed time and labels them using the site’s time zone.',
'Pick the evening before|For the Italian autumn transition, choose 24 October 2026. Use the date arrows to move by calendar evenings. The night has an extra hour of elapsed observing time.',
'Distinguish repeated hours|In the time filter, 02:00 CEST comes first and 02:00 CET comes one hour later. The ruler skips labels that would overlap. The filter retains each available hour.',
'Use UTC for evidence|For a photograph or a measured crossing in a repeated hour, record the UTC timestamp including the date. In spring the missing local hour cannot be selected.',
'The tests found both 02:00 choices on the night of 24 October. They also checked that the night of 28 March 2026 has no 02:00 local tick.')
lesson('red-header','Use red night mode',
'Tap Night beside Setup. The button changes to Colour so you can switch back without leaving the current screen.',
'Switch at any time|Exit full screen first. If the header is out of sight, tap the active tab to return to it. The filter covers the map, charts, controls and preview photos. Original image data is unchanged.',
'Read the patterns|Solid bars mark clear periods. Diagonal stripes mark multi-night targets. Vertical stripes show Moon interference. On charts the long dashes identify the Moon.',
'Keep the setting|The project saves the choice in astroscope-display.json. It survives a restart. In a read-only folder the current view can still turn red, but the choice may be lost. Lower device brightness separately.',
'All six tabs and Setup passed red-channel pixel checks. Native keyboards, file pickers, system alerts and the Juno frame can still appear in normal colours.')

section('Find a target')
lesson('launch-order','Find what becomes visible first',
'Open Targets. The initial order is First visible. Read each bar from left to right using the fixed clock above the list.',
'Start at dusk|The planner sorts by the opening of the first clear interval. Several objects can already be visible when twilight ends. Their bars start together at the left edge.',
'Check the whole bar|The number at right is the longest uninterrupted block. A second bar means the object becomes available again. Expand a row to read exact local times before committing to a session.',
'Plan for later|Open the Whole night menu and select an hour. Only objects visible at that instant remain. To rank them by photographic potential, choose Best imaging. Your chosen order survives a restart.',
'The 57 rows for this night were sorted by opening time, including ties. The test opened every row and all 43 mosaic members, then followed NGC 1435 into Sky and Charts.')
lesson('filters','Build a shortlist',
'Start in Targets. The left number is a preference score out of 100. The duration on the right is the longest clear block.',
'Search and filter|Search by name, identifier, type or mosaic member. Try NGC 5272. Switch between All targets, Mosaics, Individual, Multi-night and Near Moon. Use Whole night to clear the time filter.',
'Select a time|A time filter keeps objects in view at that instant. Its vertical cursor lines up with the time ruler. Near Moon flags interference somewhere in the night. Check the amber part for its exact timing.',
'Change the order|Best imaging uses weighted preferences. Longest block orders by uninterrupted time. First visible prioritises the earliest opening. Name helps find a catalog entry.',
'The Milano Mini Alt/Az example returned 31 rows with Near Moon and 21:00 CET selected. Clearing both filters restored the full list of 83.')
lesson('target-detail','Decide whether an exposure fits',
'Open a row to select that target. The Sky and Charts tabs now follow your choice. Opening an individual member of a mosaic selects that member.',
'Separate the three times|Visible lists the clear intervals. Exposure is the total estimated integration. Best individual block places it within one interval before other targets compete for time.',
'Read framing and exits|Check the angular size, panel count and field used for clearance. Look for a crop warning or a named edge. A target centre can be clear while the sensor clips the ceiling.',
'Act on this target|Sky centres the object. Charts opens its track. Log time opens its entry. For a missing magnitude, you can add an optional feature brightness in the Logbook.',
'M3 is clear from 02:02 to 07:24 CET. Its average goal is 49 ten-second frames. The higher altitude near dawn lets the model reach the same SNR in 34 frames from 07:18:26 CET.')
lesson('coordinates','Check an exact direction',
'Under the altitude chart, expand Time, altitude and azimuth to compare the prediction with a real observation.',
'Read the axes|Altitude is height above the horizon. Azimuth runs clockwise from true north through east at 90°, south at 180° and west at 270°. The table uses local site time.',
'Compare a sample|Find the time closest to your photograph. The table samples each clear run, so an adjoining pair of rows may span a blocked interval. Read the full window labels above the chart.',
'Record a crossing|Use Balcony → Edge checks to save the actual time of an edge event. Keep the predicted time separate from what was really seen through the telephoto lens.',
'The first M3 table entry is 02:02 CET, altitude 16.96°, azimuth 66.64°. This point is close to the eastern limit of the example opening.')
lesson('mosaic','Check a multi-panel target',
'Use the DWARF Mini in EQ or choose a mosaic-capable scope. A mosaic needs a clear path for the full group.',
'Find a group|Choose Mosaics in Targets and search for a member. With duplicates hidden you can still find the group by a member name. Expand it to see the individual objects.',
'Use shared visibility|A group uses its combined field and the common time available to its members. One member may be visible for longer on its own. Check the dashed envelope with Sky → Sweep.',
'Budget whole cycles|Each panel gets an equal share of the accepted time. A partial booking must still fit complete cycles. Check the camera app’s actual framing before committing.',
'In Mini EQ, NGC 1435 found the M45 group. The shared interval was 17:14–21:52 CET. The average goal used 20 frames across two panels. The catalogue extent fits within one field horizontally.')

lesson('wiki-group','Look up a target on Wikipedia',
'Use the Wikipedia link inside an expanded target, in its chart details or below the standard sky map. It appears once you have chosen an object.',
'Open the first member|For a mosaic, the first listed object supplies the link. Here M45 comes before NGC 1435, so Wikipedia opens the Pleiades article. Scroll to Mosaic members, expand the member you want and tap its Wikipedia link.',
'Recognise a lookup|AstroScope uses English Wikipedia. When an article title is uncertain, it opens a Wikipedia search. The app builds the link offline. Reading the external page requires internet access.',
'If Safari stays closed|Exit the full-screen map to see the link. In Pythonista, press and hold Wikipedia, copy the link and paste it into Safari. External pages can be bright in Night mode.',
'The test intercepted the outgoing links for the M45 mosaic and M33. They pointed to Pleiades and Triangulum Galaxy. The original planner stayed open and sent no local address to Wikipedia.')

section('Explore the sky')
lesson('map','Aim and move through time',
'Choose Sky from a target or select an object above the map. Rings are selectable. The dark overlay marks obstructed directions.',
'Centre an object|Tap its name or ring. If two objects overlap, use the selector to choose the exact entry. Drag to pan, pinch to zoom and tap Lock to follow your target.',
'Select the instant|Tapping a ring keeps the clock where it is. Sky from a target opens at Best block or Longest. Sky from a booking opens at its midpoint. Drag the slider to inspect any other instant.',
'Read the status|The upper label shows date and local time. Below the map, check field clearance and the object’s altitude and azimuth. The lower map label gives the camera centre and map span.',
'M33 appeared at 18:26 CET with the map following it at 97°. The number 97° is the map scale. The Passenger sensor is much smaller.')
lesson('sky-full','Expand the map and return',
'Tap Full screen beside the target selector. The map uses the entire app viewport. The iOS host may keep its own title bar and system controls visible.',
'Explore the field|Drag, pinch, zoom or select another object. The clock stays on the map. Slide through the night at the bottom. On a very short landscape screen, rotate back to portrait to reach all framing controls.',
'Return with Exit|Tap Exit at the upper right, or press Escape with a keyboard. Time, target, pointing and zoom are preserved. Live and Play continue advancing if active. Pause first to compare a fixed instant.',
'Retrieve the earlier view|Fit FOV remembers the earlier camera view. Entering and leaving full screen preserves that return point. Tap Restore to go back to it. Default instead centres the object at a 97° scale.',
'M33 stayed at 18:26 CET and a 57.2° span across the round trip. A second test fitted the 4.8° view, turned on red mode and rotated to landscape. Exit and Restore recovered the original view.')
lesson('frame','Fit the field and return',
'Select a target, then tap Fit FOV to inspect the native frame. The same button becomes Restore.',
'Read the outline|The solid rectangle represents the imaging sensor. The enclosing circle passes through its corners. The map leaves surrounding space, so its displayed span exceeds the sensor field.',
'Restore the previous view|Tap Restore. A manually panned view returns to its former pointing and zoom. A locked view follows the chosen object at the current simulation time. The time slider stays where you moved it.',
'Recover from any zoom|Tap Default for the standard 97° tracking view. Choose it after additional manual zooming or switching to All sky. A different rig starts a fresh unselected overview.',
'With the Passenger, Fit FOV gave a 4.8° map around the 2.4° × 1.8° sensor. Restore returned to the original view. The test also restored a panned, unlocked view.')
lesson('dome','See the whole sky',
'All sky opens a zenith-centred overview. It is useful for finding the balcony opening relative to the horizon.',
'Choose an overview|Tap All sky. The 194° span includes the horizon and space around it. Tracking turns off. The object stays selected, even when it lies outside the opening.',
'Control map detail|Lines toggles constellation segments. Names hides most labels while keeping the selection identifiable. Mask toggles the shading. These switches change the drawing only.',
'Return to the object|Tap Default to follow the selected object. To inspect it briefly from the overview, tap Fit FOV and then Restore. Restore returns to the overview in this case.',
'The test verified a zenith-centred 194° overview and a return to the 97° tracking view without changing the selected target.')
lesson('sweep','Compare one frame with the sweep',
'Sweep appears when the selected object needs more than the native frame. It shows the full area used to check clearance.',
'Read the two outlines|The solid frame is one pointing. The dashed boundary encloses the proposed mosaic. A slight shift near a wall can affect a corner even when the centre stays clear.',
'Compare without losing your place|Switch between Fit FOV and Sweep. Restore returns to the view from before the first fit. Select a single-frame target and the sweep option disappears.',
'Check the corners over time|Inspect the start, midpoint and end. The envelope covers the outer panels within the preset. It can extend beyond the final stitched crop. For CovalENS, the grid estimates equivalent exposure time.',
'The M45 and NGC 1435 Passenger example used a 2.4° × 3.42° clearance envelope. CovalENS scans the field. Check the duration and coverage in Singularity before starting.')
lesson('red-sky','Follow a live or simulated night',
'Use Live for the present instant and Play for a fast review of the selected night. These controls use the local sky model.',
'Live|Live follows the current time. Outside the selected night, the app warns that the planned windows and Moon overlay are unavailable. Use Auto in Setup to return to the current observing night.',
'Play and Pause|Play advances through the plan. Pause holds the current instant. Drag the slider for a precise check. Fit FOV and Restore preserve playback, so pause first if you need a still comparison.',
'Confirm on the telescope|Inspect the displayed roll and the selected field. AstroScope does not receive telescope telemetry or command a slew. Verify the proposed sequence in your own controller.',
'The tests switched between Live, Play and Best block, checked time advancement and restored a fitted view during playback.')

section('Read the charts')
lesson('charts-all','Compare the available tracks',
'Open Charts. Start with All targets and Both to compare when the field is clear with where the telescope must point.',
'Choose the question|Altitude / time plots height against the local clock. Sky paths plots height against true azimuth. Both stacks the two views for the same selection.',
'Isolate one line|Tap a track to open its details. When many lines overlap, use the object selector instead. Return to All targets for the comparison. Chart colours repeat when the list is long.',
'Use the chart as a check|Look for a continuous run with adequate altitude and time before an edge. Then check the individual block and the scheduled slot. Other targets can compete for the same interval.',
'Both chart types rendered the 83-target Mini Alt/Az list. A tap on an actual plotted line selected the corresponding object.')
lesson('charts-both','Read one object’s path',
'Choose M3 in Charts. The two plots now describe the same object from dusk to dawn and across the balcony.',
'Altitude over time|The faint dashed track shows the object above the horizon. Bright segments mark clear imaging. The dots trace the lower and upper opening at the object’s changing bearing.',
'Altitude by azimuth|Read true bearing along the bottom. The shaded region is the raw opening and dots mark entry. Red marks exclusions. A bright run can be shorter than the raw opening because the entire camera field needs space.',
'Check the Moon|The amber dashed curve follows the Moon. The strip along the base of the time graph marks affected periods. In red mode, long dashes distinguish the Moon. Inspect the text for exact times.',
'M3 clears the opening after 02:00 CET, well after the simulated evening begins. The two views use the same clear intervals as the scheduler.')
lesson('grid','Compare mosaic groups',
'Choose Mosaic groups for an overview or Mosaic grid for separate cards. Use a scope and mount that support mosaics.',
'Read the group title|The members share a planned field. The header lists the intersection of their usable windows. A member can have additional individual opportunities elsewhere in the night.',
'Inspect a card|Match the plotted lines to the member labels. Use Both to compare altitude and bearing. The grid restricts member tracks to the time available to the group.',
'Open the details|Tap Group details. Check the exposure, shared field and any warnings. Use Sky → Sweep to see the outer panels before choosing a slot.',
'The Mini EQ run returned 15 groups. The grid showed one card per group, and opening the first card selected its matching detail view.')

section('Estimate exposure')
lesson('exposure-mini','Set the sky for each location',
'Start in Setup. This worked example uses test values for Milano on 17 December 2026. They are illustrative, so keep your own measurements.',
'Choose a Bortle class|Class 1 is very dark and class 9 is a bright inner city. All balconies and tripod positions at a location share its class. Use separate locations for different sky brightness settings.',
'Use a meter if available|Take a clear, moonless zenith reading in mag/arcsec². Enter it as Moonless SQM. A lower value means a brighter sky. Leave it empty to use the Bortle estimate. The model adds the Moon itself.',
'Save and check|Set the camera and filter below. View updated night saves the exposure edits. The site value stays with Milano when you switch telescopes. Cancel discards your exposure edits.',
'The test changed Milano to class 8 with SQM 18.4, then set Lozio to class 4 with no meter reading. Both sites retained their values. These are sample settings, not measured conditions.')
lesson('exposure-passenger','Match the filter and gain',
'Select the filter actually installed. The app remembers the choice for that telescope across observing sites and mount changes.',
'Choose the passband|Use broadband or Astro for galaxies, clusters and reflection nebulae. Dual band passes Hα and O III for emission targets. The Passenger also offers the optional CLS light-pollution filter.',
'Keep the default if unsure|Leave Gain blank. The Mini uses an Auto reference of 60. The Passenger uses a 20 dB reference. Firmware may choose another value. On Seestar the field is locked.',
'Check the raw frames|Gain affects read noise and saturation. A higher number cannot collect more photons. Use matching dark frames and check bright stars. Enter the actual frame seconds in Plan → Imaging.',
'The Passenger kept CLS and a blank gain. Returning to the Mini restored Duo-Band HO and manual gain 60. The test also confirmed that Seestar gain was locked.')
lesson('exposure-calibration','Calibrate the signal estimate',
'Expand SNR and calibration in Setup. Use the defaults first, then replace the assumptions with measurements for your camera.',
'Pick a goal|SNR compares signal with random noise over 3 × 3 pixels. The initial goal is 5. Doubling it requires four times the unrounded integration under the same conditions. The example uses 6.',
'Choose the spectrum|Auto assigns emission lines or continuum from the catalogue type. Unclassified nebulae use lines. The manual spectrum affects all targets, so switch back to Auto after a comparison.',
'Refine the camera|Use RMS read noise in electrons for the chosen gain, dark current per pixel per second and total optical and sensor efficiency. Leave read noise blank for a rough estimate. Changing gain clears the measurement.',
'The test saved 1.4 electrons of read noise, 0.05 electrons per pixel per second of dark current and 32% efficiency. These are example inputs. It also checked that changing gain cleared the read-noise override.')
lesson('exposure-diagnostics','Check panels and moonlight',
'Open the California Nebula in Targets and expand Exposure and panels. Read the grid first, then inspect the brightness estimate.',
'Count the fields|The object spans about 2.55° × 1.69°. Both axes exceed the Mini’s native field, so the EQ mosaic has two columns and two rows. In Alt/Az, the app shows four required fields but schedules a single crop.',
'Interpret the Moon factor|The example needs about 6.5% more integration than under the same moonless sky. The model samples the illuminated fraction, altitude, separation and local sky. The orange warning is a separate proximity check.',
'Question a large number|The catalogue average spreads all the light over the nebula. At 25.11 mag/arcsec² this is an extremely faint feature. A bright filament can require much less time. Choose the detail you really want.',
'The test found 13,923 ten-second frames per panel, or 55,692 frames across four panels. That very long duration applies to the assumed mean brightness. Brighter details can appear much sooner.')
lesson('exposure-logbook','Plan for a specific feature',
'From a target, tap Log time. Use this option when you have a defensible surface brightness for a specific part of an object.',
'Use the correct units|Enter the broadband brightness of the feature above the atmosphere, in magnitudes per square arcsecond. Avoid using the integrated catalogue magnitude or the SQM reading here.',
'Keep the field consistent|The override is specific to the target, tripod position, telescope and mount. It applies across filters. Use zero minutes to update just the estimate. Clear the feature field to restore the catalogue mean.',
'Credit the correct stack|Enter only new accepted minutes. Across four equally exposed panels, 12 minutes means three per panel. Astro and dual-band sessions have separate totals. Legacy log entries count as broadband.',
'Using a hypothetical brighter feature at 22.50 mag/arcsec² illustrates sensitivity to the chosen detail. The Mini EQ test credited 12 minutes to Duo-Band HO. Changing to Astro left the other stack untouched.')
lesson('exposure-custom','Read the time you need tonight',
'Compare the reference goal with the actual booking. The time needed depends on when the frames are taken.',
'Read the reference|The brighter feature takes 120 ten-second frames per panel. Four panels give 80 minutes. The 12 minutes already accepted leave a reference goal of 68 minutes under average conditions.',
'Check the proposed block|The target rises through a clearer line of sight. A later block can reach the same goal in about 57 minutes. The scheduler checks real clear intervals and rounds to full cycles. Other bookings may compete.',
'Check the frame length|Here the faint-source reference is about 18 seconds to limit the loss from read noise to 5%. The example uses 10 seconds. Choose a supported duration and check tracking and saturation first.',
'The best individual block ran from 20:23:53 to 21:21:13 CET. Its 3,440 seconds equal 86 ten-second frames per panel on four panels. This is a prediction under the example assumptions.')

section('Build a plan')
lesson('tonight','Read the proposed sequence',
'Go to Plan → Tonight. Best imaging window is a useful first pass when your balcony gives each target a narrow opportunity.',
'Read the budget|The summary counts proposed blocks and total imaging time. Setup time is reserved separately at the start and between targets. Leave extra time if alignment takes longer.',
'Check a block|Each card lists start and finish, duration, frame count, frame length and panels. Partial integration leaves time outstanding. Moon nearby warns that some of this booking has interference.',
'Choose your next action|Sky opens the middle of the booking. Charts shows the full track. Log time opens its record. Record only accepted exposures after capture. The list is a proposal that you transfer to the telescope.',
'The example allocated 26 blocks and about 13 h 17 min of imaging. A 120-second preparation allowance moves the first booking to 17:16:51 CET.')
lesson('strategy','Compare the seven strategies',
'The choice changes how opportunities compete. Plans are heuristic and may leave gaps. Compare the actual objects as well as the total time.',
'Completion or coverage|Best imaging window weighs six factors and can use partial integrations. Longest duration prefers total clear time. Most objects chooses eligible integrations that finish early.',
'Brightness or effort|Optimal SNR ranks expected SNR² per second across the scheduled fields. Fewest mosaic panels favours fewer pointings. Balanced difficulty compares available time, work remaining, magnitude and panel count.',
'Mosaics and the Moon|Mosaic groups appears when supported. Apart from Best imaging window, the strategies seek complete integrations and prefer unaffected alternatives. A strategy name does not guarantee a maximum.',
'Most objects returned 16 complete blocks in this run. Best imaging window allowed partial integrations for later completion, so it proposed more blocks. Six Alt/Az and seven EQ choices were checked.')
lesson('booking','Inspect a scheduled booking',
'From a card in Tonight, tap Sky. The map opens at the exact midpoint of that booking, which can differ from the object’s best individual time.',
'Verify the target|Compare the selector, scope and mount with the card. The example uses the Mini in Alt/Az. The status shows whether the sensor fits at that instant.',
'Review both ends|Use the slider to inspect the proposed start and finish. Check the field against the nearest wall and ceiling. A clear midpoint alone cannot tell you whether the full run will work.',
'Prepare the sequence|Check the expected number of frames against the time available. Allow for focus and settling. Enter the chosen times and target in the telescope controller.',
'The 20:12:35–20:15:25 CET block opened at 20:14:00 CET. The map labels the time to the minute. The test compared the underlying slider value with the booking midpoint.')
lesson('imaging','Set exposure and scoring',
'Open Plan → Imaging. Each tripod position, telescope and mount combination has its own settings. Verify the mode at the top.',
'Enter realistic timings|Frame is the length of one exposure in seconds. Setup includes slew, settling and refocus. Choose a value available in the telescope software. The displayed cap is a planning limit.',
'Tune the ranking|Default weights are 30 for continuous time, 25 for completion, 15 for altitude, 15 for Moon avoidance, 10 for framing and 5 for priority. They are relative. At least one must stay positive.',
'Save and check|Reset weights restores the defaults in the form. Save and recalculate applies the values and rebuilds the plan. A zero weight removes a preference, while physical obstructions still apply.',
'This example changed the Mini to 8-second frames and 90 seconds of setup. It raised the continuous-time weight to 35. Switching to EQ left its independent settings intact.')
lesson('logbook','Record accepted integration',
'Use Log time from a target or booking, or open Plan → Logbook. Enter only the good light frames retained after stacking.',
'Choose the correct evening|Select the object and the local date of dusk. A run after midnight belongs to the evening that started it. History shows all dates. Totals credit the chosen filter through this evening.',
'Add time once|Enter only the new minutes. For a mosaic enter combined accepted time across equally exposed panels. Set priority from 1 to 5. Use zero minutes to change priority alone.',
'Check the result|Save and replan keeps your selected logbook object visible. If a duration is wrong, use Remove entry and tap again to confirm, then enter the correct time.',
'Logging 12 minutes for M3 completed this goal. Changing only its priority kept a single entry. Switching mounts hid the entry and returning restored it. Removal was also tested.')
lesson('report','Save the night report',
'Open Report after the last recalculation. It provides a text snapshot of the active setup and the proposed night.',
'Confirm the header|Check the site name, date, time zone, telescope, field, mount and opening. The summary leaves out site coordinates. After any changes, copy the report again.',
'Copy or select|Tap Copy report. Paste the result into Notes or another document. If automatic clipboard access is unavailable, the text is selected for you. Use the system Copy command.',
'Transfer the plan|Keep the report with your session notes. The controller still needs the target, actual frame length and start and stop times. The report does not write to either telescope.',
'The browser copied the entire report and matched it to the planner output. A second test denied clipboard access and checked that the complete text was selected.')

section('Measure the balcony')
lesson('angles','Choose an opening model',
'Choose the position in Setup (page 59). Mark the tripod feet and lens height. Measure each instrument where you use it, including the Mini on its wedge.',
'Angles for a quick survey|Open Balcony → Opening → Angles. Drag the altitude handles or type the lowest and highest clear heights. Uniform values give a simple rectangular approximation.',
'Dimensions for near edges|Use Dimensions when the side walls, rail and ceiling are straight and you can measure their distances. The apparent ceiling height changes as you look sideways.',
'Measured for irregular edges|Choose Measured for sloping or broken outlines. Add exclusion shapes for posts. Use Photo fit when a wide camera can capture the outline and reliable references.',
'The starting Milano example is 15° to 75° in altitude. The test deliberately put the lower limit above the upper limit. Saving stayed disabled until the input was corrected.')
lesson('bearings','Measure the true azimuth',
'Face out from the imaging position. Use true north as zero and follow the opening clockwise, even when it crosses north.',
'Check your reference|A metal rail can distort a compass. Use a known object at a recorded time as a check. If its azimuth is 34° and it lies 12° clockwise from straight ahead, the heading is 22°.',
'Set both sides|Drag the gold starting handle and mint ending handle, or type the bearings. From 315° clockwise to 90° includes north. Full 360° opens all bearings.',
'Read the preview|The example ranges from 65° to 165°, a width of 100°. The diagram shows the raw sky. The sensor corners, buffer and exclusions can shorten the actual imaging window.',
'The test moved both kinds of dial, checked the full-circle control, then returned to Site defaults. A preview becomes active only after Apply & replan.')
lesson('tape','Place the tape at the lens',
'Open Dimensions and expand Where to place the tape. Use the centre of the imaging lens as the origin in both sketches.',
'Measure horizontally|Face perpendicular to the front edge. Measure straight out to that edge for Setback. From the point straight ahead, measure horizontally to each side for Left reach and Right reach.',
'Measure vertically|Measure from lens height to the underside of the ceiling. For Rail vs lens subtract lens height from rail height. A railing 12 cm below the lens gives −12 cm.',
'Repeat on each mount|Use the actual tracking height. If the wedge raises the lens or moves it sideways, take a second set of measurements. Never assume that the wide and telephoto lenses see the same nearby edge.',
'The upper sketch shows plan view. The lower sketch shows a side elevation. The two diagrams opened together and stayed readable in the phone layout.')
lesson('dimensions','Enter a physical opening',
'Use the measurements from your own balcony. Enter centimetres for lengths and degrees for true bearing.',
'Work through the example|The demonstration uses a heading of 160°, a setback of 65 cm, left and right reaches of 140 and 190 cm, a ceiling 145 cm above the lens and a rail 12 cm below it.',
'Allow for motion|Lens travel ± is the largest displacement of the lens centre from the measured position during tracking. The example uses 2 cm. The model also allows for the objective radius.',
'Handle a projecting ceiling|Enable Different setbacks for each edge when the ceiling or wall projects farther out than the rail. Use each perpendicular depth. Correct invalid distances before saving.',
'The example shows 0° to 65.85° straight ahead. A one-centimetre ceiling depth was rejected in the test. The valid physical setup was saved and reloaded.')
lesson('physical','Read the curved boundary',
'Scroll to Opening in the sky. A flat ceiling can create a curved upper limit because the line of sight to the edge lengthens towards the sides.',
'Check each side|Look at the bearings where the visible region begins and ends. Compare the highest point in the plot with the expected straight-ahead altitude. Check for reversed left and right measurements.',
'Convert only if needed|Trace as points turns the physical shape into editable angular samples. Keep a copy of the original dimensions if you plan to adjust them later. A measured outline no longer recomputes from distances.',
'Apply or undo|Apply & replan uses the new profile. Revert cancels the unsaved draft. Restore previous opening swaps back to the last saved opening for this setup.',
'The example extended from 94.9° to 231.11°. The walkthrough converted it to points, reverted the draft and restored the previous angular profile.')
lesson('measured','Trace an irregular outline',
'In Measured, enter lower and upper altitude at each bearing. The app joins consecutive samples, so bends need extra measurements.',
'Collect samples|Start at the left wall and follow the opening clockwise. Record both edges at each bearing. Add readings just before and after a corner, step or roofline change.',
'Edit the table|Use + Bearing to insert a sample in a large gap. Type values or drag a coloured point on the preview. Keep lower below upper. Use × to remove a sample.',
'Check the result|The example starts at 65° with a 20°–43° gap. At 115° the gap opens to 15°–66°. At 165° the ceiling falls to 38°. Check intermediate bearings at the telescope.',
'Five bearings were entered and read back. The walkthrough inserted and removed a point, then checked the stored outline against all five rows.')
lesson('exclusion','Exclude posts and leave clearance',
'An internal obstruction cuts a hole in the opening. Use this for a pillar, drainpipe or projecting corner that the upper and lower curves cannot describe.',
'Draw the object|Tap + Draw obstruction. Mark at least three corners in order, then Close shape. Use Undo point while drawing. Drag a corner or edit its numeric coordinates to refine it.',
'Set the buffer|Inward buffer reserves angular room for measurement and pointing uncertainty. For perspective, a 3 cm lateral error at 1 m is about 1.7°. The frame clearance check is separate.',
'Set camera rotation|Positive rotation tilts the right edge of the frame upwards. EQ tracking adds a changing orientation relative to the balcony. Check a short exposure against the screen.',
'The example added a four-corner post from about 132° to 141° in azimuth, with a 1.25° inward buffer and 5° rotation. These values are illustrative.')
lesson('guard','Keep, discard or transfer a draft',
'Opening edits affect the preview first. If you leave with changes pending, the app asks what to do with the draft.',
'Keep editing|Choose Keep editing to return to the controls. Apply & replan saves the new profile and recomputes the night. Discard draft abandons the edits and continues to the other view.',
'Transfer a profile|Expand Import or copy this profile. Use Copy profile to keep a text backup. Paste the saved text and select Load draft. Review the preview and rotation before applying it to another setup.',
'Protect your records|Site defaults resets the working outline. Copy profile carries geometry alone. To transfer every position, log entry and edge check at this location, use Observatories → Export (page 60).',
'The walkthrough tried to leave an edited opening. The protection prompt appeared and the draft survived Keep editing. Profile import and restoration were checked separately.')
lesson('applied','Verify the change across the app',
'Once you have applied a new opening, confirm the effect before relying on the schedule.',
'Check the saved state|Look for Current setup. Confirm scope and mount, then return to Targets. Compare the same date, threshold and filters. A smaller clear opening can reduce the number of usable targets.',
'Check where time was lost|Use Sky to inspect the cut-out. In Charts, find the end of one bright line and the next entry. A post may turn one continuous opportunity into two shorter ones.',
'Confirm in the field|Take short frames at predicted entries and exits. Note any shading before the expected boundary. Leave room for the instrument to move independently of the optical model.',
'The measured outline with a post reduced this example from 83 to 71 targets. This comparison uses an illustrative test profile at Milano.')

section('Calibrate from a photo')
lesson('photo','Capture a reference photograph',
'Open Balcony → Photo fit. Use the Mini wide camera or a phone positioned as closely as possible to the imaging lens. The Passenger can use the phone method.',
'Frame the opening|Include both walls, the ceiling and the rail. Use ordinary rectilinear photographs, without panorama stitching or digital zoom. If one image is too narrow, rotate about the same point and overlap the views.',
'Keep the timestamp|For stars or a solved image, note the UTC date and time of capture. In Italy 22:00 CET is 21:00 UTC. In summer 22:00 CEST is 20:00 UTC. Check the date near midnight.',
'Load the original|Choose a JPEG or PNG. Pythonista Photos is an extra option when available. Choose measured directions, named stars or a matching plate solution. Add each view before replacing its photo.',
'The worked example uses a generated 800 × 500 Orion field with a known camera model. Its results test the controls and calculations. Real lens distortion and parallax need field checks.')
lesson('manual','Register measured directions',
'Choose Measured directions when you can identify several points of known altitude and true azimuth. Daylight reference points work too.',
'Choose good anchors|Use at least three widely separated points forming a triangle. Four or more spread across the image give you more ways to spot an error. Avoid points on a single rail.',
'Pair angles with pixels|Enter each point’s true azimuth and altitude. Choose Reference and tap the exact pixel. Use Undo reference after a misplaced tap. Clear references removes the set.',
'Check the fitted view|Compare the estimated diagonal field with the camera. RMS summarises residuals at the fitted points. Test an additional point near each edge independently, especially with a wide phone lens.',
'Four synthetic reference points recovered a 50.6° diagonal. Clearing the references disabled adding the view until a valid registration was available.')
lesson('starsetup','Use named stars',
'Choose Named stars and enter capture time in UTC. The star list uses the selected observing site and the time of this image.',
'Identify stars manually|Select a recognisable star and tap its centre. Repeat with widely separated stars. Avoid saturated lights and reflections. A one-hour error can shift the expected star pattern substantially.',
'Try automatic matching|Expand Find a star pattern automatically. Enter the lens diagonal in degrees and tap Match local stars. The Mini wide preset is 50.59°. Use the correct diagonal for a different camera.',
'Verify every candidate|Automatic matching is experimental. It needs at least six matching bright stars and a reasonably accurate initial field. A successful fit replaces the anchors. Reject any doubtful identification.',
'The test first identified Betelgeuse by hand. It then ran the matcher on the synthetic image using 22:00 UTC on 17 December 2026.')
lesson('stars','Judge a star match',
'Compare the numbered points with the named stars. A low fitting error alone cannot prove that the wall or ceiling is correctly mapped.',
'Inspect the field|Check the shape of Orion and the spacing of the belt stars. Confirm references near opposite sides of the frame. Look for an unexpected mirror image or swapped pair of stars.',
'Read the residuals|RMS measures typical angular error at the anchors. The worst residual flags the largest discrepancy. A clean central fit can still miss a distorted edge. Take another exposure or use manual points if uncertain.',
'Correct the sky area|Use Auto detect and Brightness cut. Paint wall removes reflections. Paint sky restores dark open patches. Start dark clears the sky selection and Undo stroke reverses the latest correction.',
'The generated field produced 20 candidate stars, 0.02° RMS and a 0.05° worst residual. These numbers describe the synthetic test only.')
lesson('wcs','Use a solved photograph',
'If a desktop plate solver has supplied a world coordinate system (WCS) for this photograph, choose Solved image · WCS.',
'Keep a matched pair|Load the exact image and enter UTC capture time. Choose the matching .wcs or FITS header. A resized, mirrored or cropped image needs a solution that describes those same pixels.',
'Check the projection|The importer accepts supported TAN and TAN-SIP headers with dimensions, reference sky position, reference pixel and a CD matrix. It reads the header. The preview still requires the separate image.',
'Inspect the orientation|Use Inspect and tap known points. If top and bottom are reversed, change FITS row 1 is at the bottom and check again. Confirm the centre and a point away from it before adding the view.',
'The matching test header placed the centre at azimuth 154.75°, altitude 41.65°. Switching row order changed the upper reference. Tapping the centre reproduced the expected direction.')
lesson('mask','Save a reviewed sky mask',
'The highlighted sky becomes a lower and upper altitude at each sampled bearing. Keep every false patch of sky out of the selected area.',
'Combine the photographs|Tap Add this view to the map. Add another photo from the same viewpoint to extend the coverage. Overlapping clear regions combine. Remove last view if a bad registration enlarges the opening.',
'Review the graph|Check the sides, ceiling and rail against known directions. The algorithm retains the longest connected sky band in each one-degree sector. Thin features may disappear. Draw posts explicitly in Opening.',
'Apply an allowance|Include lens offset and pointing uncertainty. Review the replacement checkbox, then tap Save measured profile. Check the retained rotation and exclusion shapes. Restore previous opening is available if needed.',
'The test merged two views, removed one and saved a 63-point mask from 123° to 185° with a 1.25° allowance. It then restored the earlier opening.')

section('Check and recover')
lesson('edge','Record a real edge crossing',
'Use Balcony → Edge checks to compare a predicted boundary with what the imaging lens actually saw.',
'Choose a reference|Select a known object, or enter J2000 right ascension and declination in degrees. Use the time the object met the edge. Capture short unstacked frames so the crossing is easier to identify.',
'Describe the event|Select site time or UTC. Choose ceiling, lower edge, a wall or a post. Centre on the edge is a positional measurement. First clipping, Full frame clear and Fully blocked describe the sensor view.',
'Keep a field note|Record any changes in tripod position or focus. Tap Record observation. Check the reported direction and the prediction at that instant. Remove an incorrect entry by confirming its removal.',
'The illustrated M42 lower-edge crossing at 20:00 CET is simulated. The app calculated azimuth 113.37° and altitude 14.18° for the example.')
lesson('refine','Refine a measured edge',
'Confirm several crossings before applying a correction. The preview lets you see the size and direction of the proposed change.',
'Interpret the sign|Observed minus model compares the measured altitude with the predicted boundary. Here the lower edge was measured below the model. A positive residual would move it upwards.',
'Inspect the correction|Choose Preview refined mask and expand Inspect the new outline. Only ceiling and lower-edge centre crossings adjust the angular outline near the observation. Wall and clipping entries remain evidence.',
'Keep control of the model|Apply refined mask only after review. Use Restore previous opening to undo. If the opening uses Dimensions, correct the physical measurements directly to retain their distance and movement model.',
'An example 14.18° observation against a 15° limit gave −0.82°. The preview contained 54 points. The test applied it, checked the post remained, restored the outline and removed the example.')
lesson('retry','Recover a failed update',
'If the planner loses its local connection, it retries a read automatically. A failed save needs a different response because a write may already have reached the phone.',
'If Setup is open|Keep the selected site and instrument. Check the allowed mount and minimum hours. Tap View updated night to retry a failed preview. If Setup is closed, use Try again.',
'If the server stopped|Keep Pythonista or Juno active. Stop the old run, launch mobile_app/main.py and use the new view. An earlier browser address belongs to the previous run. Confirm all project files are local.',
'If a save was interrupted|When the app confirms Saved, retry only the refresh. If it cannot confirm the write, reopen the relevant entry before repeating it. Check the project is writable. Never delete observatory.json to resolve a connection issue.',
'Seven deliberate connection losses exercised automatic retry, View updated night and Try again. The test recovered the selected instrument. The original iPhone transport failure could not be independently reproduced.')

section('Manage observatories')
lesson('obs-manager','Choose a location or balcony',
'Tap the active tab to return to the header. Open Setup → Observatories. Save or cancel pending exposure edits first.',
'One location per site|A location holds the coordinates, elevation, time zone and sky brightness. Use Add for a new address. If you have two balconies at home, add the second to your existing location to share those details.',
'Keep your old measurements|After copying observatory.json, open the original location, Main balcony and Main position. Select the same telescope and mount as before. Your existing opening and logbook belong to this combination.',
'Upgrading a hand-edited site|If you added a site directly in config.json, copy its entry into the locations section of the new file with the same ID before launch. In Observatories, edit and save the site to retain it for future updates.',
'Milano, Lozio and Cavriglia are protected. The manager keeps Delete unavailable for these locations. Renaming a built-in location leaves its protection in place.')
lesson('obs-gps','Add a site by GPS or by hand',
'Tap Add under Location. Enter a distinct name, such as Turin observatory. Request GPS only when standing at the observing site.',
'Use current location|Tap to request a reading. Review accuracy and elevation. If location access is blocked, fill in the form by hand. A live reading can suggest the device zone when the offline map has no match.',
'Plan for a remote site|Enter decimal degrees, negative for south and west, and metres above sea level. Review the suggested time zone or type an IANA name. For Turin, try 45.0703°, 7.6869°, 239 m and Europe/Rome. The clock follows summer time.',
'Save the sky conditions|Set the Bortle class and tap Save location. To correct a value, select Edit. When a Moonless SQM reading is set in Setup, it takes precedence over the Bortle estimate. Clear it to use the class again.',
'The simulated GPS readings returned America/New_York for New York and Europe/Rome for Turin while the device stayed on Italian time. Check the zone near a border or coastline.')
lesson('obs-position','Add a second view from home',
'Choose the location first. Each balcony has its own list of tripod positions, so moving a few steps can give you a different sky opening.',
'Name the balcony|In the balcony section, tap Add. Enter a useful name such as West balcony. Tap Save balcony. Use Edit to rename the existing Main balcony after a familiar feature or direction.',
'Mark the tripod position|Select the balcony and tap Add in the position section. Choose a repeatable reference such as Window side. Tap Save position. Mark the tripod feet and note the leg extensions before measuring.',
'Copy a similar setup|Duplicate gives a similar position its own copy of the settings and opening. Take new measurements at the imaging lens. Even a small movement can change a nearby edge by several degrees.',
'The walkthrough added West balcony and Window side. Switching the active balcony changed the available positions without creating another geographic location.')
lesson('obs-setup','Match the opening to the telescope',
'In Observatories choose the location, balcony and position. Tap Use this position. Confirm the selected setup before planning.',
'Check the selectors|In Setup, choose the balcony and tripod position when those selectors appear. Select the telescope and mount. Tap View updated night. Check that the selected position is the one you measured.',
'Measure the opening|New locations start with a full sky. Open Balcony → Opening. Set Dimensions for straight edges or Measured for an irregular skyline. Add exclusions and tap Apply & replan. See pages 38 to 46.',
'Repeat for the wedge|Vespera Passenger in Alt/Az, DWARF Mini in Alt/Az and the same Mini in EQ each need a separate check. Switching positions changes the opening, edge observations and recorded integration for that setup.',
'At Window side the test saved lower limits of 12° for the Passenger, 23° for the Mini in Alt/Az and 34° in EQ. Another tripod position used 42° in EQ. Switching back recovered each value.')
lesson('obs-backup','Move an observatory to another device',
'Export one location when you want to move its balconies, positions, equipment profiles and observing records together. Keep the file private.',
'Export from the source|Choose the location and tap Export. Use Save JSON or Copy JSON. If file saving is unavailable, copy the complete text. It includes coordinates, brightness settings, openings, edge checks and the logbook.',
'Import at the destination|Open Observatories → Import. Choose the saved file or paste the full JSON. Tap Import as new. Check the new name, positions and logbook before using the imported setup.',
'Choose what to transfer|For one opening alone, use the profile controls on page 45. For a complete upgrade, keep the old project and follow page 3. Check shared camera settings and the selected filter on the destination device.',
'Import created Turin observatory (2) and kept the original. The copy retained the 34° lower limit for the Mini in EQ and two minutes in the logbook. Confirm the location before adding another entry.')
lesson('obs-delete','Duplicate or remove a setup',
'Use a duplicate to test a different arrangement. Export the location before deleting any part of it so you can recover its records.',
'Start a separate history|Select Duplicate beside the item you want to copy and give it a distinct name. Copied settings and openings provide a starting point. Logbook time and edge observations stay with the original.',
'Check the level|Deleting a position removes its own setups. Deleting a balcony also removes its positions. Deleting a custom location removes everything under it. Read the name and scope of the confirmation carefully.',
'Keep a usable setup|Cancel if the wrong item is shown. Each location needs a balcony and each balcony needs a position. Add a replacement first if you need to remove the last one. Built-in locations remain protected.',
'Cancel left Turin copy unchanged. After the test confirmed its deletion, Milano was selected again. Restore previous opening can undo a geometry change only. For a deleted location, import its backup.')


# Direct links for readers who need to set up a new location before planning.
related = {
    'launch-sky': 'obs-manager',
    'setup': 'obs-manager',
    'angles': 'obs-setup',
    'guard': 'obs-backup',
    'obs-manager': 'obs-gps',
    'obs-gps': 'exposure-mini',
    'obs-position': 'obs-setup',
    'obs-setup': 'angles',
    'obs-backup': 'guard',
    'obs-delete': 'obs-backup',
}
