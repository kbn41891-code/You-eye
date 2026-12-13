"""Hybrid atmospheric / resonant-transmitter first pass: python -m lab.hybrid_atmos
Writes docs/lab/research/hybrid-atmospheric/results/first-pass.json and prints the headline numbers."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from . import model as H

OUT = Path(__file__).resolve().parents[2] / "docs" / "lab" / "research" / "hybrid-atmospheric" / "results" / "first-pass.json"


def main(argv=None) -> int:
    p = H.BENCH
    col30 = H.collector(H.sphere_capacitance(1.0), 30)
    res = {
        "fair_weather": H.FAIR_WEATHER,
        "air_conductivity_S_per_m": H.air_conductivity(),
        "global_budget": H.global_budget(),
        "collectors": H.collector_table(),
        "bench_parameters": p,
        "four_states_10m": H.four_states(p),
        "distance_scan": H.distance_scan(p, (0.5, 1, 2, 3, 5, 10, 30, 100)),
        "ring_up": H.ring_up(p, cycles=600),
        "storage_1m_sphere_30m": {"collector": col30, "rows": H.storage_table(col30)},
        "radiation_links": {
            "bench: 2 m terminals, 205 kHz, 40 ohm loss, 10 km": H.radiation_link(205e3, 2, 2, 10e3, 40, 40),
            "large: 50 m masts, 150 kHz, 5 ohm loss, 10 km (hypothetical)": H.radiation_link(150e3, 50, 50, 10e3, 5, 5),
            "large: 50 m masts, 150 kHz, 5 ohm loss, 100 km (hypothetical)": H.radiation_link(150e3, 50, 50, 100e3, 5, 5),
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, default=lambda o: float(o) if hasattr(o, "real") and not isinstance(o, complex) else str(o)))
    fs = res["four_states_10m"]
    print("collector, 1 m sphere at 100 m:", f"{[r for r in res['collectors'] if r['h_m'] == 100 and 'radius 1 m' in r['kind']][0]['P_max_W']:.2e} W")
    for k in "abcd":
        r = fs[k]
        print(f"state {k}: generator {r['P_generator_W']:.3e} W  AC load {r['P_ac_load_W']:.3e} W  "
              f"DC loads {r['P_tx_dc_load_W'] + r['P_rx_dc_load_W']:.3e} W  residual {r['balance_residual_W']:.1e}")
    print("superposition gap b - (a + c):", f"{fs['superposition_gap_W']:.1e} W")
    for r in res["distance_scan"]:
        print(f"  d {r['distance_m']:>5} m  link efficiency {r['link_efficiency']:.2e}")
    print("written:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
