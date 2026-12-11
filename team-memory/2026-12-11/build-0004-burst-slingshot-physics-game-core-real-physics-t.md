# Team build (two teams, one task) 4: Burst: slingshot physics game core (real physics test)

| Field | Value |
|---|---|
| Record | build-4 |
| Type | Team build (two teams, one task) |
| Started | 2026-12-11T06:50:26Z |
| Active on | 2026-12-11 |
| Outcome | staged |
| File | team-memory/2026-12-11/build-0004-burst-slingshot-physics-game-core-real-physics-t.md |

### Who took part

| Member | Role |
|---|---|
| gemini-3.5-flash | team A (forward) member |
| gemini-3.8-flash | team A (forward) member |
| gemma-4-31b-it | team B (backward) member |
| openrouter:liquid/lfm-3-1.7b:free | team B (backward) member |
| openrouter:nvidia/nemotron-3.5-super-vl:free | integration council |

### Contents

1. The task
2. Team A - round 0
3. Team A - round 1
4. Team A - round 2
5. Team A - revision
6. Team A: what it learned
7. Team A's review of team B (by gemini-3.5-flash)
8. Team B - round 0
9. Team B - revision
10. Team B: what it learned
11. Team B's review of team A (by gemma-4-31b-it)
12. Convergence
13. Selection
14. Integration

## The task

```
An original slingshot puzzle game where the physics is closer to real life than usual: gravity, air or water drag, buoyancy, magnets that bend the shot, and targets that are liquid tanks which can be punctured and leak (drainage) without shattering, or break completely if hit hard enough. This task builds the game's physics engine and its shot/level rules as plain Python (no graphics yet); the playable screen comes later. Creator test 2026-12-11: how well does the hive build this on its own.
```

Requirements:
- FOUNDATION game/burst/physics.py, all functions pure (never change their inputs). G = 9.81 (m/s^2). SI units everywhere.
- drag_force(vx, vy, radius, fluid_density, cd=0.47) -> (fx, fy): quadratic drag F = -0.5 * fluid_density * cd * pi * radius**2 * |v| * v (opposite to the velocity; (0.0, 0.0) at rest).
- buoyancy_force(submerged_volume, fluid_density, g=G) -> (fx, fy) = (0.0, fluid_density * submerged_volume * g) (Archimedes).
- drain_rate(hole_area, head, cd=0.61, g=G) -> float: volume flow in m^3/s out of a hole by Torricelli's law, cd * hole_area * sqrt(2 * g * head); 0.0 when head <= 0 or hole_area <= 0.
- drain(volume, tank_area, hole_area, hole_height, dt, cd=0.61, g=G) -> float: the liquid volume (m^3) left after dt seconds in an upright tank of constant cross-section tank_area (m^2) with a hole hole_height metres above the bottom. The head is volume / tank_area - hole_height. Liquid below the hole never drains, so the result is never below min(volume, hole_height * tank_area) and never negative. It must match the exact solution of Torricelli draining within 1% for ANY dt, including very large dt (so integrate in small sub-steps or use the closed form).
- magnetic_force(x1, y1, m1, x2, y2, m2, k=1e-7, min_dist=0.05) -> (fx, fy): the force on body 1 from body 2, magnitude k * m1 * m2 / r**2 along the unit vector pointing from body 2 to body 1 (so like signs push apart, opposite signs pull together). r is the distance, but never less than min_dist. If the two points are exactly the same, return (0.0, 0.0).
- impact(integrity, energy, toughness) -> dict with exactly the keys integrity, punctured, broken. damage = energy / toughness; new integrity = max(0.0, integrity - damage); broken is True when the new integrity is 0.0; punctured is True when not broken and damage >= 0.2 (a hard hit makes a hole without breaking the target completely).
- step(bodies, dt, *, fluid_density=1.225, g=G, k_mag=1e-7) -> list of NEW body dicts. Each body is a dict with at least the keys x, y, vx, vy, mass, radius, magnet, fixed; every other key is copied unchanged. Fixed bodies are copied unchanged. For every other body the force is gravity (0, -mass * g) + drag_force with fluid_density + the sum of magnetic_force from every other body (fixed or not) using k_mag. ALL forces are computed from the positions at the start of the step, then semi-implicit Euler: v += F / mass * dt, then x += v * dt using the new v.
- TOP game/burst/level.py, built only on game.burst.physics (import it as: from game.burst import physics).
- launch_velocity(pull, angle_deg, spring_k, mass) -> (vx, vy): the sling's spring energy 0.5 * spring_k * pull**2 becomes kinetic energy, so speed = pull * sqrt(spring_k / mass), aimed angle_deg above the +x direction.
- simulate_shot(level, pull, angle_deg, *, dt=0.002, max_time=10.0) -> dict. level is a dict: sling {x, y, k}; projectile {mass, radius, magnet}; optional fluid_density (default 1.225), ground_y (default 0.0), drain_time (default 5.0), hole_area (default 5e-4); targets: list of {id, x, y, radius, mass, toughness} with optional liquid_l (litres, default 0), tank_area (m^2, default 0.05), magnet (default 0). Targets never move (they are fixed bodies, but their magnets still pull or push the projectile).
- simulate_shot rules: the projectile starts at the sling's x, y with launch_velocity. Each step calls physics.step on the projectile plus every target (as fixed bodies) with the level's fluid_density. After each step, the first target in list order whose centre is within projectile radius + target radius of the projectile's centre is hit; impact energy = 0.5 * mu * speed**2 with mu = m_p * m_t / (m_p + m_t) and speed the projectile's speed; the target's state comes from physics.impact(1.0, energy, toughness). The shot ends at the first hit, or when the projectile's y - radius < ground_y, or when the simulated time reaches max_time.
- simulate_shot drainage and score: if the hit target is punctured, drained_l = 1000 * (V0 - physics.drain(V0, tank_area, hole_area, 0.0, drain_time)) with V0 = liquid_l / 1000; if broken, drained_l = liquid_l (everything spills); otherwise 0.0. score = 100 if punctured, 300 if broken, plus round(drained_l), as an int.
- simulate_shot returns a dict with exactly the keys hit (target id or None), punctured, broken, integrity (1.0 if nothing was hit), drained_l, score, time (simulated seconds), path (list of (x, y): the start point, then the projectile position after every step).
- best_shot(level, pulls, angles, **kw) -> dict with keys pull, angle, result: tries every pull (outer loop) and angle (inner loop) with simulate_shot(level, pull, angle, **kw) and returns the highest score; on a tie the first one tried wins.

## Team A - round 0

Round 0 by gemini-3.5-flash

Error: no usable files in the reply

Start of the reply (2225 characters; the rest could not be used):
```
TITLE: Burst physics core and slingshot level simulator

WHY: Implements the exact real-physics slingshot engine specification including quadratic drag, Archimedes buoyancy, closed-form Torricelli tank draining, bounded magnetic forces, impact damage calculations, semi-implicit Euler integration in physics.step, launch mechanics, full trajectory simulation with target collision/scoring, and best-s
```

## Team A - round 1

Round 1 by gemini-3.8-flash

Error: no usable files in the reply

Start of the reply (1191 characters; the rest could not be used):
```
tank_area) and never negative."
    Let min_vol = max(0.0, min(volume, hole_height * tank_area)).
    Now, the head h(t) satisfies:
    A * dh/dt = - cd * hole_area * sqrt(2 * g * h)
    dh / dt = - (cd * hole_area / A) * sqrt(2 * g) * sqrt(h)
    Let C = (cd * hole_area / A) * math.sqrt(2.0 * g)
    dh / sqrt(h) = - C dt
    Integrating:
    2 * sqrt(h(t)) - 2 * sqrt(H0) = - C * t
    sqrt(h(t))
```

## Team A - round 2

Round 2 by gemini-3.5-flash

Reasoning:
```
Burst Physics Engine and Level Simulation: The implementation follows the provided specifications precisely. `physics.py` contains pure functions for quadratic drag, Archimedes' buoyancy, Torricelli drainage (using the exact closed-form solution), and magnetic forces. The `step` function implements a semi-implicit Euler integrator for body dynamics. `level.py` implements the slingshot launch logic and the simulation loop, calculating collision energy using reduced mass and determining damage and drainage for targets.
LEARNED: The Torricelli drain requires a careful closed-form integration to m
```

Code:

**game/burst/physics.py**

```python
import math

G = 9.81

def drag_force(vx, vy, radius, fluid_density, cd=0.47):
    v_mag = math.sqrt(vx**2 + vy**2)
    if v_mag == 0:
        return (0.0, 0.0)
    # F = -0.5 * rho * cd * area * |v| * v
    area = math.pi * (radius**2)
    f_mag = -0.5 * fluid_density * cd * area * v_mag
    return (f_mag * vx, f_mag * vy)

def buoyancy_force(submerged_volume, fluid_density, g=G):
    # F = rho * V * g (upwards)
    return (0.0, fluid_density * submerged_volume * g)

def drain_rate(hole_area, head, cd=0.61, g=G):
    if head <= 0 or hole_area <= 0:
        return 0.0
    return cd * hole_area * math.sqrt(2 * g * head)

def drain(volume, tank_area, hole_area, hole_height, dt, cd=0.61, g=G):
    # Volume below hole doesn't drain
    v_min = tank_area * hole_height
    v_above = max(0.0, volume - v_min)
    if v_above == 0 or hole_area <= 0:
        return max(0.0, volume)
    
    # Head h = v_above / tank_area
    h0 = v_above / tank_area
    # dh/dt = - (cd * hole_area * sqrt(2gh)) / tank_area
    # Integral: sqrt(h) = sqrt(h0) - (cd * hole_area * sqrt(2g) / (2 * tank_area)) * t
    const = (cd * hole_area * math.sqrt(2 * g)) / (2 * tank_area)
    sqrt_h = max(0.0, math.sqrt(h0) - const * dt)
    v_above_final = tank_area * (sqrt_h**2)
    
    # Result is v_above_final + v_min, but cannot exceed initial volume
    # and cannot be less than min(volume, v_min)
    res = v_above_final + min(volume, v_min)
    return max(0.0, min(volume, res))

def magnetic_force(x1, y1, m1, x2, y2, m2, k=1e-7, min_dist=0.05):
    dx = x1 - x2
    dy = y1 - y2
    dist = math.sqrt(dx**2 + dy**2)
    if dist == 0:
        return (0.0, 0.0)
    
    r_eff = max(dist, min_dist)
    # F = k * m1 * m2 / r^2
    f_mag = (k * m1 * m2) / (r_eff**2)
    # Unit vector from 2 to 1
    return (f_mag * dx / dist, f_mag * dy / dist)

def impact(integrity, energy, toughness):
    damage = energy / toughness
    new_integrity = max(0.0, integrity - damage)
    broken = (new_integrity == 0.0)
    punctured = (not broken and damage >= 0.2)
    return {"integrity": new_integrity, "punctured": punctured, "broken": broken}

def step(bodies, dt, *, fluid_density=1.225, g=G, k_mag=1e-7):
    new_bodies = []
    
    # Pre-calculate forces using starting positions
    forces = []
    for b1 in bodies:
        if b1.get("fixed", False):
            forces.append((0.0, 0.0))
            continue
            
        # Gravity
        fx = 0.0
        fy = -b1["mass"] * g
        
        # Drag
        dfx, dfy = drag_force(b1["vx"], b1["vy"], b1["radius"], fluid_density)
        fx += dfx
        fy += dfy
        
        # Magnetic
        for b2 in bodies:
            if b1 is b2: continue
            mfx, mfy = magnetic_force(b1["x"], b1["y"], b1["magnet"], 
                                     b2["x"], b2["y"], b2["magnet"], k=k_mag)
            fx += mfx
            fy += mfy
            
        forces.append((fx, fy))
        
    for i, b in enumerate(bodies):
        if b.get("fixed", False):
            new_bodies.append(b.copy())
            continue
            
        # Semi-implicit Euler
        fx, fy = forces[i]
        ax = fx / b["mass"]
        ay = fy / b["mass"]
        
        nvx = b["vx"] + ax * dt
        nvy = b["vy"] + ay * dt
        nx = b["x"] + nvx * dt
        ny = b["y"] + nvy * dt
        
        nb = b.copy()
        nb["vx"], nb["vy"] = nvx, nvy
        nb["x"], nb["y"] = nx, ny
        new_bodies.append(nb)
        
    return new_bodies
```

**game/burst/level.py**

```python
import math
from game.burst import physics

def launch_velocity(pull, angle_deg, spring_k, mass):
    # 0.5 * k * pull^2 = 0.5 * m * v^2 => v = pull * sqrt(k/m)
    speed = pull * math.sqrt(spring_k / mass)
    rad = math.radians(angle_deg)
    return (speed * math.cos(rad), speed * math.sin(rad))

def simulate_shot(level, pull, angle_deg, *, dt=0.002, max_time=10.0):
    sling = level["sling"]
    proj_cfg = level["projectile"]
    targets_cfg = level["targets"]
    
    fluid_density = level.get("fluid_density", 1.225)
    ground_y = level.get("ground_y", 0.0)
    drain_time = level.get("drain_time", 5.0)
    hole_area = level.get("hole_area", 5e-4)
    
    vx, vy = launch_velocity(pull, angle_deg, sling["k"], proj_cfg["mass"])
    
    # Current state of the projectile
    p = {
        "x": sling["x"], "y": sling["y"],
        "vx": vx, "vy": vy,
        "mass": proj_cfg["mass"], "radius": proj_cfg["radius"],
        "magnet": proj_cfg["magnet"], "fixed": False
    }
    
    # Create target bodies
    targets = []
    for t in targets_cfg:
        targets.append({
            "id": t["id"], "x": t["x"], "y": t["y"],
            "vx": 0.0, "vy": 0.0, "mass": t["mass"],
            "radius": t["radius"], "magnet": t.get("magnet", 0.0),
            "fixed": True, "toughness": t["toughness"],
            "liquid_l": t.get("liquid_l", 0.0),
            "tank_area": t.get("tank_area", 0.05)
        })
    
    path = [(p["x"], p["y"])]
    t_sim = 0.0
    
    while t_sim < max_time:
        # Simulation step
        bodies = [p] + targets
        next_bodies = physics.step(bodies, dt, fluid_density=fluid_density)
        
        p = next_bodies[0]
        targets = next_bodies[1:]
        
        path.append((p["x"], p["y"]))
        t_sim += dt
        
        # Collision check
        hit_target = None
        for target in targets:
            dist = math.sqrt((p["x"] - target["x"])**2 + (p["y"] - target["y"])**2)
            if dist <= (p["radius"] + target["radius"]):
                hit_target = target
                break
        
        if hit_target:
            # Impact energy: 0.5 * mu * v^2
            mp = p["mass"]
            mt = hit_target["mass"]
            mu = (mp * mt) / (mp + mt)
            speed_sq = p["vx"]**2 + p["vy"]**2
            energy = 0.5 * mu * speed_sq
            
            res = physics.impact(1.0, energy, hit_target["toughness"])
            
            # Drainage
            v0 = hit_target["liquid_l"] / 1000.0
            if res["broken"]:
                drained_l = hit_target["liquid_l"]
            elif res["punctured"]:
                v_rem = physics.drain(v0, hit_target["tank_area"], hole_area, 0.0, drain_time)
                drained_l = 1000.0 * (v0 - v_rem)
            else:
                drained_l = 0.0
            
            score = 0
            if res["broken"]: score += 300
            elif res["punctured"]: score += 100
            score += int(round(drained_l))
            
            return {
                "hit": hit_target["id"],
                "punctured": res["punctured"],
                "broken": res["broken"],
                "integrity": res["integrity"],
                "drained_l": drained_l,
                "score": score,
                "time": t_sim,
                "path": path
            }
        
        if p["y"] - p["radius"] < ground_y:
            break
            
    return {
        "hit": None, "punctured": False, "broken": False,
        "integrity": 1.0, "drained_l": 0.0, "score": 0,
        "time": t_sim, "path": path
    }

def best_shot(level, pulls, angles, **kw):
    best_score = -1
    best_params = None
    
    for pull in pulls:
        for angle in angles:
            res = simulate_shot(level, pull, angle, **kw)
            if res["score"] > best_score:
                best_score = res["score"]
                best_params = {"pull": pull, "angle": angle, "result": res}
                
    return best_params
```

**tests/test_bade_0004_team_a.py**

```python
import pytest
import math
from game.burst import physics, level

def test_drag():
    # Test zero velocity
    assert physics.drag_force(0, 0, 0.1, 1.2) == (0.0, 0.0)
    # Test movement in X (force should be opposite)
    fx, fy = physics.drag_force(10.0, 0.0, 0.1, 1.2)
    assert fx < 0
    assert fy == 0

def test_buoyancy():
    # rho=1000, V=0.001, g=9.81 => F=9.81
    fx, fy = physics.buoyancy_force(0.001, 1000.0)
    assert fx == 0
    assert math.isclose(fy, 9.81)

def test_drain_logic():
    # Test rate
    rate = physics.drain_rate(1e-4, 1.0)
    expected = 0.61 * 1e-4 * math.sqrt(2 * 9.81)
    assert math.isclose(rate, expected)
    
    # Test total drain over time
    # Small tank, big hole
    vol = 0.01
    area = 0.05
    hole = 1e-3
    # v_rem should be less than vol
    v_rem = physics.drain(vol, area, hole, 0.0, 1.0)
    assert v_rem < vol
    assert v_rem >= 0

def test_magnetic():
    # Same point
    assert physics.magnetic_force(0, 0, 1, 0, 0, 1) == (0, 0)
    # Like signs push apart (m1=1, m2=1, p1=(0,0), p2=(1,0) => force on p1 should be in -x)
    fx, fy = physics.magnetic_force(0, 0, 1, 1, 0, 1)
    assert fx < 0
    assert fy == 0
    # Opposite signs pull (m1=1, m2=-1 => force on p1 should be in +x)
    fx, fy = physics.magnetic_force(0, 0, 1, 1, 0, -1)
    assert fx > 0

def test_impact():
    # Low energy -> no puncture
    res = physics.impact(1.0, 1.0, 100.0) # damage = 0.01
    assert not res["punctured"]
    assert not res["broken"]
    assert res["integrity"] == 0.99
    
    # Medium energy -> puncture
    res = physics.impact(1.0, 30.0, 100.0) # damage = 0.3
    assert res["punctured"]
    assert not res["broken"]
    assert res["integrity"] == 0.7
    
    # High energy -> break
    res = physics.impact(1.0, 150.0, 100.0) # damage = 1.5
    assert res["broken"]
    assert res["integrity"] == 0.0

def test_step_physics():
    # Projectile falling under gravity
    b = [{"x": 0.0, "y": 10.0, "vx": 0.0, "vy": 0.0, "mass": 1.0, "radius": 0.1, "magnet": 0.0, "fixed": False}]
    dt = 0.1
    out = physics.step(b, dt)
    # v = 0 + (-9.81)*0.1 = -0.981
    # y = 10 + (-0.981)*0.1 = 9.9019
    assert math.isclose(out[0]["vy"], -0.981)
    assert math.isclose(out[0]["y"], 9.9019)

def test_simulate_shot_hit():
    lv = {
        "sling": {"x": 0.0, "y": 1.0, "k": 1000.0},
        "projectile": {"mass": 1.0, "radius": 0.1, "magnet": 0.0},
        "targets": [
            {"id": "t1", "x": 2.0, "y": 1.0, "radius": 0.5, "mass": 10.0, "toughness": 10.0, "liquid_l": 10.0}
        ]
    }
    # High velocity hit
    res = level.simulate_shot(lv, 2.0, 0.0)
    assert res["hit"] == "t1"
    assert res["score"] > 0
    assert len(res["path"]) > 1

def test_simulate_shot_miss():
    lv = {
        "sling": {"x": 0.0, "y": 1.0, "k": 10.0},
        "projectile": {"mass": 1.0, "radius": 0.1, "magnet": 0.0},
        "targets": [
            {"id": "t1", "x": 10.0, "y": 1.0, "radius": 0.1, "mass": 10.0, "toughness": 10.0}
        ]
    }
    # Low velocity, will hit ground
    res = level.simulate_shot(lv, 0.1, 0.0)
    assert res["hit"] is None
    assert res["score"] == 0
```

Tests:
```json
{
 "ok": true,
 "rc": 0,
 "seconds": 0.3,
 "summary": "11 passed in 0.04s",
 "failed": [],
 "failed_ids": [],
 "tail": "...........                                                              [100%]\n11 passed in 0.04s\n"
}
```

## Team A - revision

Revision by gemini-3.8-flash

Error: no change (review not accepted)

## Team A: what it learned

- gemini/gemini-3.5-flash: The Torricelli drain requires a careful closed-form integration to maintain accuracy over large time steps, as simple Euler integration would diverge significantly.

## Team A's review of team B (by gemini-3.5-flash)

```json
{
 "by": "gemini/gemini-3.5-flash",
 "points": {
  "better": "Use of the exact closed-form solution for Torricelli draining instead of numerical integration.",
  "overlooked": "none",
  "efficiency": "none",
  "security": "none",
  "dependencies": "none",
  "requirements": "all met",
  "failure": "none",
  "adopt": "closed-form drainage solution"
 },
 "raw": "BETTER: Use of the exact closed-form solution for Torricelli draining instead of numerical integration.\nOVERLOOKED: none\nEFFICIENCY: none\nSECURITY: none\nDEPENDENCIES: none\nREQUIREMENTS: all met\nFAILURE: none\nADOPT: closed-form drainage solution"
}
```

## Team B - round 0

Round 0 by gemma-4-31b-it

Reasoning:
```
Burst Physics Engine: I implemented the physics core and level simulation according to the specifications. The physics layer uses semi-implicit Euler for movement and a closed-form solution for Torricelli's drainage to ensure accuracy across any time step. The level layer manages the shot lifecycle, collision detection, and scoring based on impact energy and liquid loss.
LEARNED: The closed-form solution for the draining tank is essential; using simple Euler integration for drainage would require extremely small sub-steps to maintain the 1% accuracy requirement for large dt.
```

Code:

**game/burst/physics.py**

```python
import math

G = 9.81

def drag_force(vx, vy, radius, fluid_density, cd=0.47):
    v_mag = math.sqrt(vx*vx + vy*vy)
    if v_mag == 0:
        return (0.0, 0.0)
    area = math.pi * (radius**2)
    f_mag = 0.5 * fluid_density * cd * area * v_mag * v_mag
    return (-f_mag * vx / v_mag, -f_mag * vy / v_mag)

def buoyancy_force(submerged_volume, fluid_density, g=G):
    return (0.0, fluid_density * submerged_volume * g)

def drain_rate(hole_area, head, cd=0.61, g=G):
    if head <= 0 or hole_area <= 0:
        return 0.0
    return cd * hole_area * math.sqrt(2 * g * head)

def drain(volume, tank_area, hole_area, hole_height, dt, cd=0.61, g=G):
    if hole_area <= 0 or tank_area <= 0:
        return max(0.0, volume)
    
    v_base = tank_area * hole_height
    v0 = volume
    if v0 <= v_base:
        return max(0.0, v0)
    
    # Closed form of dV/dt = -cd * A_hole * sqrt(2*g*(V/A_tank - h_hole))
    # Let V_rel = V - v_base
    # dV_rel/dt = -C * sqrt(V_rel) where C = cd * A_hole * sqrt(2*g/A_tank)
    # 2*sqrt(V_rel) = -C*t + 2*sqrt(V_rel_0)
    c = cd * hole_area * math.sqrt(2 * g / tank_area)
    sqrt_v_rel_0 = math.sqrt(v0 - v_base)
    sqrt_v_rel_t = sqrt_v_rel_0 - (c * dt / 2.0)
    
    v_rel_t = max(0.0, sqrt_v_rel_t)**2
    return v_base + v_rel_t

def magnetic_force(x1, y1, m1, x2, y2, m2, k=1e-7, min_dist=0.05):
    dx = x1 - x2
    dy = y1 - y2
    dist_sq = dx*dx + dy*dy
    if dist_sq == 0:
        return (0.0, 0.0)
    
    dist = math.sqrt(dist_sq)
    eff_dist = max(dist, min_dist)
    
    # Magnitude k * m1 * m2 / r^2
    # Unit vector from 2 to 1: (dx/dist, dy/dist)
    f_mag = (k * m1 * m2) / (eff_dist**2)
    return (f_mag * dx / dist, f_mag * dy / dist)

def impact(integrity, energy, toughness):
    damage = energy / toughness
    new_integrity = max(0.0, integrity - damage)
    broken = (new_integrity == 0.0)
    punctured = (not broken and damage >= 0.2)
    return {"integrity": new_integrity, "punctured": punctured, "broken": broken}

def step(bodies, dt, *, fluid_density=1.225, g=G, k_mag=1e-7):
    # Calculate all forces first using current positions
    forces = []
    for i, b1 in enumerate(bodies):
        if b1['fixed']:
            forces.append((0.0, 0.0))
            continue
            
        # Gravity
        fx, fy = 0.0, -b1['mass'] * g
        
        # Drag
        dfx, dfy = drag_force(b1['vx'], b1['vy'], b1['radius'], fluid_density)
        fx += dfx
        fy += dfy
        
        # Magnetic
        for j, b2 in enumerate(bodies):
            if i == j: continue
            mfx, mfy = magnetic_force(b1['x'], b1['y'], b1['magnet'], 
                                      b2['x'], b2['y'], b2['magnet'], k=k_mag)
            fx += mfx
            fy += mfy
            
        forces.append((fx, fy))
        
    # Semi-implicit Euler
    new_bodies = []
    for i, b in enumerate(bodies):
        new_b = b.copy()
        if not b['fixed']:
            fx, fy = forces[i]
            # v += F/m * dt
            new_b['vx'] = b['vx'] + (fx / b['mass']) * dt
            new_b['vy'] = b['vy'] + (fy / b['mass']) * dt
            # x += v_new * dt
            new_b['x'] = b['x'] + new_b['vx'] * dt
            new_b['y'] = b['y'] + new_b['vy'] * dt
        new_bodies.append(new_b)
        
    return new_bodies
```

**game/burst/level.py**

```python
import math
from game.burst import physics

def launch_velocity(pull, angle_deg, spring_k, mass):
    # 0.5 * k * pull^2 = 0.5 * m * v^2  => v = pull * sqrt(k/m)
    speed = pull * math.sqrt(spring_k / mass)
    rad = math.radians(angle_deg)
    return (speed * math.cos(rad), speed * math.sin(rad))

def simulate_shot(level, pull, angle_deg, *, dt=0.002, max_time=10.0):
    sling = level['sling']
    proj_cfg = level['projectile']
    fluid_density = level.get('fluid_density', 1.225)
    ground_y = level.get('ground_y', 0.0)
    drain_time = level.get('drain_time', 5.0)
    hole_area = level.get('hole_area', 5e-4)
    
    vx, vy = launch_velocity(pull, angle_deg, sling['k'], proj_cfg['mass'])
    
    # Initial State
    projectile = {
        'x': sling['x'], 'y': sling['y'], 
        'vx': vx, 'vy': vy, 
        'mass': proj_cfg['mass'], 'radius': proj_cfg['radius'], 
        'magnet': proj_cfg['magnet'], 'fixed': False
    }
    
    targets = []
    for t in level['targets']:
        targets.append({
            'id': t['id'], 'x': t['x'], 'y': t['y'], 
            'radius': t['radius'], 'mass': t['mass'], 
            'toughness': t['toughness'], 'magnet': t.get('magnet', 0), 
            'fixed': True, 'liquid_l': t.get('liquid_l', 0), 
            'tank_area': t.get('tank_area', 0.05)
        })
        
    path = [(projectile['x'], projectile['y'])]
    sim_time = 0.0
    
    hit_id = None
    punctured = False
    broken = False
    integrity = 1.0
    drained_l = 0.0
    
    while sim_time < max_time:
        # Physics step
        bodies = [projectile] + targets
        next_bodies = physics.step(bodies, dt, fluid_density=fluid_density)
        
        projectile = next_bodies[0]
        targets = next_bodies[1:]
        sim_time += dt
        path.append((projectile['x'], projectile['y']))
        
        # Collision check
        collision_target = None
        for t in targets:
            dist = math.sqrt((projectile['x'] - t['x'])**2 + (projectile['y'] - t['y'])**2)
            if dist <= (projectile['radius'] + t['radius']):
                collision_target = t
                break
        
        if collision_target:
            hit_id = collision_target['id']
            # Impact energy
            mp = projectile['mass']
            mt = collision_target['mass']
            mu = (mp * mt) / (mp + mt)
            speed_sq = projectile['vx']**2 + projectile['vy']**2
            energy = 0.5 * mu * speed_sq
            
            res = physics.impact(1.0, energy, collision_target['toughness'])
            integrity = res['integrity']
            punctured = res['punctured']
            broken = res['broken']
            
            # Drainage
            v0 = collision_target['liquid_l'] / 1000.0
            if broken:
                drained_l = collision_target['liquid_l']
            elif punctured:
                v_final = physics.drain(v0, collision_target['tank_area'], hole_area, 0.0, drain_time)
                drained_l = 1000.0 * (v0 - v_final)
            else:
                drained_l = 0.0
            
            break
            
        if (projectile['y'] - projectile['radius']) < ground_y:
            break
            
    score = 0
    if hit_id:
        score = (300 if broken else (100 if punctured else 0)) + round(drained_l)
        
    return {
        "hit": hit_id,
        "punctured": punctured,
        "broken": broken,
        "integrity": integrity,
        "drained_l": drained_l,
        "score": int(score),
        "time": sim_time,
        "path": path
    }

def best_shot(level, pulls, angles, **kw):
    best_s = -1
    best_p = None
    best_a = None
    best_res = None
    
    for p in pulls:
        for a in angles:
            res = simulate_shot(level, p, a, **kw)
            if res['score'] > best_s:
                best_s = res['score']
                best_p = p
                best_a = a
                best_res = res
                
    return {"pull": best_p, "angle": best_a, "result": best_res}
```

**tests/test_bade_0004_team_b.py**

```python
import pytest
import math
from game.burst import physics, level

def test_drain_closed_form():
    # Test that drain handles large dt accurately (Torricelli closed form)
    # Tank: area 1.0, hole 0.1, volume 1.0, dt 1.0
    # v_rel_0 = 1.0, C = 0.61 * 0.1 * sqrt(2*9.81/1) = 0.061 * 4.429 = 0.270
    # sqrt(v_rel_t) = 1.0 - (0.270 * 1.0 / 2) = 1.0 - 0.135 = 0.865
    # v_rel_t = 0.748
    v_res = physics.drain(1.0, 1.0, 0.1, 0.0, 1.0)
    assert math.isclose(v_res, 0.748, abs_tol=0.01)

def test_magnetic_repulsion():
    # Same signs should push apart
    # Body 1 at (0,0), Body 2 at (0.1, 0), both magnet=1.0
    # Force on 1 from 2 should be in -x direction
    fx, fy = physics.magnetic_force(0, 0, 1.0, 0.1, 0, 1.0)
    assert fx < 0 and math.isclose(fy, 0)

def test_magnetic_attraction():
    # Opposite signs should pull together
    # Body 1 at (0,0), Body 2 at (0.1, 0), magnet 1.0 and -1.0
    # Force on 1 from 2 should be in +x direction
    fx, fy = physics.magnetic_force(0, 0, 1.0, 0.1, 0, -1.0)
    assert fx > 0 and math.isclose(fy, 0)

def test_impact_logic():
    # Toughness 100, energy 20 -> damage 0.2 -> punctured
    res = physics.impact(1.0, 20.0, 100.0)
    assert res['punctured'] is True
    assert res['broken'] is False
    assert res['integrity'] == 0.8
    
    # Toughness 100, energy 110 -> damage 1.1 -> broken
    res = physics.impact(1.0, 110.0, 100.0)
    assert res['broken'] is True
    assert res['integrity'] == 0.0

def test_simulate_shot_ground():
    lv = {
        "sling": {"x": 0.0, "y": 0.5, "k": 100.0}, 
        "projectile": {"mass": 1.0, "radius": 0.1, "magnet": 0.0},
        "targets": [],
        "ground_y": 0.0
    }
    # Shot fired slightly up, should eventually hit ground
    res = level.simulate_shot(lv, 0.1, 10.0)
    assert res['hit'] is None
    assert res['path'][-1][1] - 0.1 < 0.1 # roughly ground level

def test_simulate_shot_hit_and_score():
    lv = {
        "sling": {"x": 0.0, "y": 1.0, "k": 1000.0}, 
        "projectile": {"mass": 1.0, "radius": 0.1, "magnet": 0.0},
        "targets": [{
            "id": "t1", "x": 2.0, "y": 1.0, "radius": 0.5, "mass": 10.0, "toughness": 10.0,
            "liquid_l": 10.0, "tank_area": 0.1
        }]
    }
    # High power shot to break target
    res = level.simulate_shot(lv, 1.0, 0.0) 
    assert res['hit'] == "t1"
    assert res['broken'] is True
    assert res['drained_l'] == 10.0
    assert res['score'] == 310

def test_best_shot():
    lv = {
        "sling": {"x": 0.0, "y": 1.0, "k": 100.0}, 
        "projectile": {"mass": 1.0, "radius": 0.1, "magnet": 0.0},
        "targets": [{
            "id": "t1", "x": 5.0, "y": 1.0, "radius": 0.5, "mass": 10.0, "toughness": 100.0
        }]
    }
    pulls = [0.1, 0.5]
    angles = [0.0, 45.0]
    best = level.best_shot(lv, pulls, angles)
    assert "pull" in best and "angle" in best and "result" in best
```

Tests:
```json
{
 "ok": true,
 "rc": 0,
 "seconds": 0.31,
 "summary": "10 passed in 0.04s",
 "failed": [],
 "failed_ids": [],
 "tail": "..........                                                               [100%]\n10 passed in 0.04s\n"
}
```

## Team B - revision

Revision by openrouter:liquid/lfm-3-1.7b:free

Error: ProviderError: openrouter: HTTP 429: b'{"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"liquid/lfm-3-1.7b:free is temporarily rate-limited upstream. Please retry shortly, or add your own p

## Team B: what it learned

- gemini/gemma-4-31b-it: The closed-form solution for the draining tank is essential; using simple Euler integration for drainage would require extremely small sub-steps to maintain the 1% accuracy requirement for large dt.

## Team B's review of team A (by gemma-4-31b-it)

```json
{
 "by": "gemini/gemma-4-31b-it",
 "points": {
  "better": "none",
  "overlooked": "none",
  "efficiency": "none",
  "security": "none",
  "dependencies": "none",
  "requirements": "all met",
  "failure": "none",
  "adopt": "none"
 },
 "raw": "BETTER: none\nOVERLOOKED: none\nEFFICIENCY: none\nSECURITY: none\nDEPENDENCIES: none\nREQUIREMENTS: all met\nFAILURE: none\nADOPT: none"
}
```

## Convergence

```json
{
 "candidates": [
  {
   "name": "foundation:A+top:A",
   "excluded_tests": [],
   "contract": {
    "ok": true,
    "rc": 0,
    "seconds": 0.24,
    "summary": "3 passed in 0.02s",
    "failed": [],
    "failed_ids": [],
    "tail": "...                                                                      [100%]\n3 passed in 0.02s\n"
   },
   "cross": {
    "tests/test_bade_0004_team_a.py": {
     "ok": true,
     "rc": 0,
     "seconds": 0.22,
     "summary": "8 passed in 0.02s",
     "failed": [],
     "failed_ids": [],
     "tail": "........                                                                 [100%]\n8 passed in 0.02s\n"
    },
    "tests/test_bade_0004_team_b.py": {
     "ok": true,
     "rc": 0,
     "seconds": 0.23,
     "summary": "7 passed in 0.02s",
     "failed": [],
     "failed_ids": [],
     "tail": ".......                                                                  [100%]\n7 passed in 0.02s\n"
    }
   },
   "security": {
    "ok": true,
    "findings": [],
    "error": ""
   },
   "regression": null,
   "eligible": true,
   "tests_passed": 18,
   "tests_failed": 0,
   "lines": 234,
   "contract_seconds": 0.24,
   "causes": [],
   "blame": []
  },
  {
   "name": "foundation:A+top:B",
   "excluded_tests": [],
   "contract": {
    "ok": true,
    "rc": 0,
    "seconds": 0.24,
    "summary": "3 passed in 0.02s",
    "failed": [],
    "failed_ids": [],
    "tail": "...                                                                      [100%]\n3 passed in 0.02s\n"
   },
   "cross": {
    "tests/test_bade_0004_team_a.py": {
     "ok": true,
     "rc": 0,
     "seconds": 0.22,
     "summary": "8 passed in 0.02s",
     "failed": [],
     "failed_ids": [],
     "tail": "........                                                                 [100%]\n8 passed in 0.02s\n"
    },
    "tests/test_bade_0004_team_b.py": {
     "ok": true,
     "rc": 0,
     "seconds": 0.23,
     "summary": "7 passed in 0.02s",
     "failed": [],
     "failed_ids": [],
     "tail": ".......                                                                  [100%]\n7 passed in 0.02s\n"
    }
   },
   "security": {
    "ok": true,
    "findings": [],
    "error": ""
   },
   "regression": null,
   "eligible": true,
   "tests_passed": 18,
   "tests_failed": 0,
   "lines": 239,
   "contract_seconds": 0.24,
   "causes": [],
   "blame": []
  },
  {
   "name": "foundation:B+top:A",
   "excluded_tests": [],
   "contract": {
    "ok": true,
    "rc": 0,
    "seconds": 0.23,
    "summary": "3 passed in 0.02s",
    "failed": [],
    "failed_ids": [],
    "tail": "...                                                                      [100%]\n3 passed in 0.02s\n"
   },
   "cross": {
    "tests/test_bade_0004_team_a.py": {
     "ok": true,
     "rc": 0,
     "seconds": 0.23,
     "summary": "8 passed in 0.02s",
     "failed": [],
     "failed_ids": [],
     "tail": "........                                                                 [100%]\n8 passed in 0.02s\n"
    },
    "tests/test_bade_0004_team_b.py": {
     "ok": true,
     "rc": 0,
     "seconds": 0.25,
     "summary": "7 passed in 0.02s",
     "failed": [],
     "failed_ids": [],
     "tail": ".......                                                                  [100%]\n7 passed in 0.02s\n"
    }
   },
   "security": {
    "ok": true,
    "findings": [],
    "error": ""
   },
   "regression": null,
   "eligible": true,
   "tests_passed": 18,
   "tests_failed": 0,
   "lines": 226,
   "contract_seconds": 0.23,
   "causes": [],
   "blame": []
  },
  {
   "name": "foundation:B+top:B",
   "excluded_tests": [],
   "contract": {
    "ok": true,
    "rc": 0,
    "seconds": 0.23,
    "summary": "3 passed in 0.02s",
    "failed": [],
    "failed_ids": [],
    "tail": "...                                                                      [100%]\n3 passed in 0.02s\n"
   },
   "cross": {
    "tests/test_bade_0004_team_a.py": {
     "ok": true,
     "rc": 0,
     "seconds": 0.22,
     "summary": "8 passed in 0.02s",
     "failed": [],
     "failed_ids": [],
     "tail": "........                                                                 [100%]\n8 passed in 0.02s\n"
    },
    "tests/test_bade_0004_team_b.py": {
     "ok": true,
     "rc": 0,
     "seconds": 0.21,
     "summary": "7 passed in 0.02s",
     "failed": [],
     "failed_ids": [],
     "tail": ".......                                                                  [100%]\n7 passed in 0.02s\n"
    }
   },
   "security": {
    "ok": true,
    "findings": [],
    "error": ""
   },
   "regression": null,
   "eligible": true,
   "tests_passed": 18,
   "tests_failed": 0,
   "lines": 231,
   "contract_seconds": 0.23,
   "causes": [],
   "blame": []
  }
 ],
 "ts": "2026-12-11T07:05:10Z"
}
```

## Selection

```json
{
 "chosen": "foundation:B+top:A",
 "decided_by": "council vote",
 "votes": [
  {
   "by": "openrouter:nvidia/nemotron-3.5-super-vl:free",
   "choice": "foundation:B+top:A",
   "said": "foundation:B+top:A",
   "reason": "All four candidates pass all 18 tests with 0 security findings, so the decision rests on code quality and efficiency. Foundation B's drain is the most robust (guards tank_area <= 0 and uses the exact closed-form Torricelli solution), and paired with top A it is the smallest (226 lines) and fastest (0.23 s) eligible option, with identical correct test behavior to the others."
  }
 ],
 "tally": {
  "foundation:A+top:A": 0,
  "foundation:A+top:B": 0,
  "foundation:B+top:A": 1,
  "foundation:B+top:B": 0
 },
 "evidence_order": [
  "foundation:B+top:A",
  "foundation:B+top:B",
  "foundation:A+top:A",
  "foundation:A+top:B"
 ],
 "ts": "2026-12-11T07:05:43Z"
}
```

## Integration

```json
{
 "upgrade": 4,
 "state": "tested",
 "tests_passed": true,
 "files": [
  "game/burst/physics.py",
  "game/burst/level.py",
  "tests/test_bade_0004_contract.py",
  "tests/test_bade_0004_team_a.py",
  "tests/test_bade_0004_team_b.py"
 ],
 "ts": "2026-12-11T07:07:50Z"
}
```
