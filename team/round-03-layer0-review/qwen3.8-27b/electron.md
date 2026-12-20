<!-- qwen3.8-27b review of electron.md -->
1. MISSING PROPERTIES
*   **Magnetic Moment:** The electron’s anomalous magnetic moment ($g-2$) is a critical precision observable. It is tabulated in the **PDG 2026** (Review of Particle Physics) and **CODATA 2022**. The card lacks this entirely.
*   **Decay Modes:** While stable, the card should explicitly list "stable" or "no observed decay" as a property, distinct from just a lifetime bound. PDG lists decay modes (or lack thereof) for all particles.
*   **Lepton Number:** The electron has a lepton number $L_e = +1$. This is a conserved quantum number in the Standard Model, tabulated in **PDG 2026**.
*   **Interaction Channels:** The card does not list the specific gauge interactions (Electromagnetic, Weak) or the coupling constants (e.g., fine-structure constant $\alpha$). These are defined in **PDG 2026** and **CODATA**.

2. ERRORS
*   **Mass Status Inconsistency:** The card lists the mass in MeV as "Single source" (CODATA) in one row, but "Verified" in another row for the same value. This is contradictory. The CODATA value is the standard; if PDG and CODATA agree, it should be Verified. The "Single source" label likely stems from a parsing error where only one root was counted for that specific row.
*   **Charge Source Citation:** The electric charge is cited to a NIST URL about the Ampere redefinition. While the value is correct, the primary authoritative source for particle properties is the **PDG**, not a metrology introduction page. The NIST link is a secondary confirmation, not the primary tabulation.
*   **Lifetime Bound Precision:** The lower limit is listed as `6.599999999999999e+28 yr`. This excessive precision (16 significant figures) is likely an artifact of floating-point representation in the source data. The PDG typically quotes this as $> 6.6 \times 10^{28}$ yr. The card should reflect the significant figures of the source, not the computer’s float precision.

3. MORE SOURCES
*   **Magnetic Moment:** To confirm the $g-2$ value, consult **PDG 2026** (Section: Leptons) and **CODATA 2022** (Recommended values).
*   **Mass:** The **NIST CODATA 2022** release (Mohr et al., Rev. Mod. Phys. 97, 025002 (2025)) is the primary source for the mass. The card cites this, but adding the **2018 CODATA** value would provide a historical check for consistency.
*   **Charge:** The **PDG 2026** listing for the electron (S003) is the primary source for the charge quantum number. The NIST link is sufficient for the SI definition of the elementary charge $e$, but PDG is the particle physics authority.

4. MISSING UNKNOWNS
*   **Neutrino Oscillations and Lepton Flavor Violation:** While the electron is stable, the card does not mention the open question of whether lepton flavor is strictly conserved (e.g., $\mu \to e \gamma$). This is an active area of research (MEG experiment).
*   **Dark Matter Couplings:** It is unknown if the electron couples to any dark sector particles. This is an open question in beyond-Standard-Model physics.
*   **Proton Decay Implications:** If protons decay, it might imply new interactions that could affect electron stability or properties, though this is speculative. The card only lists the electron’s own lifetime bound.
