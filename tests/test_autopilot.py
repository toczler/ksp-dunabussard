"""Offline tests of the autopilot's decisions: no game connection."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dunabussard"))
import autopilot as ap
from autopilot import State

DUNA_MU, DUNA_R = 3.0136321e11, 320_000.0


class Phases(unittest.TestCase):
    def phase(self, *args, **kw):
        return ap.mission_phase(State(*args, **kw))

    def test_whole_mission_in_order(self):
        self.assertEqual(self.phase("Kerbin", "pre_launch", 6, -600_000, 1.0), "launch")
        self.assertEqual(self.phase("Kerbin", "orbiting", 3, 81_000, .01), "eject")
        self.assertEqual(self.phase("Kerbin", "orbiting", 2, 81_000, .01), "eject")
        self.assertEqual(self.phase("Kerbin", "escaping", 2, 80_000, 1.3, leaving=True), "depart")
        self.assertEqual(self.phase("Sun", "escaping", 2, 1.3e10, .2), "cruise")
        self.assertEqual(self.phase("Duna", "escaping", 2, 80_000, 1.5), "capture")
        self.assertEqual(self.phase("Duna", "orbiting", 2, 78_000, .3), "duna_orbit")
        self.assertEqual(self.phase("Duna", "orbiting", 1, 78_000, .3), "deorbit")
        self.assertEqual(self.phase("Duna", "orbiting", 0, 10_000, .4), "descent")
        self.assertEqual(self.phase("Duna", "flying", 0, -300_000, .9), "descent")
        self.assertEqual(self.phase("Duna", "landed", 0, -300_000, .9), "landed")

    def test_hyperbola_without_next_patch_is_departure(self):
        # Flight 3: kRPC had no next patch for a moment after the save.
        self.assertEqual(self.phase("Kerbin", "escaping", 2, 92_000, 1.06, leaving=False), "depart")

    def test_mun_flyby_on_the_way_out_is_departure(self):
        self.assertEqual(self.phase("Mun", "escaping", 2, 157_000, 6.6), "depart")

    def test_elliptic_orbit_that_leaves_kerbin_is_departure(self):
        self.assertEqual(self.phase("Kerbin", "orbiting", 2, 80_000, .98, leaving=True), "depart")

    def test_states_without_automatic_continuation(self):
        for args in (("Kerbin", "flying", 5, -500_000, .9),         # ascent interrupted
                     ("Kerbin", "sub_orbital", 2, 30_000, .2),      # parking orbit too low
                     ("Kerbin", "landed", 6, -600_000, 1.0),        # rolled out but not pre_launch
                     ("Duna", "sub_orbital", 2, 20_000, .1),        # transfer stage in the air
                     ("Sun", "orbiting", 1, 1e10, .1)):              # lander alone in space
            with self.assertRaises(ap.FlightError, msg=args):
                self.phase(*args)

    def test_goals(self):
        self.assertTrue(ap.should_stop("orbit", "eject"))
        self.assertFalse(ap.should_stop("orbit", "launch"))
        self.assertTrue(ap.should_stop("eject", "cruise"))
        self.assertFalse(ap.should_stop("arrive", "capture"))
        self.assertTrue(ap.should_stop("arrive", "deorbit"))
        self.assertFalse(ap.should_stop("land", "deorbit"))
        self.assertTrue(ap.should_stop("land", "landed"))
        # A falling lander is always flown, whatever the goal.
        for goal in ap.GOAL_STOP:
            self.assertFalse(ap.should_stop(goal, "descent"))


class Warp(unittest.TestCase):
    def test_long_waits_use_the_highest_rate(self):
        self.assertEqual(ap.warp_factor_for(194 * 21600, .2), 7)
        self.assertEqual(ap.warp_factor_for(194 * 21600, .2, maximum=4), 4)

    def test_close_to_the_target_slows_down(self):
        self.assertEqual(ap.warp_factor_for(3, .2), 0)
        self.assertEqual(ap.warp_factor_for(40, .2), 1)
        self.assertEqual(ap.warp_factor_for(60_000, .2), 6)


class Burns(unittest.TestCase):
    def test_capture_to_300_km_from_hyperbola(self):
        rp = DUNA_R + 80_000
        v_inf = 891.0
        sma = -DUNA_MU / v_inf ** 2
        dv = ap.capture_delta_v(DUNA_MU, rp, sma, DUNA_R + 300_000)
        self.assertLess(dv, 0)
        self.assertTrue(400 < -dv < 700, dv)

    def test_deorbit_lowers_periapsis_cheaply(self):
        ra, rp = DUNA_R + 300_000, DUNA_R + 80_000
        dv = ap.deorbit_delta_v(DUNA_MU, ra, (ra + rp) / 2, DUNA_R + 10_000)
        self.assertTrue(-60 < dv < -20, dv)
        # Check with vis-viva: the new orbit really has the wanted periapsis.
        v_new = math.sqrt(DUNA_MU * (2 / ra - 1 / ((ra + rp) / 2))) + dv
        sma_new = 1 / (2 / ra - v_new ** 2 / DUNA_MU)
        self.assertAlmostEqual(2 * sma_new - ra, DUNA_R + 10_000, delta=1)

    def test_deorbit_target_above_burn_point_is_refused(self):
        with self.assertRaises(ap.FlightError):
            ap.deorbit_delta_v(DUNA_MU, DUNA_R + 100_000, DUNA_R + 90_000, DUNA_R + 200_000)

    def test_transfer_stage_covers_ejection_corrections_and_capture(self):
        # Masses from craft/Dunabussard-checks.json: lander 2.495 t, transfer 5.115 t (4 t fuel).
        dv = ap.rocket_delta_v(7.61, 4.0, 345)
        self.assertGreater(dv, 1055 + 100 + 652 + 300)


class BurnPrecision(unittest.TestCase):
    def test_small_corrections_are_flown_almost_completely(self):
        self.assertLessEqual(ap.burn_tolerance(.8), .05)
        self.assertLess(ap.burn_tolerance(7.2), .2)
        self.assertEqual(ap.burn_tolerance(1100), .5)   # big burns: as before

    def test_direction_swing_at_the_end_is_not_a_fault(self):
        # 06.12.2026: 4.3 m/s correction, alignment 10.4° off near its end.
        self.assertTrue(ap.residual_is_noise(.4, 4.3))
        self.assertFalse(ap.residual_is_noise(3.0, 4.3))
        self.assertFalse(ap.residual_is_noise(200, 1030))   # real problem mid-burn
        self.assertTrue(ap.residual_is_noise(90, 1030))


class CourseSearch(unittest.TestCase):
    def test_moon_flyby_is_avoided(self):
        # Flight 2, 06.12.2026: in the band, but through Ike's sphere first.
        clean = ap.Course(periapsis=80_000, v_inf=900, time_to_go=30 * 21600)
        through_ike = ap.Course(periapsis=80_000, v_inf=900, time_to_go=30 * 21600, flyby="Ike")
        self.assertGreater(ap.course_cost(through_ike, 0), ap.course_cost(clean, 5) + 50)

    def test_capture_cost_matches_the_game(self):
        # 06.12.2026, Duna arrival: v_inf 2,130 m/s, periapsis 66 km, the game's
        # capture to 80 x 300 km needed 1,489 m/s. The planned transfer: v_inf 891 m/s.
        fast = ap.course_cost(ap.Course(periapsis=66_252, v_inf=2130), 0)
        self.assertAlmostEqual(fast, 1489, delta=15)
        planned = ap.course_cost(ap.Course(periapsis=80_000, v_inf=891), 0)
        self.assertTrue(400 < planned < 700, planned)

    def test_early_fast_encounter_loses_against_the_planned_near_miss(self):
        fast_hit = ap.Course(periapsis=80_000, v_inf=2130)
        slow_miss = ap.Course(miss=5e7, v_inf=891, time_to_go=200 * 21600)
        self.assertLess(ap.course_cost(slow_miss, 1055), ap.course_cost(fast_hit, 1110))

    def test_periapsis_outside_the_band_costs_extra(self):
        inside = ap.course_cost(ap.Course(periapsis=100_000, v_inf=900), 0)
        impact = ap.course_cost(ap.Course(periapsis=-200_000, v_inf=900), 0)
        far = ap.course_cost(ap.Course(periapsis=3_000_000, v_inf=900), 0)
        self.assertLess(inside, impact)
        self.assertLess(inside, far)
        # Inside the band the exact height hardly matters (no burn to chase 80 km).
        self.assertLess(abs(inside - ap.course_cost(ap.Course(periapsis=80_000, v_inf=900), 0)), 15)

    def test_correcting_a_near_miss_early_pays_off(self):
        # 06.12.2026: at weight x1 a 1 m/s correction looked exactly as good as
        # none, and the search never left 0 m/s with a 228,000 km miss.
        ttg = 260 * 21600
        miss = ap.Course(miss=2.28e8, v_inf=835, time_to_go=ttg)
        for dv in (1.0, 20.0):
            better = ap.Course(miss=2.28e8 - dv * ttg, v_inf=835, time_to_go=ttg)
            self.assertLess(ap.course_cost(better, dv), ap.course_cost(miss, 0))

    def test_grazing_encounter_costs_about_the_same_as_grazing_miss(self):
        ttg, soi = 100 * 21600, 47_921_949
        graze_in = ap.course_cost(ap.Course(periapsis=soi - 400_000, v_inf=835, time_to_go=ttg), 0)
        graze_out = ap.course_cost(ap.Course(miss=soi, v_inf=835, time_to_go=ttg), 0)
        self.assertLess(abs(graze_in - graze_out), 5)

    def test_too_low_is_penalised_even_far_from_duna(self):
        ttg = 20 * 21600
        low = ap.course_cost(ap.Course(periapsis=48_000, v_inf=893, time_to_go=ttg), .8)
        high = ap.course_cost(ap.Course(periapsis=827_000, v_inf=893, time_to_go=ttg), 0)
        inside = ap.course_cost(ap.Course(periapsis=70_000, v_inf=893, time_to_go=ttg), 1.0)
        self.assertLess(inside, low)
        self.assertGreater(low - inside, 10)

    def test_no_course_is_infinitely_bad(self):
        self.assertEqual(ap.course_cost(None, 0), math.inf)

    def test_compass_search_finds_a_shifted_minimum(self):
        target = (12.4, -37.0, 3.2)
        f = lambda x: sum((a - b) ** 2 for a, b in zip(x, target))
        x, score, evals = ap.compass_search(f, (0, 0, 0), (50, 20, 5, 1, .2), max_evals=600)
        self.assertLess(score, .1)
        self.assertLessEqual(evals, 600)

    def test_compass_search_with_per_axis_steps(self):
        f = lambda x: ((x[0] - 1234) / 100) ** 2 + (x[1] - 7.5) ** 2
        x, score, _ = ap.compass_search(f, (1000, 0), [(100, 5), (10, 1), (1, .1)])
        self.assertAlmostEqual(x[0], 1234, delta=1)
        self.assertAlmostEqual(x[1], 7.5, delta=.1)

    def test_compass_search_respects_the_budget(self):
        calls = []
        f = lambda x: calls.append(x) or -x[0]     # never converges
        ap.compass_search(f, (0,), (1,), max_evals=25)
        self.assertEqual(len(calls), 25)


class Landing(unittest.TestCase):
    def test_braking_follows_the_sink_rate_not_the_orbital_speed(self):
        a, g = 60 / 2.4, 2.94
        # 06.12.2026 entry: 36.5 km, 986 m/s mostly horizontal. Old rule braked here.
        self.assertFalse(ap.braking_needed(36_500, 986, -230, a, g))
        self.assertTrue(ap.braking_needed(4_000, 600, -500, a, g))   # falling fast, low
        self.assertTrue(ap.braking_needed(7_000, 450, -100, a, g))   # hard limit below 8 km
        self.assertFalse(ap.braking_needed(500, 40, -40, a, g))      # under parachutes
        self.assertTrue(ap.braking_needed(10_000, 200, -150, 2.0, g))  # engine too weak

    def test_touchdown_controller_under_parachutes(self):
        g, a = 2.94, 25.0
        # High up and slow under the canopy: engine stays off.
        _, throttle = ap.descent_command(2000, (-15, 0, 0), g, a)
        self.assertEqual(throttle, 0)
        # Near the ground still at 15 m/s: brake.
        direction, throttle = ap.descent_command(30, (-15, 0, 0), g, a)
        self.assertGreater(throttle, .1)
        self.assertGreater(direction[0], 0)

    def test_parachutes_are_armed_on_abort_only_when_falling_at_duna(self):
        self.assertTrue(ap.should_arm_chute_on_abort("Duna", 1, "sub_orbital"))
        self.assertTrue(ap.should_arm_chute_on_abort("Duna", 1, "flying"))
        self.assertFalse(ap.should_arm_chute_on_abort("Duna", 1, "landed"))
        self.assertFalse(ap.should_arm_chute_on_abort("Duna", 2, "orbiting"))
        self.assertFalse(ap.should_arm_chute_on_abort("Kerbin", 1, "flying"))

    def test_staging_rules_of_the_ascent(self):
        self.assertFalse(ap.booster_separation_ready(.05, 12_000, 4000))
        self.assertTrue(ap.booster_separation_ready(.05, 16_000, 4000))
        self.assertFalse(ap.fairing_jettison_ready(45_000, 900))
        self.assertTrue(ap.fairing_jettison_ready(61_000, 10))


if __name__ == "__main__":
    unittest.main()


class MoonOnTheWay(unittest.TestCase):
    @staticmethod
    def chain(*names):
        from types import SimpleNamespace as NS
        orbit = None
        for name in reversed(names):
            orbit = NS(body=NS(name=name), next_orbit=orbit)
        return orbit

    def test_flights(self):
        moon = ap.Mission.moon_on_the_way
        self.assertIsNone(moon(self.chain("Kerbin", "Sun", "Duna")))
        self.assertEqual(moon(self.chain("Kerbin", "Mun", "Kerbin", "Sun")), "Mun")   # flight 3
        self.assertEqual(moon(self.chain("Sun", "Duna", "Ike", "Duna")), "Ike")       # flight 2
        self.assertIsNone(moon(self.chain("Mun", "Kerbin", "Sun")))   # already inside it
        self.assertIsNone(moon(self.chain("Duna")))


class FinalApproach(unittest.TestCase):
    def test_flight_3_sink_rate(self):
        # Flight 3 telemetry, lander ~38.7 m/s^2 thrust, Duna g 2.94.
        self.assertFalse(ap.final_approach_needed(1881, 224, -133, 38.7, 2.94))
        self.assertTrue(ap.final_approach_needed(645, 194, -130, 38.7, 2.94))   # was missed
        self.assertTrue(ap.final_approach_needed(850, 205, -130, 38.7, 2.94))

    def test_brake_start_is_not_final(self):
        self.assertFalse(ap.final_approach_needed(7990, 504, -133, 38.7, 2.94))

    def test_slow_or_low(self):
        self.assertTrue(ap.final_approach_needed(2000, 45, -40, 38.7, 2.94))
        self.assertTrue(ap.final_approach_needed(250, 80, -5, 38.7, 2.94))


class TurningThrottle(unittest.TestCase):
    def test_scaled_by_pointing_error(self):
        self.assertEqual(ap.turning_throttle(1.0, 10), 1.0)
        self.assertAlmostEqual(ap.turning_throttle(1.0, 60), .5)
        self.assertGreater(ap.turning_throttle(1.0, 45), .5)   # flight 3 handover
        self.assertEqual(ap.turning_throttle(1.0, 120), .05)  # pushing the wrong way
