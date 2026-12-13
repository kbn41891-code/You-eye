"""Hybrid atmospheric / resonant-transmitter models: energy is conserved, the sources add without creating anything,
and the collector, coupling and storage formulas reduce to their textbook limits."""
import math

import pytest

from lab.hybrid_atmos import model as H


def test_air_conductivity_and_relaxation_time():
    sigma = H.air_conductivity()
    assert sigma == pytest.approx(2e-12 / 120)
    col = H.collector(H.sphere_capacitance(1.0), 10)
    assert col["tau_s"] == pytest.approx(H.EPS0 / sigma)
    assert 100 < col["tau_s"] < 3600            # minutes, as the lower atmosphere's relaxation time should be


def test_sphere_collector_matches_the_sphere_in_a_conducting_medium():
    """Resistance of a sphere to an infinite medium is 1 / (4 pi sigma a); matched power pi sigma a (E h)^2."""
    a, h = 0.5, 30.0
    col = H.collector(H.sphere_capacitance(a), h)
    sigma = H.air_conductivity()
    assert col["R_int_ohm"] == pytest.approx(1 / (4 * math.pi * sigma * a))
    assert col["P_max_W"] == pytest.approx(math.pi * sigma * a * (120 * h) ** 2)


def test_fair_weather_collectors_give_microwatts_at_most():
    rows = H.collector_table()
    assert max(r["P_max_W"] for r in rows if r["h_m"] <= 10) < 1e-6
    assert max(r["P_max_W"] for r in rows) < 1e-4
    g = H.global_budget()
    assert g["current_A"] == pytest.approx(1020, rel=0.01)
    assert g["per_m2_of_ground_W"] < 1e-6


def test_every_state_conserves_energy_and_the_sources_add_exactly():
    s = H.four_states(H.BENCH)
    for k in "abcd":
        r = s[k]
        scale = max(r["P_generator_W"], r["P_air_source_incl_internal_W"], 1e-12)
        assert abs(r["balance_residual_W"]) < 1e-3 * scale
        out = r["P_ac_load_W"] + r["P_tx_dc_load_W"] + r["P_rx_dc_load_W"]
        assert out <= r["P_generator_W"] + r["P_air_source_incl_internal_W"]
    assert abs(s["superposition_gap_W"]) < 1e-12
    assert s["a"]["P_ac_load_W"] == 0 and s["a"]["P_generator_W"] == 0
    assert s["c"]["P_rx_dc_load_W"] < 1e-20


def test_receiver_never_gets_more_than_the_transmitter_put_in():
    for r in H.distance_scan(H.BENCH, (0.5, 2, 10, 100)):
        assert 0 < r["link_efficiency"] < 1


def test_coupling_falls_as_inverse_cube_beyond_the_heights():
    a, h = 0.1, 2.0
    c1, c2 = H.mutual_capacitance(a, h, 50.0), H.mutual_capacitance(a, h, 100.0)
    assert c1 / c2 == pytest.approx(8, rel=0.02)
    assert H.mutual_capacitance(a, 1e6, 10.0) == pytest.approx(4 * math.pi * H.EPS0 * a * a / 10, rel=1e-6)


def test_ring_up_stores_what_was_put_in_and_matches_the_phasor_solution():
    r = H.ring_up(H.BENCH, cycles=300)
    assert r["worst_relative_residual"] < 1e-4
    v_steady = r["trace"][-1]["terminal_V_peak"]
    ac = H.run_state(H.BENCH, True, False)
    assert v_steady == pytest.approx(ac["tx_terminal_V_peak"], rel=0.02)


def test_storage_leakage_and_the_ideal_dump_cycle():
    col = H.collector(H.sphere_capacitance(1.0), 30)
    ideal = H.storage(col, 10e-9, 1e30)
    assert ideal["share_of_matched"] == pytest.approx(1 / (2 * math.log(2)), rel=1e-3)
    humid = H.storage(col, 10e-9, 1e5, R_surface=1e11)
    assert humid["share_of_matched"] < 0.05


def test_short_monopoles_radiate_almost_nothing():
    link = H.radiation_link(205e3, 2, 2, 10e3, 40, 40)
    assert link["far_field"] and link["link_efficiency"] < 1e-10
    assert link["Rr_tx_ohm"] == pytest.approx(160 * math.pi ** 2 * (2 / (3e8 / 205e3)) ** 2)
