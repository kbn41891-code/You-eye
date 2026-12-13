# Work task 47: QER-X Division C (Piezoelectric Conversion): independent hypotheses

| Field | Value |
|---|---|
| Record | work-47 |
| Type | Work task |
| Started | 2026-12-13T06:52:07Z |
| Active on | 2026-12-13 |
| Outcome | in_review |
| File | team-memory/2026-12-13/work-0047-qer-x-division-c-piezoelectric-conversion-indepe.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |
| gemini-3.6-flash | worker (individual) |
| gemini-3.6-flash | author (individual) |

### Contents

1. The task
2. Review chain (who checks whom)
3. The work (by gemini-3.6-flash, round 1)
4. Timeline

## The task

Division: reasoning  |  Priority: 7  |  Added by: the work feeder (hive)

```
QER-X Stage 2 (creator's research directive; project page docs/lab/research/qer-x/README.md). You are Division C, Piezoelectric Conversion: quartz and other piezoelectric materials, resonant electrical response, electromechanical coupling, electrical loading and conversion efficiency. Write YOUR division's hypotheses before reading any other division's work: the eight divisions write in parallel and must stay independent (directive Section 2). For each hypothesis give: the statement, the physical mechanism, a measurable prediction, what result would refute it, and the published evidence (with DOIs). Then name the three simulations or measurements that would teach the most. Every hypothesis must respect energy conservation: redistributing energy is not creating it. Judged on: independence, falsifiability, sources.
```

## Review chain (who checks whom)

```json
{
 "division": "reasoning",
 "author": "gemini-3.6-flash",
 "peers": [
  "gemma-4-31b-it",
  "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free"
 ],
 "checkers": [
  "groq:openai/gpt-oss-120b",
  "gemini-3-flash-preview",
  "gemini-3.1-flash-lite",
  "gemini-3.8-flash"
 ],
 "open_floor": "gemini-3.1-flash-lite-preview",
 "automatic": null,
 "final": "claude"
}
```

## The work (by gemini-3.6-flash, round 1)

```
# QER-X Division C: Piezoelectric Conversion
**Domain Scope:** Quartz and alternative piezoelectric materials (e.g., PZT-8, PMN-PT), crystal cuts (X-cut, AT-cut, SC-cut), electromechanical coupling parameters ($k^2$, $d_{33}$, $g_{33}$, $e_{ij}$), resonant electrical response, mechanical quality factor ($Q_m$), dynamic stress limits, electrical impedance matching, and conversion efficiency.

---

## Division C Hypotheses

### Hypothesis C1: High-Strain Q-Factor Retention in Quartz vs. Ferroelectric Ceramics
* **Statement:** Under high-amplitude dynamic stress drive ($\sigma_{dyn} > 20\text{ MPa}$ near mechanical resonance), single-crystal quartz ($\alpha$-quartz) maintains a significantly higher mechanical-to-electrical conversion efficiency ($\eta_{m\to e} > 85\%$) than ferroelectric ceramics (PZT-8) or relaxor ferroelectric single crystals (PMN-PT), despite quartz having a much lower intrinsic electromechanical coupling factor ($k_{11}^2 \approx 0.01$ vs. $k_{33}^2 \approx 0.50–0.90$).
* **Physical Mechanism:** Non-centrosymmetric $\alpha$-quartz lacks ferroelectric domains. Its piezoelectricity arises purely from ionic lattice displacement without domain-wall motion. Consequently, quartz exhibits negligible stress-induced dielectric loss ($\tan \delta < 10^{-4}$) and maintains a mechanical quality factor $Q_m > 10^5$ under heavy stress. In contrast, PZT-8 and PMN-PT experience non-linear domain-wall sliding and irreversible depoling at high mechanical strain rates ($\varepsilon > 5 \times 10^{-4}$), causing severe mechanical damping ($Q_m$ drops from $>1000$ to $<150$) and elevated internal thermal dissipation ($P_{loss} = \frac{1}{2} \omega C_0 V^2 \tan \delta$). At resonance, the effective conversion figure of merit is governed by the product $k_{eff}^2 \cdot Q_m$. Because quartz retains $Q_m \sim 10^5$, its product $k_{eff}^2 Q_m \approx 10^3$ exceeds that of stress-degraded PZT ($k_{eff}^2 Q_m \approx 0.5 \times 150 = 75$), resulting in superior energy transfer per cycle under extreme mechanical drive.
* **Measurable Prediction:** At a dynamic strain amplitude of $\varepsilon = 1 \times 10^{-3}$ at $10\text{ kHz}$, quartz will retain $>85\%$ internal mechanical-to-electrical conversion efficiency with temperature rise $\Delta T < 2^\circ\text{C}$, whereas PZT-8 will demonstrate an efficiency degradation below $55\%$ accompanied by thermal dissipation $\Delta T > 25^\circ\text{C}$.
* **Falsification Criteria:** Refuted if quartz displays mechanical quality factor degradation ($Q_m$ dropping below $10^3$) under dynamic stress $\sigma_{dyn} = 20–50\text{ MPa}$, or if PZT-8 maintains $Q_m > 800$ and delivers higher net electrical conversion power efficiency than quartz at dynamic strains $\varepsilon \ge 1 \times 10^{-3}$.
* **Published Evidence:**
  * Hirose, S., Takahashi, S., Uchino, K. (1998). *High-power characteristics of piezoelectric ceramics*. Japanese Journal of Applied Physics, 37(9B), 5322. DOI: [10.1143/JJAP.37.5322](https://doi.org/10.1143/JJAP.37.5322)
  * Roundy, S., Wright, P. K. (2004). *A piezoelectric vibration based generator for wireless electronics*. Smart Materials and Structures, 13(5), 1131–1142. DOI: [10.1088/0964-1726/13/5/021](https://doi.org/10.1088/0964-1726/13/5/021)

---

### Hypothesis C2: Reactive Impedance Cancellation for Clamped Capacitance ($C_0$) Neutralization
* **Statement:** Neutralizing the internal clamped capacitance ($C_0$) of a piezoelectric transducer via conjugate inductive tuning ($L_{ext} = \frac{1}{\omega_r^2 C_0}$) at short-circuit resonance ($\omega_r$) shifts the maximum power extraction frequency from open-circuit anti-resonance ($\omega_a$) to short-circuit resonance ($\omega_r$), enhancing power transfer density to an electrical load by a factor proportional to $\frac{1 + k_{eff}^2 Q_m}{2}$ without exceeding conservation limits.
* **Physical Mechanism:** Electromechanically, a piezoelectric crystal operates as a motional LCR circuit ($R_m, L_m, C_m$) in parallel with static clamped capacitance $C_0$. The parallel reactance of $C_0$ shunts electrical current away from resistive load $R_L$, introducing an electrical phase lag relative to transducer mechanical strain velocity ($\dot{u}$). By connecting a series or parallel inductance $L_{ext}$ tuned to resonate with $C_0$ at mechanical frequency $\omega_r$, the reactive component of the electrical output impedance becomes zero. This aligns the electrical current vector precisely in phase with the piezoelectric polarization voltage, maximizing instantaneous real electrical power density $P = I_{rms}^2 R_L$ extracted from the mechanical momentum.
* **Measurable Prediction:** Under identical sinusoidal mechanical force input at frequency $\omega_r$, inductive cancellation of $C_0$ will increase peak electrical power output into optimal load $R_L$ by $\ge 300\%$ for transducers with $k_{eff}^2 Q_m \ge 5$ compared to purely resistive load matching, while increasing effective mechanical damping ratio $\zeta_e = \frac{k_{eff}^2 Q_m}{2 (1 + k_{eff}^2 Q_m)}$.
* **Falsification Criteria:** Refuted if inductive impedance cancellation fails to increase extracted power by at least $50\%$ over pure resistive loading at resonance frequency $\omega_r$ for a system where $k_{eff}^2 Q_m > 1$, or if total extracted electrical energy exceeds total mechanical work input $\oint F dx$.
* **Published Evidence:**
  * Liang, C., Sun, F. P., Rogers, C. A. (1994). *Coupled Electro-Mechanical Analysis of Adaptive Material Systems—Determination of the Actuator Power Consumption and System Energy Transfer*. Journal of Intelligent Material Systems and Structures, 5(1), 12–20. DOI: [10.1177/1045389X9400500102](https://doi.org/10.1177/1045389X9400500102)
  * Guyomar, D., Badel, A., Lefeuvre, E., Richard, C. (2005). *Toward energy harvesting using active materials and nonlinear approaches*. IEEE Transactions on Ultrasonics, Ferroelectrics, and Frequency Control, 52(4), 584–595. DOI: [10.1109/TUFFC.2005.1428041](https://doi.org/10.1109/TUFFC.2005.1428041)

---

### Hypothesis C3: Anisotropic Crystallographic Cut Selection for Multiaxial Stress Harvesting
* **Statement:** Under non-coaxial or combined shear/compressive mechanical drive, double-rotated SC-cut quartz transducers yield higher electrical energy density per unit mass than single-axis X-cut quartz transducers due to cross-mode piezoelectric coupling ($e_{26}$, $e_{14}$) and reduced transverse stress sensitivity.
* **Physical Mechanism:** Mechanical strain fields in complex structural drives rarely exhibit pure 1D uniaxial compression. Standard X-cut quartz maximizes longitudinal piezoelectric tensor component $d_{11}$ ($\sim 2.3\text{ pC/N}$), but has poor coupling to transverse shear stresses ($\sigma_{xz}, \sigma_{xy}$). SC-cut (Stress-Compensated cut, doubly rotated at $\phi \approx 22.4^\circ, \theta \approx 34.3^\circ$) couples both thickness-shear ($e_{26}$) and compressive modes ($e_{11}'$), while decoupling parasitic thermal-expansion stresses. When subject to multiaxial dynamic loading, SC-cut crystals convert off-axis kinetic shear components into electrical polarization that would otherwise be wasted as uncoupled elastic strain energy in X-cut crystals.
* **Measurable Prediction:** Under a 30-degree off-axis dynamic force vector combining $10\text{ MPa}$ axial stress and $5\text{ MPa}$ shear stress at $15\text{ kHz}$, an SC-cut quartz disk will generate $\ge 40\%$ higher net electrical power than an X-cut quartz disk of identical dimensions and mass.
* **Falsification Criteria:** Refuted if X-cut quartz produces equal or greater electrical power output than SC-cut quartz under non-axial drive conditions ($>20^\circ$ vector inclination), or if shear tensor components $e_{26}$ show zero charge yield under transverse dynamic shear excitation.
* **Published Evidence:**
  * Bechmann, R. (1958). *Elastic and Piezoelectric Constants of Alpha-Quartz*. Physical Review, 110(5), 1060–1061. DOI: [10.1103/PhysRev.110.1060](https://doi.org/10.1103/PhysRev.110.1060)
  * Ballato, A. (1977). *Resonators for frequency control*. IEEE Transactions on Sonics and Ultrasonics, 24(3), 145–154. DOI: [10.1109/T-SU.1977.30938](https://doi.
```

## Timeline

- 2026-12-13T10:19:30Z: run state=in_review
