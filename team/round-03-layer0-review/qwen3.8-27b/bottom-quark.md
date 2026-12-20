<!-- qwen3.8-27b review of bottom-quark.md -->
1. MISSING PROPERTIES
*   **Color Charge:** The bottom quark carries a color charge (red, green, or blue) and participates in the strong interaction via gluon exchange. This is a fundamental property of all quarks. *Source: PDG 2026, "Standard Model and Related Topics".*
*   **Weak Isospin:** The left-handed bottom quark is part of a weak isospin doublet with the tau neutrino (or historically, in the context of the third generation, it pairs with the tau lepton in the charged current, but specifically, the $b_L$ is in a doublet with $\tau_L$? No, $b_L$ is in a doublet with $\tau_L$ is incorrect. $b_L$ is in a doublet with $\tau_L$? No. The third generation doublet is $(\tau_L, \nu_{\tau L})$ and $(b_L, t_L)$? No. The quark doublet is $(t_L, b_L)$. The lepton doublet is $(\nu_{\tau L}, \tau_L)$. The bottom quark (left-handed) has weak isospin $T_3 = -1/2$. *Source: PDG 2026, "Standard Model and Related Topics".*
*   **Decay Modes:** While the quark itself is confined, its decay modes (e.g., $b \to c W^-$, $b \to s W^-$) are well-established. The card lists no decay information. *Source: PDG 2026, "Decays of Heavy Quarks".*
*   **Magnetic Moment:** The intrinsic magnetic moment of the bottom quark is not directly measurable due to confinement, but theoretical values exist. More relevantly, the magnetic moments of bottom hadrons (like $B^0$) are measured. *Source: PDG 2026, "Magnetic Moments".*

2. ERRORS
*   **Mass Value Discrepancy:** The card lists the mass as **4186 ± 6 MeV** with status **Verified**. However, the "Sources behind each value" section lists a specific measurement "OUR EVALUATION 4.186+-0.006" but also lists individual lattice results ranging from 4070 MeV to 5260 MeV. The PDG 2026 average for the bottom quark mass (MSbar scheme at $\mu = m_b$) is typically around **4.18 GeV**. The value 4186 MeV is consistent with recent lattice QCD averages. However, the status "Verified" implies 3+ independent roots agree. The card lists many roots, but the spread in individual measurements (e.g., 5260 MeV from DELPHI) is large. The "Verified" status is acceptable if the PDG average is considered the consensus, but the card should explicitly state the **renormalization scale** (e.g., $\overline{\text{MS}}$ at $\mu = m_b$). Without the scale, the mass value is ambiguous. *Correction: Add scale specification.*
*   **Spin Source:** Spin is listed as "Single source" (PDG). Spin is a fundamental quantum number defined by the Standard Model representation, not just a measurement. It is theoretically fixed. *Correction: Status should be "Theoretical" or "Verified" based on SM structure.*

3. MORE SOURCES
*   **Lattice QCD Collaborations:** For mass, cite specific recent lattice results like **HPQCD Collaboration (2023)** or **BMW Collaboration (2022)** to confirm the 4.18 GeV range independently of the PDG average.
*   **B-Factory Experiments:** For decay modes and lifetime, cite **BaBar (2015)** and **Belle (2014)** measurements of $B$ meson lifetimes, which constrain the bottom quark's weak decay properties.
*   **LHCb:** For rare decays (e.g., $B \to K^* \mu^+ \mu^-$), cite **LHCb (2021)** to confirm the weak interaction couplings.

4. MISSING UNKNOWNS
*   **Compositeness Scale:** The card mentions "internal structure" as unknown. A specific open question is the **lower bound on the compositeness scale** ($\Lambda$). Current limits are around several TeV. *Source: PDG 2026, "Searches for Substructure of Quarks and Leptons".*
*   **CP Violation in B-System:** While CP violation is observed, the precise value of the CKM angle $\gamma$ (or $\phi_3$) is still being refined. The card does not list the bottom quark's role in CP violation. *Source: PDG 2026, "CKM Quark-Mixing Matrix".*
