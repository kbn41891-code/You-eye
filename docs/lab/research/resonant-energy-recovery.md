# Research project: multi-resonant energy recovery (QER-X Stage 1)

> **Stage 2 is under way as QER-X** (creator's directive, 12 Dec): `docs/lab/research/qer-x/README.md`. This page is
> the Stage 1 record and stays as it was (baseline commit `249a7d7`); the strong-coupling section below was added
> just before the directive and is counted as Stage 2 work (Divisions C and E).

Started 2026-12-12 at the creator's request, from a design note proposing "a multi-resonant
magnetoelectric-piezoelectric energy recovery system with adaptive phase synchronization".

**Status: stages 1 and 2 of 6 done. Simulation and literature only: nothing here has been measured.**

## The question

Can several coupled resonators, magnetostrictive and piezoelectric conversion, and extraction electronics that
switch at the right moment in each cycle turn a **larger fraction** of the supplied energy into electricity than
the best single technique? This is about efficiency, not about creating energy: every check in the lab enforces
that no configuration puts out more than goes in.

## What the cited evidence says (each source checked 2026-12-12)

| Claim in the design note | Source | Checked | What it actually compares |
|---|---|---|---|
| 2:1 internal resonance: +300 % bandwidth, +100 % harvested power | Sensors 22, 7657 (2022), doi:10.3390/s22197657 | Abstract confirms, not retracted | The **same device** away from internal resonance, at "a realistic excitation amplitude". Not compared with an optimally tuned linear harvester of the same mass |
| Follow-up with two internal resonances (2:1:2, three oscillators) | Micromachines 16, 23 (2024), doi:10.3390/mi16010023 | Abstract confirms | Simulation plus experiment; reports a figure of merit, not efficiency |
| Dual-resonance device: 1.53 mW at 50 Hz while a second mode senses at 185 Hz | Advanced Science (2025), doi:10.1002/advs.202508149 | Abstract confirms | 1.53 mW RMS from a weak 0.5 Oe stray magnetic field; shows two resonances can work independently in one device |
| SSHI raises harvested power | Guyomar et al., IEEE Trans. UFFC 52, 584 (2005), doi:10.1109/TUFFC.2005.1428041 | Abstract: "may be increased above 900 %" | A plain rectifier **at the same vibration amplitude** |
| SECE: 4 x the plain rectifier, at any load | Lefeuvre et al., Sensors and Actuators A 126, 405 (2006), doi:10.1016/j.sna.2005.10.043 | Closed forms reproduced and simulated in the lab | Same vibration amplitude (weak coupling) |
| Limit: SECE "cannot improve or even reduces the power output at resonance if the coupling ... is not negligible" | Tang & Yang, Smart Mater. Struct. 20, 085022 (2011) | Abstract confirms | Strong coupling: harvesting damps the vibration |
| A source can give at most F^2/(8c) | Williams & Yates, Sensors and Actuators A 52, 8 (1996) | Reproduced in the lab | Any load, any electronics |

## What the lab found (simulation only)

Reproduce with `python -m lab run lab/experiments/piezo_extraction.yaml` and
`python -m lab run lab/experiments/coupled_resonators.yaml`. Full reports: `docs/lab/simulations/`.
The parameter values are illustrative (order of magnitude for a small cantilever), not a specific device.

1. **Extraction electronics** (one piezoelectric element at 50 Hz, 0.5 mm amplitude): plain rectifier 0.18 mW at
   330 kOhm (0.25 mW at its best load, 100 kOhm); SECE 1.0 mW; parallel SSHI 1.87 mW (2.5 mW at its best load).
   But with this structure's damping, SECE and SSHI draw enough energy to slow the vibration (the weak-coupling
   check fails), and SSHI's textbook answer is more than this source can deliver at all (at most 1.6 mW). So the
   textbook gains overstate here; only a model in which harvesting reduces the vibration can say what is real
   (stage 2, below).
2. **One resonator or two** (10 g resonators at 50 Hz, harvesting damping equal to the mechanical loss): the
   fraction of the input that becomes electricity is 50 % at every frequency and every coupling. A second coupled
   resonator splits the single peak (0.63 mW at 50 Hz) into two (50.0 and 52.5 Hz with 50 N/m coupling), each lower.
   Averaged over 40-70 Hz the harvested power is the same, 2.05e-5 W, for one resonator and for every coupling tried.

## Stage 2: when harvesting slows the vibration (done 12 Dec)

New models (`piezo_coupled_harvest`): the same three circuits on a resonator whose vibration drops when energy is
taken out. The circuit acts on the structure as an added stiffness and damping, worked out exactly from its voltage
waveform (first-harmonic balance: Shu & Lien 2006; SSHI: Shu, Lien & Wu 2007, Smart Mater. Struct. 16, 2253,
doi:10.1088/0964-1726/16/6/028; SECE: Tang & Yang 2011). Every run is checked against a full time-domain simulation
of structure and circuit together (agreement within 1 % in the cases below) and an energy ledger.

The deciding number is the **coupling strength**: the element's electromechanical coupling k^2 divided by the
structure's damping ratio. Best power at resonance, each circuit at its best load, as a share of the most the
source can give (F^2/8c):

| Coupling strength | Plain rectifier | SSHI (gamma 0.8) | SECE |
|---|---|---|---|
| 0.05 (weak) | 3 % | 24 % | 12 % |
| 0.2 | 12 % | 57 % | 40 % |
| 0.5 | 27 % | 77 % | 71 % |
| 1 | 46 % | 87 % | 87 % |
| 2 | 66 % | 93 % | 83 % |
| 5 | 86 % | 97 % | 54 % |
| 20 (strong) | 96 % | 99 % | 18 % |

What it shows (and the tests pin each point to its published source):
- **Weak coupling:** the textbook gains hold (SECE 4 x, SSHI close to 2/(1-gamma) x the plain rectifier).
- **Strong coupling:** a plain rectifier already gets close to the maximum (Shu & Lien 2006); SSHI then adds almost
  nothing (Shu, Lien & Wu 2007); SECE loses power at resonance (Tang & Yang 2011). Retuning the frequency brings
  the plain rectifier to 99 % of the maximum at coupling strength 5.
- **Nothing beats the source limit**, checked over 300 random designs.
- The illustrative element of stage 1 (coupling strength 2.5, experiment `lab/experiments/piezo_coupled.yaml`):
  stage 1 promised SECE 4 x and SSHI 10 x; with the vibration allowed to drop, SSHI at its best load gives about
  35 % more than the plain rectifier (95 % of the maximum) and SECE about 9 % more.

**For the design:** the switching electronics are worth it for weakly coupled elements (coupling strength below
about 1). Above about 5 there is little left for any circuit to gain, and more power can only come from a larger
source limit: more driving force captured, or less mechanical loss. Where a magnetostrictive-piezoelectric
laminate sits on this scale decides H2; that number is now a hive task.

<details><summary>Reproduce the table</summary>

```python
import math, numpy as np
from lab.models import MODELS
M, F, c, C0 = 0.01, 0.00785, 0.05, 50e-9
K = M * (2 * math.pi * 50) ** 2; zeta = c / (2 * math.sqrt(K * M)); limit = F * F / (8 * c)
for kz in (0.05, 0.2, 0.5, 1, 2, 5, 20):
    x = {"mass": M, "stiffness": K, "mechanical_damping": c, "drive_force": F, "frequency": 50.0,
         "force_factor": math.sqrt(kz * zeta * K * C0), "clamped_capacitance": C0, "inversion_factor": 0.8}
    best = lambda key: max(MODELS[key].compute(x | {"load_resistance": float(r)})["power"]
                           for r in np.geomspace(1e3, 1e8, 120)) / limit
    print(kz, best("piezo_coupled_standard"), best("piezo_coupled_sshi_parallel"),
          MODELS["piezo_coupled_sece"].compute(x)["power"] / limit)
```
</details>

## Four limits now built into the lab (each tested)

1. **Energy ledger:** work in = harvested + losses + change in stored energy, on every run.
2. **Source limit:** a resonator driven by a force F with mechanical damping c delivers at most F^2/(8c), whatever
   the load or electronics. A result above it means a model assumption failed (the lab flags it).
3. **Loss ratio sets the fraction:** with the same ratio of harvesting to mechanical damping on every resonator,
   the fraction harvested is c_e / (c_e + c_m), whatever the coupling.
4. **Band total:** for linear systems, the harvested power summed over all frequencies depends only on the driven
   mass and the loss ratio. Linear coupling moves power to other frequencies; it never adds to the total.

## What this means for the design, in plain words

- More electricity from the same input can only come from: **lower losses** (materials with less hysteresis,
  better clamping, less air damping); **putting the response where the vibration is** (tracking a drifting
  frequency, wide bands for wide-band sources); **better extraction when coupling is weak** (SSHI, SECE, up to the
  source limit); or **nonlinear effects** such as internal resonance, which move energy between modes and are not
  bound by limit 4 in the same way. That last one is the open question and the most interesting part of the idea.
- The AI optimizer in the note should maximise net electrical energy at the load, minus the power its own sensing
  and switching use, against the same input energy. The lab's limits give it a ceiling: an apparent gain above
  the source limit is a measurement or model error, not a discovery.
- Energy already turned into heat by magnetic hysteresis cannot be collected again; it can only be avoided.

## Hypotheses and what would end each one

| # | Hypothesis | Ends if |
|---|---|---|
| H1 | Two magnet-coupled resonators at 2:1 internal resonance harvest more, averaged over a drifting excitation frequency, than the best-tuned single linear resonator of the same mass and losses | A nonlinear model matched to the 2022 paper shows no gain over that linear baseline |
| H2 | Synchronized extraction (SSHI or SECE) on a magnetostrictive-piezoelectric laminate gives a net gain after switching and control losses at realistic coupling | Stage 2 model built: gains are large below coupling strength 1 and small above 5. Ends if measured laminates sit above about 5 (hive task `resonant-laminate-coupling`) |
| H3 | Reflected electromagnetic energy in the transducer-to-rectifier chain is worth recovering | Published measurements put the recoverable part under 1 % of the input |

## Plan

1. **Done (12 Dec):** sources checked; extraction-circuit and coupled-resonator models with checks
   (`lab/library/harvesting.py`, tests `tests/test_harvesting_models.py`); two experiments; literature watch.
2. **Done (12 Dec):** strongly coupled piezoelectric models for all three circuits (Shu & Lien, Smart Mater.
   Struct. 15, 1499 (2006); Shu, Lien & Wu 2007; Tang & Yang 2011), checked by full time-domain simulation;
   experiment `lab/experiments/piezo_coupled.yaml`.
3. A nonlinear model of two magnet-coupled resonators; reproduce the 2:1 internal-resonance behaviour reported
   in the 2022 paper, then test H1.
4. Optimizer runs: sweeps and searches over coupling, load, inversion factor and frequency, maximising net output
   under the lab's limits.
5. Magnetostrictive transducer with hysteresis loss; estimate for H3.
6. Hardware. Only real measurements validate anything: `python -m lab validate <experiment> name=value+-unc:unit`.
   This step needs the creator.

## Where the hive works on it

- Literature watch: seven permanent creator topics in the scout (internal resonance, SSHI, SECE,
  magnetoelectric and magnetostrictive harvesting, nonlinear bandwidth, adaptive impedance matching). New
  papers are screened every pass; strong ones raise a 🔭 discovery alert.
- Hive tasks (`registry/feeder/backlog.json`, keys `resonant-*`): internal-resonance evidence review, nonlinear
  model design, reflected-energy estimate, measured coupling strength of magnetoelectric laminates.
- New lab models: `lab/library/BACKLOG.md` (stages 3 and 5).
