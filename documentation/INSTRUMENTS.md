# Instrument fields for balcony observing

Verified for the nine existing models on 17 December 2026. AstroScope reads the root `scope_data.json`. The full checkout has a second copy under `mobile_app` for older demos. The portable ZIP needs only the root file. Choose **Vespera Passenger** in Setup for the model Vaonis calls Passengers.

## Imaging field and mosaic

All angular fields are width × height in degrees. The rectangle represents a single deep-sky exposure at nominal sensor orientation. A field circle through its corners uses half the diagonal. The telescope's wide-angle finder has its own field and cannot be substituted for the imaging camera when checking the balcony.

| Model | Sensor | Output in pixels | Pixel pitch | Aperture / focal length | Native field | Mosaic preset |
| --- | --- | --- | ---: | --- | --- | --- |
| [Vaonis Vespera Passengers](https://vaonis.com/pages/vespera-passengers) | IMX585 | 2880 × 2160 | 2.9 μm | 50 / 200 mm | 2.40 × 1.80 | 4.16 × 4.16 |
| [Vespera Classic](https://vaonis.com/pages/compare?compare=stellina%2Cvespera%2Catlas-single) | IMX462 | 1920 × 1080 | 2.9 μm | 50 / 200 mm | 1.60 × 0.90 | 3.20 × 1.80 |
| [Vespera II](https://vaonis.com/products/vespera-2) | IMX585 | 3840 × 2160 | 2.9 μm | 50 / 250 mm | 2.50 × 1.40 | 4.33 × 2.43 |
| [Vespera Pro](https://vaonis.com/it/products/vespera-pro) | IMX676 | 3536 × 3536 | 2 μm | 50 / 250 mm | 1.60 × 1.60 | 4.18 × 2.45 |
| [Seestar S50](https://www.seestar.com/products/seestar-s50) | IMX462 | 1080 × 1920 | 2.9 μm | 50 / 250 mm | 0.73 × 1.29 | 1.46 × 2.58 |
| [Seestar S30](https://us.seestar.com/products/seestar-s30-all-in-one-smart-telescope) | IMX662 | 1080 × 1920 | 2.9 μm | 30 / 150 mm | 1.206 × 2.144 | 2.412 × 4.288 |
| [DWARF II](https://www.dwarflab.com/us/pages/astronomy-with-dwarf-3-smart-telescope) | IMX415 | 3840 × 2160 | 1.45 μm | 24 / 100 mm | 3.243 × 1.824 | Disabled |
| [DWARF 3](https://www.dwarflab.com/be/products/dwarf-3-smart-telescope) | IMX678 | 3840 × 2160 | 2 μm | 35 / 150 mm | 2.946 × 1.657 | 5.303 × 2.983 in EQ |
| [DWARF mini](https://www.dwarflab.com/it/products/dwarf-mini-smart-telescope) | IMX662 | 1920 × 1080 | 2.9 μm | 30 / 150 mm | 2.135 × 1.201 | 3.844 × 2.162 in EQ |

### What the numbers represent

- `sensor_size_mm` is the active imaging region for the selected output. Multiply each native output dimension by pixel pitch in μm and divide by 1000. The Passengers uses a 6.2 MP crop of the IMX585. Its [published imaging field](https://support.vaonis.com/portal/en/kb/articles/what-is-the-field-of-view-of-vespera-passengers) has 4:3 proportions. The model uses a 2880 × 2160 region of a 3840 × 2160 array. This gives an illuminated width of 8.352 mm. The Vespera II uses the wider output.
- The Vespera Pro entry refers to the original 250 mm instrument. Vaonis now redirects the original product page to the Pro 2. Seestar entries refer to the regular S30 and S50 with their portrait telephoto images.
- For the DWARF II, 3, mini and Seestar S30, manufacturers publish diagonals of 3.72°, 3.38°, 2.45° and 2.46°. Each rectangular dimension uses `2 × atan(tan(diagonal / 2) × pixels_on_axis / hypot(width_px, height_px))` in radians. Extra digits in JSON preserve the calculation. Real optical precision is limited by the published measurements, focus, distortion and crops. Check a single calibrated raw exposure to determine the footprint of a particular unit.
- The [mini finder](https://www.dwarflab.com/us/pages/product-compare) uses a separate OmniVision OS02K10 at 1920 × 1080 with a 50.59° diagonal. The corresponding ideal rectilinear approximation is 44.77° × 26.09°. A picture from the finder needs calibration, particularly near the edges. Allow for the physical separation of the two lenses when using nearby railings as references.
- Mosaic coverage varies with framing. Each preset represents one composition. Vaonis publishes the [Classic landscape option](https://vaonis.com/blogs/travel-journal/covalens-the-first-panorama-mode-ever-embedded-telescope) and a [square Passengers example](https://vaonis.com/blogs/travel-journal/capture-mega-mosaic-with-covalens-affinity-photo-and-telescopius-tutorial). Seestar presets assume two times the native span on each axis for [Star Framing](https://www.seestar.com/blogs/tutorial/use-star-framing-on-seestar). Verify the actual dimensions at capture. DWARF mini and 3 allow at most 1.8 times each axis in Astro Mosaic, with up to four tiles. The DWARF II manual does not specify a comparable automatic Astro Mosaic acquisition mode. Its group preset is disabled.
- A tiled planning estimate does not reproduce the proprietary motion of CovalENS or Star Framing. Test boundary clearance near obstructions. Stack rotation, rejected frames, dithering and cropping can reduce the usable final image.

## Mounts and exposure planning

`exposure_limits` gives the planning cap in seconds per individual frame for each mode. `max_exposure_sec` is the largest of the mode-specific values. The limits support planning and do not enumerate a device's exact menu choices. Firmware or alignment may impose shorter times. Confirm settings in the telescope's app. The separate comparison utility's generic ISO values are historical estimates and cannot be transferred directly to camera gain.

- **Vaonis** uses Alt/Az tracking. The planning cap is 15 s for Classic, Passengers and II, based on the [manual-target guidance](https://vaonis.com/blogs/travel-journal/how-to-catch-a-comet-with-the-vaonis-observation-stations). Many [catalog observations](https://support.vaonis.com/portal/en/kb/articles/how-to-take-and-use-a-dark) use 10 s. The Pro cap of 25 s follows its [documented dark-calibration range](https://vaonis.com/blogs/travel-journal/automatic-image-calibration-with-vespera-pro). These are working assumptions. Vaonis does not give a single universal hardware limit for those models in these guides.
- **Seestar** uses 30 s in Alt/Az and 60 s in EQ per [ZWO's EQ instructions](https://www.seestar.com/blogs/tutorial/how-to-switch-to-eq-mode-on-seestar-app).
- **DWARF** offers Alt/Az and EQ. The planning cap is a conservative 15 s for Alt/Az. The [DWARF II guide](https://help.dwarflab.com/docs/DWARF-2-User-Manual?locale=en&product=dwarf-2) also supports a 15 s planning value in EQ. The [mini manual](https://help.dwarflab.com/docs/DWARF-mini-Smart-Telescope-User-Manual?locale=en) and [DWARF 3 manual](https://help.dwarflab.com/docs/DWARF-3-Smart-Telescope-User-Manual-Part1-App-Interface-Introduction?locale=en) specify EQ for Astro Mosaic and exposures of 30 seconds or longer. Their scheduled-shooting sections give upper limits of 180 s for the mini and 120 s for DWARF 3 on supported firmware. Older versions can show shorter options.

## Verification

Run `python3 -S -m unittest tests.test_instruments` from the full desktop checkout. This checks active sensor dimensions, nominal fields, diagonals, focal ratios, mode changes, exposure bounds, output metadata and agreement between the two bundled catalogs. No external astronomy package is required.
