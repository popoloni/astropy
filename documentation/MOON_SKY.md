# How moonlight changes an exposure estimate

The Moon can brighten the sky even when a balcony wall hides it. Scattering takes place in the air above the site. Its effect depends on how high the Moon and the target are, how much of the Moon is lit, and how far the target is from it on the sky.

In **Targets**, the amber intervals flag potential Moon interference. Open **Exposure and panels** for the estimated change in integration time. See [how to enter a moonless sky reading](EXPOSURE.md) to avoid counting the same moonlight twice.

For example, consider a half-lit Moon 30° above the horizon and a target at the zenith. With the reference conditions below, the Moon adds about 99 nanoLamberts (nL). A moonless sky of 21.587 mag/arcsec² contributes about 79 nL. The combined brightness is therefore about 178 nL or 20.70 mag/arcsec². This gives **2.26 times the moonless background**. It takes approximately 2.26 times as long to reach the same signal-to-noise ratio when sky noise dominates and the target signal is unchanged. For a brighter city sky the same 99 nL makes a smaller fractional difference. Sensor noise and filters can also change the time ratio.

## Inputs and units

The calculation in [moon_sky.py](../astronomy/moon_sky.py) follows Krisciunas & Schaefer (1991), [*A Model of the Brightness of Moonlight*](https://articles.adsabs.harvard.edu/pdf/1991PASP..103.1033K), PASP 103, 1033–1039, [doi:10.1086/132921](https://doi.org/10.1086/132921).

- Use the illuminated fraction from `calculate_moon_illumination` between 0 and 1. Half illuminated corresponds to a phase angle of 90°. At full Moon the fraction is 1 and the phase angle is 0°.
- Use observer-relative altitudes and the angular distance between the Moon and the target, all in degrees, at the same instant.
- The default V-band extinction of 0.172 mag per airmass reproduces the paper's Table 2 reference conditions. Local extinction depends on the atmosphere. A Bortle class alone cannot determine it.
- `moon_nl` returns the **additional** V-band brightness in linear units. Add this to the moonless background for the target direction. A sky reading taken with the Moon already up can count its contribution twice.

Equations 1–3 convert between units, scale the zenith background to the target direction and approximate airmass. Given zenith brightness B in nL and target airmass X, the paper's moonless value is B × X × 10^(-0.4 k (X − 1)), where k is extinction. Equations 15 and 17–21 compute the extra scattered moonlight. The combined brightness in magnitudes follows by applying `nl_to_mag` to the sum. A smaller magnitude means a brighter sky.

## Validation and limits

Run `python3 -S -m unittest -v tests.test_moon_sky` from the project directory. The checks use the Python standard library.

| Check | Result |
| --- | --- |
| Table 2, eight model examples spanning phase angles of 30°–120° and separations of 5°–120° | Each matches within 0.5 nL and 0.005 mag/arcsec², the precision of the printed values. |
| Table 1, all eight measurements on 4 January 1991 at the site's measured k = 0.116 | The root mean square of (observed − predicted) / observed is 23.0%. The largest absolute fractional difference is about 38%. |
| Boundary cases | The tests cover the horizon, new and full Moon, small separations, invalid inputs and zero extinction. |

The observations come from the original study. The comparison checks the model against real data from that study. It does not establish accuracy for a particular balcony, filter, camera or total integration time. The paper reports 8–23% scatter across its datasets and warns of greater uncertainty near the horizon.

The implementation follows the paper's small-angle law below 10° and its wider-angle law from 10° onward. The two fits differ slightly at the boundary. Within 0.25° the calculation holds the separation at 0.25° to avoid a singularity. A target on the lunar disk is unsuitable for deep-sky imaging. For phase angles below 7° the code interpolates the paper's suggested opposition enhancement linearly, reaching 35% at full Moon. An unilluminated Moon or a Moon or target at or below the horizon returns zero. The model omits eclipses, changing lunar distance, clouds, direct glare and spatial variations in local light pollution. Its V-band prediction is a broadband reference. Narrowband performance depends on the actual passband and source spectrum.
