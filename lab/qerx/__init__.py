"""QER-X Stage 2: nonlinear multi-resonator energy-recovery simulations (docs/lab/research/qer-x/).

sim.py      vectorised RK4 for base-excited resonators with linear, cubic and quadratic (2:1 internal resonance)
            coupling, with a full energy ledger on every run
verify.py   an independent implementation (Dormand-Prince 5(4) with adaptive steps, forces from the numerical
            gradient of the potential energy) used to cross-check every claimed result
limits.py   the ceiling no passive design can pass under sinusoidal base excitation
optimize.py two independent optimisers (differential evolution, random search)
studies.py  the configurations and scenarios compared in Stage 2; `python -m lab.qerx run` writes the results
"""
