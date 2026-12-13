# QER-X in plain words

What this project is, how each idea works, what the computer experiments found, and what is still unknown. Written
12 December 2026 for the creator. Every number comes from the report ([`STAGE-2-REPORT.md`](STAGE-2-REPORT.md)) and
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
conservation at work, and it is why the project never labels moving energy around as making new energy.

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
- **A second, separately written solver** recomputes the best designs and agrees within 0.4 %.
- **Two different search methods** on the same budget; where they disagreed, the search was rerun longer and wider.
- **Stress tests:** weaker and stronger shaking, more or less heat loss, and 1 % errors in the springs.
- **The hive's own critics** (its adversarial division) have a task to attack these results.
- **What is not modelled yet:** real electronics losses (diode drops, coil resistance), the real shape of magnetic
  forces, material hysteresis and heat, and random shaking (real machines rarely shake at a single clean speed).

## 7. Heavier, magnetic and "reactive" materials (the creator's question)

MATERIALS_PLACEHOLDER

## 8. What happens next

1. Model real tuning mechanisms with their own power draw (moving magnet, piezoelectric stiffener, capacitor bank)
   and see which come in under the break-even.
2. If one does: a single tunable resonator on a shaker table, measured against the same resonator untuned. **This
   needs the creator's explicit approval; nothing is bought or built without it.**
3. Test random (real-world) shaking, real electronics losses and magnetic force shapes.
