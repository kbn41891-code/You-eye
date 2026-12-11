"""Shared contract tests for BADE task "Burst" (visible to every team). Checks names, shapes and basic behaviour."""
import math

from game.burst import level, physics


def test_physics_basics():
    assert physics.G == 9.81
    assert physics.drag_force(0.0, 0.0, 0.1, 1.2) == (0.0, 0.0)
    fx, fy = physics.drag_force(10.0, 0.0, 0.1, 1.2)
    assert fx < 0 and fy == 0
    assert physics.buoyancy_force(0.001, 1000.0) == (0.0, 1000.0 * 0.001 * 9.81)
    assert physics.drain_rate(0.0, 1.0) == 0.0 and physics.drain_rate(1e-4, -1.0) == 0.0
    assert math.isclose(physics.drain_rate(1e-4, 1.0), 0.61 * 1e-4 * math.sqrt(2 * 9.81))
    assert physics.drain(0.01, 0.05, 1e-4, 0.0, 1.0) < 0.01
    assert physics.magnetic_force(0, 0, 1, 0, 0, 1) == (0.0, 0.0)
    r = physics.impact(1.0, 50.0, 100.0)
    assert set(r) == {"integrity", "punctured", "broken"} and r["punctured"] and not r["broken"]
    assert math.isclose(r["integrity"], 0.5)


def test_step_returns_new_bodies():
    b = [{"x": 0.0, "y": 10.0, "vx": 1.0, "vy": 0.0, "mass": 1.0, "radius": 0.1, "magnet": 0.0, "fixed": False,
          "id": "ball"}]
    out = physics.step(b, 0.01)
    assert b[0]["y"] == 10.0 and out[0] is not b[0] and out[0]["id"] == "ball" and out[0]["vy"] < 0


def test_level_shot_shape():
    lv = {"sling": {"x": 0.0, "y": 1.0, "k": 400.0}, "projectile": {"mass": 0.5, "radius": 0.1, "magnet": 0.0},
          "targets": [{"id": "tank", "x": 8.0, "y": 1.0, "radius": 0.5, "mass": 20.0, "toughness": 50.0,
                       "liquid_l": 40.0}]}
    vx, vy = level.launch_velocity(0.5, 0.0, 400.0, 0.5)
    assert math.isclose(vx, 0.5 * math.sqrt(800.0)) and abs(vy) < 1e-12
    r = level.simulate_shot(lv, 0.5, 10.0)
    assert set(r) == {"hit", "punctured", "broken", "integrity", "drained_l", "score", "time", "path"}
    assert r["path"][0] == (0.0, 1.0) and isinstance(r["score"], int)
    b = level.best_shot(lv, [0.3, 0.5], [5.0, 10.0])
    assert set(b) == {"pull", "angle", "result"}
