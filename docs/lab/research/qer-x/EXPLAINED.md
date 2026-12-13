# QER-X in plain words

What this project is, how each idea works, what the computer experiments found, and what is still unknown. Written
12-13 December 2026 for the creator. Every number comes from the report ([`STAGE-2-REPORT.md`](STAGE-2-REPORT.md)) and
can be rerun from the repository. **Nothing has been built or measured yet: these are computer simulations and
published papers.**

## 1. The idea in one paragraph

Things around us shake: motors, pumps, vehicles, bridges, footsteps. A small device can sit on something that
shakes and turn part of that shaking into electricity, enough to run a sensor without a battery. The original
design note asked whether a cleverer device (several springs-and-weights linked together, magnets and crystals that
make electricity when squeezed, and electronics that "grab" the charge at exactly the right moment) could collect a
much bigger share of that shaking than a simple one.

## 2. How a vibration harvester works

Picture a weight on a spring, inside a box bolted to a shaking machine.

- **Resonance.** Every weight-on-a-spring has a natural rhythm, like a child's swing. If the machine shakes at that
  same rhythm, the weight swings a lot, just as small, well-timed pushes make a swing go high. If the rhythm is off,
  the weight barely moves.
- **Turning motion into electricity.** Either a magnet moves through a coil (like a bicycle dynamo), or a crystal is
  bent and squeezed (piezoelectric, like the click of a gas-lighter). Either way, collecting electricity acts as a
  brake on the weight: every bit of electricity taken out slows it down a little.
- **Losses.** Some motion is always lost as heat (air drag, flexing metal, friction). That is the leak in the bucket.

## 3. The ceiling: why you cannot just keep adding cleverness

The machine pushes on the device, and the device can only take as much energy as that push delivers. For a shaking
of a given strength there is a hard maximum, and it depends on just two things:

- **How heavy the moving weight is** (a heavier weight gets a bigger push), and
- **How leaky the device is** (less heat loss means more left over for electricity).

The best possible device collects exactly half of what it can draw from the shaking and loses the other half as heat
(for a 10 gram weight shaken gently at 50 times a second, that ceiling is about 0.2 milliwatts). Extra springs, magnets, nonlinear tricks and smart
electronics can **move energy around**, but none of them can lift that ceiling. The project proved this on paper,
then checked it on every one of tens of thousands of simulated designs: none ever went above it. This is energy
conservation at work, and it is why the project never labels moving energy around as making new energy. (One
possible exception, a weight on a spring inside another weight, raises the ceiling itself; section 7 explains why
it depends on a detail nobody has measured yet.)

## 4. The tricks the design note proposed, and what each really does

| Trick | In plain words | What the simulations found |
|---|---|---|
| **Two or more linked resonators** | Two swings tied together, each with its own rhythm, so one of them responds when the shaking changes speed | Catches more when the shaking speed drifts, but each swing is lighter, so each catches less at its best. Net gain over a properly designed single swing: a few percent, up to 13-19 % at exactly the shaking strength it was designed for, but that gain disappears or reverses when the shaking is half or twice as strong. The one gain that held at every strength: 6 % |
| **2:1 internal resonance** | One swing's rhythm is exactly twice the other's, so they hand energy back and forth | The published "+100 % power" was compared with a poorly tuned device. Against a well-tuned one: no gain at a steady speed; with drift up to 17-19 %, but only at the shaking strength it was designed for and only if it starts on the right "branch" (swept slowly, it settles lower). At half or double strength it does worse than the simple design |
| **Nonlinear springs** (springs that stiffen as they stretch) | The swing's rhythm changes with how far it swings, so it can follow a drifting speed | Same story: up to 13 % at the design strength, 42 % worse at half strength; 6 % that holds at every strength |
| **Smart switching electronics** (SSHI, SECE) | Collect the charge at the moment the crystal is squeezed hardest | Big gains (4x to 9x) on a stiff device that is hard to slow down. On a device that already collects enough to slow itself, the gain disappears: the ceiling again |
| **Harvesting harder than "matched"** | Brake the swing more strongly than the textbook says | The quiet winner: it widens the range of speeds the device answers, giving 1.3x a conventional device under drift, for free |
| **A resonator that retunes itself** | A swing that shortens or lengthens its own ropes to keep matching the shaking | The big prize: 2.6x the best passive device with ±10 % speed drift, 5x with ±25 % drift. But the retuning itself uses power |

## 5. The one number that now decides the project

A self-tuning device only wins if the tuning uses less power than it gains. For the 10 gram test device the
break-even is about **120 to 160 microwatts** on average (0.12 to 0.16 thousandths of a watt). A moving-magnet
motor, a crystal that stiffens when charged, or a bank of switched capacitors might come in under that; nobody has
measured it for a device like this. That is the hive's top task now (`qerx-control-power`).

One example of why it matters: nitinol (the "memory metal" that changes stiffness when warmed) could retune a
spring, but heating a thin nitinol wire 30 degrees costs roughly 12 to 118 milliwatts, about 100 to 1000 times the
break-even. Heat-driven tuning only makes sense if it is done rarely and then held without power.

## 6. Are the numbers trustworthy?

- **Energy books.** Every run counts the energy going in, the heat, the electricity and the energy stored in the
  swing, and they must balance (to better than 1 part in 10,000) or the run is thrown out.
- **A second, separately written solver** recomputes the best designs and agrees within 0.4 % (one
  design: 2.8 %, flagged in the report).
- **Two different search methods** on the same budget; where they disagreed, the search was rerun longer and wider.
- **Stress tests:** weaker and stronger shaking, more or less heat loss, and 1 % errors in the springs.
- **The hive's own critics** (its adversarial division) have a task to attack these results.
- **What is not modelled yet:** real electronics losses (diode drops, coil resistance), the real shape of magnetic
  forces, material hysteresis and heat, and random shaking (real machines rarely shake at a single clean speed).

## 7. Heavier, magnetic and "reactive" materials (the creator's question)

**Short answer: the material that helps most is simply the heaviest one, and that is tungsten, a safe solid
metal, not mercury.** Liquids, magnetic liquids and nitinol cannot lift the ceiling; a few of them are useful for
other reasons.

**Why weight is the lever.** The ceiling grows with the moving weight: the shaking pushes harder on a heavier
weight. In the same size of device:

| Moving weight (same size) | Weight | Power vs plain steel |
|---|---|---|
| Plain steel | 10 g | 1x |
| Tungsten (solid) | 24.6 g | 2.5x (up to 6x if the mounting's friction does not grow with weight) |
| Steel filled with mercury | 15 g | 1.5x (up to 2.2x) |
| Steel filled with liquid metal (galinstan), ferrofluid or water | 9.6-9.9 g | slightly less than steel |

**Does a liquid sloshing inside help?** With what a real liquid in a fingertip-sized cavity can do (it sloshes at
about 10-25 times a second and loses energy as it does), no: the best design keeps the liquid still, so it only
counts as weight. In an idealised version where the liquid behaves like a stiff, low-friction spring inside the
weight, the computer found up to 49 % more; tracing that showed it is not the liquid but the "weight on a spring
inside a weight on a spring" layout, and it only works if that inner spring loses unusually little energy. With the
usual way springs lose energy it gives nothing. A real measurement would settle it; the hive has that as a task.

**Ferrofluid** (iron nanoparticles in oil) is magnetic, so its motion can drive a coil, and it makes an excellent
near-frictionless bearing: published devices got 4-8 % more power and far less wear from it. That is its real use.

**Mercury** is dense and conducts electricity, but tungsten is denser, and gallium alloys (galinstan) do its liquid
job with low toxicity. Mercury vapour is poisonous and mercury products are being phased out worldwide, so the hive
will not propose it.

**Mixing them.** Mercury and ferrofluid do not mix: the ferrofluid just floats on top as a separate layer. Iron
particles in mercury ("magnetic mercury") have been made; the safe modern version is gallium alloy with iron or
nickel particles. It could make a heavy, magnetically steerable liquid weight, useful for tuning, not for more
energy.

**Nitinol nanoparticles.** Nitinol (the "memory metal") is not magnetic, floats on mercury, and its shape
change weakens and shifts when its grains get below about a ten-thousandth of a millimetre, and loose particles in a
liquid cannot pass a shape change to a spring. So it does not make a useful fluid. As a solid spring it can retune a
resonator by about a fifth, but it is driven by heat, and keeping it warm costs 100 to 1000 times the power budget
a self-tuning device can afford. It only makes sense where heat is free, such as on a hot machine.

**The "more reactive" materials** (magnetic shape-memory alloys such as nickel-manganese-gallium, magnetostrictive
metals that stretch in a magnetic field, rubbers that stiffen near a magnet) convert or retune; none adds energy.
Their real place is the self-tuning design, if their tuning power is small enough.

## 8. What happens next

1. Model real tuning mechanisms with their own power draw (moving magnet, piezoelectric stiffener, capacitor bank)
   and see which come in under the break-even.
2. If one does: a single tunable resonator on a shaker table, measured against the same resonator untuned. **This
   needs the creator's explicit approval; nothing is bought or built without it.**
3. Find out how much energy a stiff inner spring really loses (it decides whether the "weight inside a weight"
   layout beats one resonator); hive task `qerx-nested-loss`.
4. Test random (real-world) shaking, real electronics losses and magnetic force shapes.
