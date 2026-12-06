"""The generated craft must match its own checks and the planner's delta-v needs."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dunabussard"))
import build_dunabussard as build
import plan_transfer as plan

CRAFT = (ROOT / "craft" / "Dunabussard.craft").read_text(encoding="utf-8")
CHECKS = json.loads((ROOT / "craft" / "Dunabussard-checks.json").read_text(encoding="utf-8"))


class Craft(unittest.TestCase):
    def test_structure(self):
        tree = build.parse(CRAFT)
        parts = tree.nodes("PART")
        self.assertEqual(len(parts), CHECKS["part_count"])
        self.assertEqual(tree.get("ship"), "Dunabussard")
        self.assertEqual(tree.get("vesselType"), "Probe")
        stages = {int(p.get("istg")) for p in parts if int(p.get("istg")) >= 0}
        self.assertEqual(stages, {0, 1, 2, 3, 4})
        names = [p.get("part").rsplit("_", 1)[0] for p in parts]
        self.assertEqual(names.count("parachuteSingle") + names.count("parachuteRadial"), 3)
        self.assertEqual(names.count("landingLeg1-2"), 4)
        self.assertIn("probeStackSmall", names)
        self.assertNotIn("mk1pod.v2", names)          # unmanned

    def test_every_window_is_covered_by_the_transfer_stage(self):
        system = plan.stock_system(0.0)
        windows, _ = plan.find_windows(system, "Kerbin", "Duna", 3)
        dv = CHECKS["ideal_vacuum_delta_v_m_s"]
        for w in windows:
            need = w.eject_dv + plan.ASSUMED["course_corrections"] + w.capture_circular_dv
            self.assertGreater(dv["transfer"], 1.15 * need, (w.depart_ut, need))
        self.assertGreater(dv["lander"], 2 * plan.ASSUMED["duna_landing_with_parachutes"])


if __name__ == "__main__":
    unittest.main()
