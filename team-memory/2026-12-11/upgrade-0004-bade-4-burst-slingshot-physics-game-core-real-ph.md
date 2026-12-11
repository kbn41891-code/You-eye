# Code upgrade 4: BADE #4: Burst: slingshot physics game core (real physics test)

| Field | Value |
|---|---|
| Record | upgrade-4 |
| Type | Code upgrade |
| Started | 2026-12-11T07:05:43Z |
| Active on | 2026-12-11 |
| Outcome | tested |
| File | team-memory/2026-12-11/upgrade-0004-bade-4-burst-slingshot-physics-game-core-real-ph.md |

### Who took part

| Member | Role |
|---|---|
| the team-build system | author (individual) |

### Contents

1. Why and goal
2. The code change (diff)
3. Tests

## Why and goal

Why:
```
BADE #4: An original slingshot puzzle game where the physics is closer to real life than usual: gravity, air or water drag, buoyancy, magnets that bend the shot, and targets that are liquid tanks which can be punctured and leak (drainage) without shattering, or break completely if hit hard enough. This task builds the game's physics engine and its shot/level rules as plain Python (no graphics yet); the playable screen comes later. Creator test 2026-12-11: how well does the hive build this on its own.
Selected foundation:B+top:A by council vote. Teams: A (forward): gemini/gemini-3.5-flash, gemini/gemini-3.8-flash; B (backward): gemini/gemma-4-31b-it, openrouter:liquid/lfm-3-1.7b:free
```

Goal:
```
An original slingshot puzzle game where the physics is closer to real life than usual: gravity, air or water drag, buoyancy, magnets that bend the shot, and targets that are liquid tanks which can be punctured and leak (drainage) without shattering, or break completely if hit hard enough. This task builds the game's physics engine and its shot/level rules as plain Python (no graphics yet); the playable screen comes later. Creator test 2026-12-11: how well does the hive build this on its own.
```

## The code change (diff)

```diff
diff --git a/game/burst/level.py b/game/burst/level.py
new file mode 100644
index 0000000..dc46bc1
--- /dev/null
+++ b/game/burst/level.py
@@ -0,0 +1,120 @@
+import math
+from game.burst import physics
+
+def launch_velocity(pull, angle_deg, spring_k, mass):
+    # 0.5 * k * pull^2 = 0.5 * m * v^2 => v = pull * sqrt(k/m)
+    speed = pull * math.sqrt(spring_k / mass)
+    rad = math.radians(angle_deg)
+    return (speed * math.cos(rad), speed * math.sin(rad))
+
+def simulate_shot(level, pull, angle_deg, *, dt=0.002, max_time=10.0):
+    sling = level["sling"]
+    proj_cfg = level["projectile"]
+    targets_cfg = level["targets"]
+    
+    fluid_density = level.get("fluid_density", 1.225)
+    ground_y = level.get("ground_y", 0.0)
+    drain_time = level.get("drain_time", 5.0)
+    hole_area = level.get("hole_area", 5e-4)
+    
+    vx, vy = launch_velocity(pull, angle_deg, sling["k"], proj_cfg["mass"])
+    
+    # Current state of the projectile
+    p = {
+        "x": sling["x"], "y": sling["y"],
+        "vx": vx, "vy": vy,
+        "mass": proj_cfg["mass"], "radius": proj_cfg["radius"],
+        "magnet": proj_cfg["magnet"], "fixed": False
+    }
+    
+    # Create target bodies
+    targets = []
+    for t in targets_cfg:
+        targets.append({
+            "id": t["id"], "x": t["x"], "y": t["y"],
+            "vx": 0.0, "vy": 0.0, "mass": t["mass"],
+            "radius": t["radius"], "magnet": t.get("magnet", 0.0),
+            "fixed": True, "toughness": t["toughness"],
+            "liquid_l": t.get("liquid_l", 0.0),
+            "tank_area": t.get("tank_area", 0.05)
+        })
+    
+    path = [(p["x"], p["y"])]
+    t_sim = 0.0
+    
+    while t_sim < max_time:
+        # Simulation step
+        bodies = [p] + targets
+        next_bodies = physics.step(bodies, dt, fluid_density=fluid_density)
+        
+        p = next_bodies[0]
+        targets = next_bodies[1:]
+        
+        path.append((p["x"], p["y"]))
+        t_sim += dt
+        
+        # Collision check
+        hit_target = None
+        for target in targets:
+            dist = math.sqrt((p["x"] - target["x"])**2 + (p["y"] - target["y"])**2)
+            if dist <= (p["radius"] + target["radius"]):
+                hit_target = target
+                break
+        
+        if hit_target:
+            # Impact energy: 0.5 * mu * v^2
+            mp = p["mass"]
+            mt = hit_target["mass"]
+            mu = (mp * mt) / (mp + mt)
+            speed_sq = p["vx"]**2 + p["vy"]**2
+            energy = 0.5 * mu * speed_sq
+            
+            res = physics.impact(1.0, energy, hit_target["toughness"])
+            
+            # Drainage
+            v0 = hit_target["liquid_l"] / 1000.0
+            if res["broken"]:
+                drained_l = hit_target["liquid_l"]
+            elif res["punctured"]:
+                v_rem = physics.drain(v0, hit_target["tank_area"], hole_area, 0.0, drain_time)
+                drained_l = 1000.0 * (v0 - v_rem)
+            else:
+                drained_l = 0.0
+            
+            score = 0
+            if res["broken"]: score += 300
+            elif res["punctured"]: score += 100
+            score += int(round(drained_l))
+            
+            return {
+                "hit": hit_target["id"],
+                "punctured": res["punctured"],
+                "broken": res["broken"],
+                "integrity": res["integrity"],
+                "drained_l": drained_l,
+                "score": score,
+                "time": t_sim,
+                "path": path
+            }
+        
+        if p["y"] - p["radius"] < ground_y:
+            break
+            
+    return {
+        "hit": None, "punctured": False, "broken": False,
+        "integrity": 1.0, "drained_l": 0.0, "score": 0,
+        "time": t_sim, "path": path
+    }
+
+def best_shot(level, pulls, angles, **kw):
+    best_score = -1
+    best_params = None
+    
+    for pull in pulls:
+        for angle in angles:
+            res = simulate_shot(level, pull, angle, **kw)
+            if res["score"] > best_score:
+                best_score = res["score"]
+                best_params = {"pull": pull, "angle": angle, "result": res}
+                
+    return best_params
diff --git a/game/burst/physics.py b/game/burst/physics.py
new file mode 100644
index 0000000..070a284
--- /dev/null
+++ b/game/burst/physics.py
@@ -0,0 +1,104 @@
+import math
+
+G = 9.81
+
+def drag_force(vx, vy, radius, fluid_density, cd=0.47):
+    v_mag = math.sqrt(vx*vx + vy*vy)
+    if v_mag == 0:
+        return (0.0, 0.0)
+    area = math.pi * (radius**2)
+    f_mag = 0.5 * fluid_density * cd * area * v_mag * v_mag
+    return (-f_mag * vx / v_mag, -f_mag * vy / v_mag)
+
+def buoyancy_force(submerged_volume, fluid_density, g=G):
+    return (0.0, fluid_density * submerged_volume * g)
+
+def drain_rate(hole_area, head, cd=0.61, g=G):
+    if head <= 0 or hole_area <= 0:
+        return 0.0
+    return cd * hole_area * math.sqrt(2 * g * head)
+
+def drain(volume, tank_area, hole_area, hole_height, dt, cd=0.61, g=G):
+    if hole_area <= 0 or tank_area <= 0:
+        return max(0.0, volume)
+    
+    v_base = tank_area * hole_height
+    v0 = volume
+    if v0 <= v_base:
+        return max(0.0, v0)
+    
+    # Closed form of dV/dt = -cd * A_hole * sqrt(2*g*(V/A_tank - h_hole))
+    # Let V_rel = V - v_base
+    # dV_rel/dt = -C * sqrt(V_rel) where C = cd * A_hole * sqrt(2*g/A_tank)
+    # 2*sqrt(V_rel) = -C*t + 2*sqrt(V_rel_0)
+    c = cd * hole_area * math.sqrt(2 * g / tank_area)
+    sqrt_v_rel_0 = math.sqrt(v0 - v_base)
+    sqrt_v_rel_t = sqrt_v_rel_0 - (c * dt / 2.0)
+    
+    v_rel_t = max(0.0, sqrt_v_rel_t)**2
+    return v_base + v_rel_t
+
+def magnetic_force(x1, y1, m1, x2, y2, m2, k=1e-7, min_dist=0.05):
+    dx = x1 - x2
+    dy = y1 - y2
+    dist_sq = dx*dx + dy*dy
+    if dist_sq == 0:
+        return (0.0, 0.0)
+    
+    dist = math.sqrt(dist_sq)
+    eff_dist = max(dist, min_dist)
+    
+    # Magnitude k * m1 * m2 / r^2
+    # Unit vector from 2 to 1: (dx/dist, dy/dist)
+    f_mag = (k * m1 * m2) / (eff_dist**2)
+    return (f_mag * dx / dist, f_mag * dy / dist)
+
+def impact(integrity, energy, toughness):
+    damage = energy / toughness
+    new_integrity = max(0.0, integrity - damage)
+    broken = (new_integrity == 0.0)
+    punctured = (not broken and damage >= 0.2)
+    return {"integrity": new_integrity, "punctured": punctured, "broken": broken}
+
+def step(bodies, dt, *, fluid_density=1.225, g=G, k_mag=1e-7):
+    # Calculate all forces first using current positions
+    forces = []
+    for i, b1 in enumerate(bodies):
+        if b1['fixed']:
+            forces.append((0.0, 0.0))
+            continue
+            
+        # Gravity
+        fx, fy = 0.0, -b1['mass'] * g
+        
+        # Drag
+        dfx, dfy = drag_force(b1['vx'], b1['vy'], b1['radius'], fluid_density)
+        fx += dfx
+        fy += dfy
+        
+        # Magnetic
+        for j, b2 in enumerate(bodies):
+            if i == j: continue
+            mfx, mfy = magnetic_force(b1['x'], b1['y'], b1['magnet'], 
+                                      b2['x'], b2['y'], b2['magnet'], k=k_mag)
+            fx += mfx
+            fy += mfy
+            
+        forces.append((fx, fy))
+        
+    # Semi-implicit Euler
+    new_bodies = []
+    for i, b in enumerate(bodies):
+        new_b = b.copy()
+        if not b['fixed']:
+            fx, fy = forces[i]
+            # v += F/m * dt
+            new_b['vx'] = b['vx'] + (fx / b['mass']) * dt
+            new_b['vy'] = b['vy'] + (fy / b['mass']) * dt
+            # x += v_new * dt
+            new_b['x'] = b['x'] + new_b['vx'] * dt
+            new_b['y'] = b['y'] + new_b['vy'] * dt
+        new_bodies.append(new_b)
+        
+    return new_bodies
+
diff --git a/tests/test_bade_0004_contract.py b/tests/test_bade_0004_contract.py
new file mode 100644
index 0000000..918ccaf
--- /dev/null
+++ b/tests/test_bade_0004_contract.py
@@ -0,0 +1,39 @@
+"""Shared contract tests for BADE task "Burst" (visible to every team). Checks names, shapes and basic behaviour."""
+import math
+
+from game.burst import level, physics
+
+
+def test_physics_basics():
+    assert physics.G == 9.81
+    assert physics.drag_force(0.0, 0.0, 0.1, 1.2) == (0.0, 0.0)
+    fx, fy = physics.drag_force(10.0, 0.0, 0.1, 1.2)
+    assert fx < 0 and fy == 0
+    assert physics.buoyancy_force(0.001, 1000.0) == (0.0, 1000.0 * 0.001 * 9.81)
+    assert physics.drain_rate(0.0, 1.0) == 0.0 and physics.drain_rate(1e-4, -1.0) == 0.0
+    assert math.isclose(physics.drain_rate(1e-4, 1.0), 0.61 * 1e-4 * math.sqrt(2 * 9.81))
+    assert physics.drain(0.01, 0.05, 1e-4, 0.0, 1.0) < 0.01
+    assert physics.magnetic_force(0, 0, 1, 0, 0, 1) == (0.0, 0.0)
+    r = physics.impact(1.0, 50.0, 100.0)
+    assert set(r) == {"integrity", "punctured", "broken"} and r["punctured"] and not r["broken"]
+    assert math.isclose(r["integrity"], 0.5)
+
+
+def test_step_returns_new_bodies():
+    b = [{"x": 0.0, "y": 10.0, "vx": 1.0, "vy": 0.0, "mass": 1.0, "radius": 0.1, "magnet": 0.0, "fixed": False,
+          "id": "ball"}]
+    out = physics.step(b, 0.01)
+    assert b[0]["y"] == 10.0 and out[0] is not b[0] and out[0]["id"] == "ball" and out[0]["vy"] < 0
+
+
+def test_level_shot_shape():
+    lv = {"sling": {"x": 0.0, "y": 1.0, "k": 400.0}, "projectile": {"mass": 0.5, "radius": 0.1, "magnet": 0.0},
+          "targets": [{"id": "tank", "x": 8.0, "y": 1.0, "radius": 0.5, "mass": 20.0, "toughness": 50.0,
+                       "liquid_l": 40.0}]}
+    vx, vy = level.launch_velocity(0.5, 0.0, 400.0, 0.5)
+    assert math.isclose(vx, 0.5 * math.sqrt(800.0)) and abs(vy) < 1e-12
+    r = level.simulate_shot(lv, 0.5, 10.0)
+    assert set(r) == {"hit", "punctured", "broken", "integrity", "drained_l", "score", "time", "path"}
+    assert r["path"][0] == (0.0, 1.0) and isinstance(r["score"], int)
+    b = level.best_shot(lv, [0.3, 0.5], [5.0, 10.0])
+    assert set(b) == {"pull", "angle", "result"}
diff --git a/tests/test_bade_0004_team_a.py b/tests/test_bade_0004_team_a.py
new file mode 100644
index 0000000..3f44986
--- /dev/null
+++ b/tests/test_bade_0004_team_a.py
@@ -0,0 +1,99 @@
+import pytest
+import math
+from game.burst import physics, level
+
+def test_drag():
+    # Test zero velocity
+    assert physics.drag_force(0, 0, 0.1, 1.2) == (0.0, 0.0)
+    # Test movement in X (force should be opposite)
+    fx, fy = physics.drag_force(10.0, 0.0, 0.1, 1.2)
+    assert fx < 0
+    assert fy == 0
+
+def test_buoyancy():
+    # rho=1000, V=0.001, g=9.81 => F=9.81
+    fx, fy = physics.buoyancy_force(0.001, 1000.0)
+    assert fx == 0
+    assert math.isclose(fy, 9.81)
+
+def test_drain_logic():
+    # Test rate
+    rate = physics.drain_rate(1e-4, 1.0)
+    expected = 0.61 * 1e-4 * math.sqrt(2 * 9.81)
+    assert math.isclose(rate, expected)
+    
+    # Test total drain over time
+    # Small tank, big hole
+    vol = 0.01
+    area = 0.05
+    hole = 1e-3
+    # v_rem should be less than vol
+    v_rem = physics.drain(vol, area, hole, 0.0, 1.0)
+    assert v_rem < vol
+    assert v_rem >= 0
+
+def test_magnetic():
+    # Same point
+    assert physics.magnetic_force(0, 0, 1, 0, 0, 1) == (0, 0)
+    # Like signs push apart (m1=1, m2=1, p1=(0,0), p2=(1,0) => force on p1 should be in -x)
+    fx, fy = physics.magnetic_force(0, 0, 1, 1, 0, 1)
+    assert fx < 0
+    assert fy == 0
+    # Opposite signs pull (m1=1, m2=-1 => force on p1 should be in +x)
+    fx, fy = physics.magnetic_force(0, 0, 1, 1, 0, -1)
+    assert fx > 0
+
+def test_impact():
+    # Low energy -> no puncture
+    res = physics.impact(1.0, 1.0, 100.0) # damage = 0.01
+    assert not res["punctured"]
+    assert not res["broken"]
+    assert res["integrity"] == 0.99
+    
+    # Medium energy -> puncture
+    res = physics.impact(1.0, 30.0, 100.0) # damage = 0.3
+    assert res["punctured"]
+    assert not res["broken"]
+    assert res["integrity"] == 0.7
+    
+    # High energy -> break
+    res = physics.impact(1.0, 150.0, 100.0) # damage = 1.5
+    assert res["broken"]
+    assert res["integrity"] == 0.0
+
+def test_step_physics():
+    # Projectile falling under gravity
+    b = [{"x": 0.0, "y": 10.0, "vx": 0.0, "vy": 0.0, "mass": 1.0, "radius": 0.1, "magnet": 0.0, "fixed": False}]
+    dt = 0.1
+    out = physics.step(b, dt)
+    # v = 0 + (-9.81)*0.1 = -0.981
+    # y = 10 + (-0.981)*0.1 = 9.9019
+    assert math.isclose(out[0]["vy"], -0.981)
+    assert math.isclose(out[0]["y"], 9.9019)
+
+def test_simulate_shot_hit():
+    lv = {
+        "sling": {"x": 0.0, "y": 1.0, "k": 1000.0},
+        "projectile": {"mass": 1.0, "radius": 0.1, "magnet": 0.0},
+        "targets": [
+            {"id": "t1", "x": 2.0, "y": 1.0, "radius": 0.5, "mass": 10.0, "toughness": 10.0, "liquid_l": 10.0}
+        ]
+    }
+    # High velocity hit
+    res = level.simulate_shot(lv, 2.0, 0.0)
+    assert res["hit"] == "t1"
+    assert res["score"] > 0
+    assert len(res["path"]) > 1
+
+def test_simulate_shot_miss():
+    lv = {
+        "sling": {"x": 0.0, "y": 1.0, "k": 10.0},
+        "projectile": {"mass": 1.0, "radius": 0.1, "magnet": 0.0},
+        "targets": [
+            {"id": "t1", "x": 10.0, "y": 1.0, "radius": 0.1, "mass": 10.0, "toughness": 10.0}
+        ]
+    }
+    # Low velocity, will hit ground
+    res = level.simulate_shot(lv, 0.1, 0.0)
+    assert res["hit"] is None
+    assert res["score"] == 0
diff --git a/tests/test_bade_0004_team_b.py b/tests/test_bade_0004_team_b.py
new file mode 100644
index 0000000..507eb72
--- /dev/null
+++ b/tests/test_bade_0004_team_b.py
@@ -0,0 +1,80 @@
+import pytest
+import math
+from game.burst import physics, level
+
+def test_drain_closed_form():
+    # Test that drain handles large dt accurately (Torricelli closed form)
+    # Tank: area 1.0, hole 0.1, volume 1.0, dt 1.0
+    # v_rel_0 = 1.0, C = 0.61 * 0.1 * sqrt(2*9.81/1) = 0.061 * 4.429 = 0.270
+    # sqrt(v_rel_t) = 1.0 - (0.270 * 1.0 / 2) = 1.0 - 0.135 = 0.865
+    # v_rel_t = 0.748
+    v_res = physics.drain(1.0, 1.0, 0.1, 0.0, 1.0)
+    assert math.isclose(v_res, 0.748, abs_tol=0.01)
+
+def test_magnetic_repulsion():
+    # Same signs should push apart
+    # Body 1 at (0,0), Body 2 at (0.1, 0), both magnet=1.0
+    # Force on 1 from 2 should be in -x direction
+    fx, fy = physics.magnetic_force(0, 0, 1.0, 0.1, 0, 1.0)
+    assert fx < 0 and math.isclose(fy, 0)
+
+def test_magnetic_attraction():
+    # Opposite signs should pull together
+    # Body 1 at (0,0), Body 2 at (0.1, 0), magnet 1.0 and -1.0
+    # Force on 1 from 2 should be in +x direction
+    fx, fy = physics.magnetic_force(0, 0, 1.0, 0.1, 0, -1.0)
+    assert fx > 0 and math.isclose(fy, 0)
+
+def test_impact_logic():
+    # Toughness 100, energy 20 -> damage 0.2 -> punctured
+    res = physics.impact(1.0, 20.0, 100.0)
+    assert res['punctured'] is True
+    assert res['broken'] is False
+    assert res['integrity'] == 0.8
+    
+    # Toughness 100, energy 110 -> damage 1.1 -> broken
+    res = physics.impact(1.0, 110.0, 100.0)
+    assert res['broken'] is True
+    assert res['integrity'] == 0.0
+
+def test_simulate_shot_ground():
+    lv = {
+        "sling": {"x": 0.0, "y": 0.5, "k": 100.0}, 
+        "projectile": {"mass": 1.0, "radius": 0.1, "magnet": 0.0},
+        "targets": [],
+        "ground_y": 0.0
+    }
+    # Shot fired slightly up, should eventually hit ground
+    res = level.simulate_shot(lv, 0.1, 10.0)
+    assert res['hit'] is None
+    assert res['path'][-1][1] - 0.1 < 0.1 # roughly ground level
+
+def test_simulate_shot_hit_and_score():
+    lv = {
+        "sling": {"x": 0.0, "y": 1.0, "k": 1000.0}, 
+        "projectile": {"mass": 1.0, "radius": 0.1, "magnet": 0.0},
+        "targets": [{
+            "id": "t1", "x": 2.0, "y": 1.0, "radius": 0.5, "mass": 10.0, "toughness": 10.0,
+            "liquid_l": 10.0, "tank_area": 0.1
+        }]
+    }
+    # High power shot to break target
+    res = level.simulate_shot(lv, 1.0, 0.0) 
+    assert res['hit'] == "t1"
+    assert res['broken'] is True
+    assert res['drained_l'] == 10.0
+    assert res['score'] == 310
+
+def test_best_shot():
+    lv = {
+        "sling": {"x": 0.0, "y": 1.0, "k": 100.0}, 
+        "projectile": {"mass": 1.0, "radius": 0.1, "magnet": 0.0},
+        "targets": [{
+            "id": "t1", "x": 5.0, "y": 1.0, "radius": 0.5, "mass": 10.0, "toughness": 100.0
+        }]
+    }
+    pulls = [0.1, 0.5]
+    angles = [0.0, 45.0]
+    best = level.best_shot(lv, pulls, angles)
+    assert "pull" in best and "angle" in best and "result" in best
+
```

## Tests

Passed: True  (126.9 s)

```
...................................................................s.... [ 28%]
........................................................................ [ 57%]
........................................................................ [ 85%]
....................................                                     [100%]
251 passed, 1 skipped in 126.24s (0:02:06)
```
