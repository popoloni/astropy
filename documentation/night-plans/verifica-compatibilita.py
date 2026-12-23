"""Confronto offline AstroScope / editor Android. Non invia né salva piani."""

import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
PLANNER = ROOT.parents[1]
RANGES = PLANNER.parent / "dwarflab/resources/com.convergence.dwarflab.apk/assets/params_range.json"
MINI = "dwarf_mini"
PASSENGER = "vespera_passenger"
# Singularity 1.40.7: StellinaCameraInfo.vespera1ed e MosaicMeasureHelper.
MAX_AREA = 2.3896 * 1.7922 * 4
MIN_SECONDS = {MINI: 600, PASSENGER: 300}


def mini_options():
    if not RANGES.is_file():
        from analysis.plan_export import SHUTTER
        print("APK non disponibile: uso profilo interno, non confronto indipendente.")
        return SHUTTER, list(range(40, 241, 10))
    ranges = json.loads(RANGES.read_text(encoding="utf-8"))

    def tele(key):
        row, = (r for r in ranges[key] if (r["deviceId"], r["cameraId"]) == (4, 0))
        return row["values"]

    names = {r["value"]: r["name"] for r in ranges["expValues"]}
    return {float(names[i]): i for i in tele("expRange")}, tele("gainRange")


def compare(scope, details):
    from astronomy.celestial import calculate_sun_position
    from astronomy.visibility import panel_plan
    from config import exposure, session
    from mobile_app.ios_app import calculate

    q = dict(location="milano", scope=scope, position="main", mount="altaz",
             date="2026-12-17", twilight="civil", frame=10, overhead=120,
             multi="1", dedup="1")
    plan = calculate(q)
    print(f"\n{plan['scopeId']} | {plan['date']} | {plan['timezone']} | "
          f"{plan['start']} – {plan['end']}")
    with session.selection(q, active=True):
        if scope == MINI:
            shutters, gains = mini_options()
            print("Posa (s) → indice:", shutters, "\nGain:", gains)
            frame = session.imaging_options({}, session.SCOPES[scope], "altaz", {"frame": 7})["frame"]
            gain = exposure._camera(scope, {"gain": 65})["gain"]
            print(f"AstroScope accetta {frame:g} s e gain {gain}; presenti nelle liste Mini:",
                  frame in shutters, gain in gains)
        else:
            field = panel_plan("4.16°x4.16°")["field"]
            print(f"Campo AstroScope: {field}°; lato quadrato limite editor: {math.sqrt(MAX_AREA):.5f}°; "
                  f"scarto area: {100 * (field[0] * field[1] / MAX_AREA - 1):+.3f}%")
        print(f"{'Strategia':24}  slot  <{MIN_SECONDS[scope]}s  sole*  unione")
        for strategy, slots in plan["schedules"].items():
            short = bright = flagged = 0
            examples = []
            for start, end, local_start, local_end, name, _ in slots:
                # Lo slot mobile è arrotondato a 7 decimali di minuto.
                seconds = round((end - start) * 60, 3)
                too_short = seconds < MIN_SECONDS[scope]
                sun = None
                if scope == PASSENGER:
                    endpoints = (datetime.fromtimestamp(plan["startUTC"] + 60 * x, timezone.utc)
                                 for x in (start, end))
                    sun = max(calculate_sun_position(t)[0] for t in endpoints)
                too_bright = sun is not None and sun > -9.5
                short += too_short
                bright += too_bright
                if too_short or too_bright:
                    flagged += 1
                    if details:
                        reason = f"Sole {sun:.2f}°" if too_bright else ""
                        examples.append(f"  {local_start} – {local_end}  {seconds:g} s  {name}  {reason}")
            print(f"{strategy:24} {len(slots):5} {short:6} {bright if scope == PASSENGER else '–':>6} {flagged:7}")
            for example in examples:
                print(example.rstrip())
    print("* Solo Passenger: Sole geometrico AstroScope > −9,5° a un estremo; "
          "stima, non simulazione esatta dell'editor. Nessun test firmware.")


def main():
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(PLANNER))
    from config import session

    # Stesso profilo iniziale anche su un clone con un registro personale.
    with patch.object(session, "read_store", side_effect=lambda: dict(version=1, revision=0, setups={})):
        for scope in (MINI, PASSENGER):
            compare(scope, "--dettagli" in sys.argv[1:])


if __name__ == "__main__":
    main()
