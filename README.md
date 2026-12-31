# Instrument Posture Solvers

> A posture and motion solver toolchain that lets anime / stylized characters **play instruments accurately**.
> Covers 4 instruments: piano / seated guitar / violin / seated bass.
> Everything is **pure local geometry** — no Blender dependency, no external services, runs standalone.

The Chinese version of this document is [README.zh.md](README.zh.md).

---

## The four solvers at a glance

| Instrument | DOF | Solver type | What the continuous DOF is | Main bottleneck |
|---|---|---|---|---|
| **Piano** | 1 | **Solve** | Bench height | Elbow geometry reachability |
| **Seated guitar** | 1 | **Solve** | Footstool height | Neck angle → left wrist compensation |
| **Violin** | 0 | **Check** | — (anatomy fixes the holding position) | Right bow arm crossing the body |
| **Seated bass** | 0 | **Check** | — (anatomy fixes the holding position) | Arm load vs. string length |

Two different call signatures, on purpose:

```text
r = solve(H, hl)           # piano / guitar: solves one unique parameter set
c = check_posture(H, hl)   # violin / bass: returns a feasible band + conflict notes
```

---

## Requirements

- **Python 3.9+**
- **Zero third-party dependencies** — standard library only (`math`, `os`, `sys`)
- No ffmpeg, no Blender, no network access, no GPU

---

## Quick start

Each solver is an independent module and can be run on its own:

```bash
python3 piano/solver.py           # piano: runs 7 character profiles
python3 guitar/guitar_solver.py   # guitar: posture + string choice + position scheduling
python3 violin/violin_solver.py   # violin: posture check + stop points + bow geometry
python3 bass/bass_solver.py       # bass: posture check + coverage + body displacement
python3 selftest.py               # one-shot self-check: verifies all key invariants (67 items)
```

### Calling it from Python

```python
from piano.solver import solve as piano_solve
from guitar.guitar_solver import solve_seated, plan_positions
from violin.violin_solver import check_posture, string_for, stop_point
from bass.bass_solver import check_posture as bass_check, body_shift

# Piano
r = piano_solve(H=1.70, hl=0.184)
print(r['bench_h'])          # seat surface height: 0.551 m
print(r['semi'])             # one hand spans 16 semitones (major ninth)

# Guitar
g = solve_seated(H=1.55, hl=0.158)
print(g['stool_h'])          # footstool height: 0.164 m
print(g['coverage'])         # fret count covered per position

# Violin
v = check_posture(H=1.70, hl=0.184)
print(v['bands'])            # feasible tilt band (15°, 30°)

# Bass
b = bass_check(H=1.70, hl=0.184, L=0.864)
print(b['coverage'][1])      # 34" first position covers only 2 frets
print(body_shift(1, 19, 0.864))   # body swing 30.4°, displacement 133 mm
```

---

## The shared exponential core

All stringed instruments share one formula and differ only in scale length `L`:

```
x(n) = L · (1 − 2^(−n/12))
```

| Instrument | L | Meaning |
|---|---|---|
| Guitar | 645 mm | nut → bridge |
| Bass | 864 mm | nut → bridge (34") |
| Violin | 328 mm | nut → bridge |
| Piano | — | key positions use a **white-key physical order lookup** (black and white keys have different widths, so a linear approximation is wrong) |

**Why `core.py` exists:** when the fourth instrument was added, three solvers had each grown their own copy of the exponential geometry and the anthropometric constants — over 40% duplication, plus a history of "one module missed a constant" bugs. Extracting the shared core means a new instrument only needs its instrument-specific part.

### The piano trap worth repeating

The average semitone spacing is **13.71 mm** (164.5 mm ÷ 12), **not** half a white key width (11.75 mm). E→F and B→C are a whole key wide. Using the wrong divisor silently overestimates the one-hand span by ~15%. See [CHANGELOG.md](CHANGELOG.md) for the full account.

---

## Calibration is a required step

The solvers split their coefficients into two groups:

- **Anthropometric coefficients** (`C_UA`, `C_FA`, `C_HL`, …) — general adult reference ratios, usable as-is
- **Calibration coefficients** (the per-instrument `Cal` classes) — **must be calibrated once for your own skeleton**

The most sensitive ones:

| Coefficient | Instrument | What it drives |
|---|---|---|
| `thumb_span = 1.15` | piano | thumb → little finger, relative to hand length (this is *not* the span across the strings) |
| `index_pinky = 0.70` | guitar / bass | index → little finger, relative to hand length (thumb excluded) |
| `bow_ext = 0.72` | violin | bow-arm extension factor — **uncalibrated, the least certain value in the suite** |
| `pivot_from_joint = 0.25` | bass | pivot point position, which directly sets the body displacement |

> **The anthropometric ratios in this repository are self-derived adult reference values. They have not been validated against any external anthropometric standard.**
> Getting `thumb_span` or `index_pinky` wrong overestimates the reach by roughly 40%, which means the coverage solver happily claims two more frets than the hand can actually play.

---

## Known limitations (honest list)

| Module | Status |
|---|---|
| Piano seated geometry, hand position solving | ✅ trustworthy |
| Piano hand bone-joint angle table | ✅ trustworthy (must be applied by hand) |
| Guitar fret geometry, string choice | ✅ trustworthy |
| Guitar position scheduling | ⚠️ **greedy baseline**, not an optimized fingering |
| Violin string choice, stop points, bow geometry | ✅ trustworthy |
| Violin bow-arm check | ⚠️ **order-of-magnitude screening only, uncalibrated** |
| Guitar `body_tilt` | ⚠️ guessed default value, needs calibration |
| Bone-joint tables for guitar / bass / violin | ❌ only piano has one |
| Right-hand actions (plucking, holding the bow) | ❌ not modeled |
| Position / hand shift transition animation | ❌ not modeled |
| Bass body-swing animation transition | ❌ not modeled (the displacement amount *is* given) |

---

## Hooking the output into Blender

Once `selftest.py` passes, the solver output can drive a rig directly:

| Output field | Drives what |
|---|---|
| `bench_h` / `stool_h` | the z of the bench / footstool object |
| `y_body` / `y_elbow` | the character root object's y, and the elbow IK target |
| `lean_deg` | pelvis pitch |
| `arm_swing_deg` | upper-arm local rotation |
| `note_lo` / `note_hi` | clamping of the fingertip IK target range |
| `stop_point()` / `key_center_x()` | the fingertip IK target's world position (**exact**) |

---

## External datasets and projects

Tools and datasets that are relevant to this problem — MANO hand parameters, PianoMotion10M, S2C, PIG, Automatic-Piano-Fingering, the VRChat creator documentation, and Blender MIDI motion add-ons — are **cited in the documentation only** (see [`docs/route-research/technical-route-research.md`](docs/route-research/technical-route-research.md) and the per-instrument notes).

**This repository distributes no model weights and no third-party data.** Anything that requires a download or a registration is described, not bundled.

---

## Self-check

```bash
python3 selftest.py
```

Verifies 67 invariants across the four solvers (reachability, coverage, geometry identities, and the corrected piano key positions). Exits non-zero if any check fails.

---

## Repository layout

```
instrument-posture-solvers/
├── README.md                         ← this file (English index)
├── README.zh.md                      ← Chinese version
├── CHANGELOG.md                      ← ★ which conclusions are trustworthy, which were fixed
├── core.py                           ← ★ shared core: exponential geometry + anthropometry + tunings
├── selftest.py                       ← one-shot self-check over 67 key invariants
├── docs/route-research/
│   └── technical-route-research.md  route landscape, Blender/VRChat/AI feasibility comparison,
│                                     VRChat engineering pitfalls, motion-capture dataset survey
├── piano/
│   ├── standard-piano-posture-blender.md  posture standard + bone-joint angle table + Blender script
│   ├── posture-solver-continuous.md       continuous solver principle + calibration workflow
│   └── solver.py                         the solver (pure geometry, runs standalone)
├── guitar/
│   ├── seated-guitar-posture-solver.md    exponential geometry + footstool derivation + position scheduling
│   └── guitar_solver.py
├── violin/
│   ├── violin-posture-solver.md           string choice + bow geometry + bow-arm check
│   └── violin_solver.py
└── bass/
    ├── seated-bass-posture-solver.md       long scale + body displacement model + arm load
    └── bass_solver.py
```

---

## One working principle

> **Give the solver everything geometry can decide; how the hands actually look is a manual job.**
> The solver answers "where the body and arms go", not "whether the hands look good".

---

## License

MIT — see [LICENSE](LICENSE).

Copyright (c) 2026 kimfirefly
