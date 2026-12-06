"""Duna descents against the fake KSP (tests/fake_ksp.py).

The real Mission.descend() runs unchanged: entry at 58 km, parachute armed by
staging, coast / brake / final modes, touchdown. The air model is fitted to
flight 4 (06.12.2026); the replay test keeps that fit honest.
"""
import contextlib
import io
import math
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dunabussard"))
import fake_ksp as fk
import autopilot as ap


def fly(chute_from_autopilot=True, **options):
    """Run descend(). chute_from_autopilot=False keeps the craft's deployAltitude
    by hiding the field from prepare_parachutes (to compare with flight 4)."""
    sim = fk.duna_entry(**options)
    if not chute_from_autopilot:
        for part in sim.vessel.parts.all:
            for module in part.modules:
                module.field_list = [f for f in module.field_list if f.name != "deployAltitude"]
    events = []
    mission = ap.Mission(fk.Conn(sim))
    mission.emit = lambda event, **fields: events.append((event, fields))
    error = None
    with fk.simulated_time(ap, sim), contextlib.redirect_stdout(io.StringIO()):
        try:
            mission.descend()
        except ap.FlightError as exc:
            error = exc
    return sim, events, error


def entry_from_orbit(apoapsis, periapsis, altitude=58_000.0):
    """Speed and vertical speed at `altitude` on the way down (vis-viva)."""
    mu, radius = fk.DUNA["gravitational_parameter"], fk.DUNA["equatorial_radius"]
    ra, rp, r = radius + apoapsis, radius + periapsis, radius + altitude
    a = (ra + rp) / 2
    speed = math.sqrt(mu * (2 / r - 1 / a))
    h = math.sqrt(mu * 2 * ra * rp / (ra + rp))        # angular momentum
    horizontal = h / r
    return speed, -math.sqrt(max(0.0, speed ** 2 - horizontal ** 2))


def modes(events):
    return {f["mode"]: f for e, f in events if e == "descent_mode" and "speed" in f}


class DunaDescentSimTests(unittest.TestCase):
    def assertLanded(self, sim, error):
        v = sim.vessel
        self.assertIsNone(error, repr(error))
        self.assertIsNone(v.crashed)
        self.assertTrue(v.landed)
        self.assertLess(v.touchdown["vertical"], 3.0)

    def test_replay_of_flight_4(self):
        """Stock 1000 m chute, flat 2,300 m: flight 4 braked at 7,990 m / 480 m/s,
        handed over at 1,338 m / 205 m/s, used 167 kg, touched down at 0.7 m/s."""
        sim, events, error = fly(chute_from_autopilot=False, terrain=fk.flat(2300))
        self.assertLanded(sim, error)
        m = modes(events)
        self.assertAlmostEqual(m["brake"]["altitude"], 7990, delta=100)
        self.assertAlmostEqual(m["brake"]["speed"], 480, delta=60)
        self.assertAlmostEqual(m["final"]["altitude"], 1338, delta=200)
        self.assertAlmostEqual(m["final"]["speed"], 205, delta=30)
        self.assertAlmostEqual(980 - sim.vessel.fuel, 167, delta=20)

    def test_late_chute_crashes_without_the_fix(self):
        """Why CHUTE_DEPLOY_ALTITUDE exists: opened at 500 m the lander turns too late."""
        sim, _, _ = fly(chute_from_autopilot=False, terrain=fk.flat(2300), chute_deploy_altitude=500)
        self.assertIsNotNone(sim.vessel.crashed)

    def test_autopilot_opens_the_chute_at_2500_m(self):
        sim, events, error = fly(terrain=fk.flat(2300))
        self.assertLanded(sim, error)
        self.assertEqual(sim.vessel.chute_deploy_altitude, ap.CHUTE_DEPLOY_ALTITUDE)
        self.assertLess(modes(events)["final"]["speed"], 100)
        self.assertLess(980 - sim.vessel.fuel, 250)

    def test_alignment_error_is_logged(self):
        _, events, _ = fly(terrain=fk.flat(2300))
        errors = [f["alignment_error"] for e, f in events
                  if e == "telemetry" and f.get("alignment_error") is not None]
        self.assertTrue(errors)
        self.assertGreater(max(errors), 90)    # nose-first in the thick air

    def test_monte_carlo_entries_and_terrain(self):
        """Entries from real deorbit orbits: apoapsis 100-300 km (capture
        aims at 300 km), periapsis -20..+20 km (deorbit aims at 10 km)."""
        rng = random.Random(1206)
        for run in range(10):
            speed, vertical = entry_from_orbit(rng.uniform(100e3, 300e3), rng.uniform(-20e3, 20e3))
            options = dict(terrain=fk.flat(rng.uniform(0, 6000)), speed=speed, vertical_speed=vertical,
                           fuel=rng.uniform(700, 980), turn_rate_deg=rng.uniform(5, 20),
                           aero_limit=rng.choice([500.0, 2000.0, 8000.0, None]))
            with self.subTest(run=run, **{k: (round(v) if isinstance(v, float) else v)
                                          for k, v in options.items() if k != "terrain"}):
                sim, _, error = fly(**options)
                self.assertLanded(sim, error)

if __name__ == "__main__":
    unittest.main()
