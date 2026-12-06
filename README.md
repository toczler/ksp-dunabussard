# Dunabussard – unmanned mission to Duna (Kerbal Space Program)

*Deutsch: [README.de.md](README.de.md)*

The follow-up to [Munfalke 1](https://github.com/toczler/ksp-munfalke), which
flies to the Mun and back. **Dunabussard** is a probe for Duna, the first planet:
its own rocket and a kRPC autopilot, built step by step.

| Step | Status |
|---|---|
| 1. **Transfer planner** – when to launch, how much delta-v | ✅ this release |
| 2. Rocket design (delta-v budget below) | planned |
| 3. Autopilot: launch, ejection, course correction, capture | planned |
| 4. Landing with parachutes | planned |

## Transfer planner

Interplanetary flights only work in **transfer windows**, when the planets are in
the right position – for Kerbin → Duna about every 910 days. The planner finds
the next windows and the delta-v needed for each burn.

```sh
pip install -r requirements.txt     # kRPC client 0.6.0
python dunabussard/plan_transfer.py              # live: reads the running game (read-only)
python dunabussard/plan_transfer.py --budget     # plus delta-v budget for the rocket
python dunabussard/plan_transfer.py --offline --ut 0   # stock values, no game needed
python dunabussard/plan_transfer.py --from Duna --to Kerbin   # the way back
```

With the game running it reads the current time and the planets' orbits through
[kRPC](https://krpc.github.io/krpc/) (KSP 1.12.5, server 0.6.0) – it never controls
anything. Example output:

```
Window 1
  Depart   Year 1, Day 231 05:17   (in 194 days)
  Arrive   Year 2, Day 75 04:48   (flight 270 days)
  Phase angle at departure: 38.4° (Duna ahead of Kerbin if positive)
  Ejection from low Kerbin orbit: 1,055 m/s   (v∞ 854 m/s)
  Capture at Duna: 652 m/s to low circular orbit, 293 m/s to a wide ellipse   (v∞ 891 m/s)
  Total (ejection + low orbit): 1,707 m/s
```

How it works: the planets are propagated with Kepler's equation from their
orbital elements, each departure/flight-time pair is solved as a Lambert problem
(universal variables), and the cheapest pair around each Hohmann estimate is
refined (a "porkchop" search). Ejection and capture assume a low circular orbit
(80 km at Kerbin, 60 km at Duna); `--origin-alt` / `--target-alt` change that.

### Delta-v budget (first window, `--budget`)

| Profile | Total | After reaching Kerbin orbit |
|---|---|---|
| Orbiter (Duna orbit) | ~5,200 m/s | ~1,800 m/s |
| Orbiter with aerobraking | ~4,600 m/s | ~1,200 m/s |
| Lander, one way | ~5,500 m/s | ~2,100 m/s |
| Lander + return | ~7,700 m/s | ~4,300 m/s |

Launch (3,400 m/s), landing and ascent are typical stock figures; ejection and
capture are computed. Plan 10–15 % reserve.

## Tests

```sh
python -m unittest discover -s tests     # 17 offline tests, no game needed
```

The Lambert solver is checked against known orbits, the planner against the
published stock figures for Duna; live game data and stock values give the same windows.

## Notes

Kerbal Space Program is a trademark of Take-Two Interactive; this is an unofficial
fan project. Made by **Toczler** with AI assistance (Claude). License: [MIT](LICENSE).
