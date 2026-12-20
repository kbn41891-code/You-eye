<!-- qwen3.8-27b review of charm-quark.md -->
1. MISSING PROPERTIES
*   **Color Charge:** The charm quark carries a color charge (red, green, or blue), participating in the strong interaction via gluon exchange. This is a fundamental property of all quarks. *Source: PDG 2026, "Standard Model and Related Topics"; Gell-Mann, Phys. Lett. 8 (1964).*
*   **Flavor Quantum Numbers:** The card lacks explicit flavor quantum numbers (Charm $C=+1$, Strangeness $S=0$, Bottomness $B'=0$, Topness $T=0$). *Source: PDG 2026, Quark Model review.*
*   **Weak Interaction Couplings:** The card does not list the weak isospin ($T_3 = +1/2$ for left-handed) or the specific CKM matrix elements governing its decays (e.g., $V_{cs}, V_{cd}, V_{cb}$). *Source: PDG 2026, "CKM Matrix" review; Cabibbo, Phys. Rev. Lett. 10 (1963).*
*   **Magnetic Moment:** While not a free observable, the intrinsic magnetic moment is a derived property relevant for spectroscopy. *Source: PDG 2026, "Magnetic Moments" review.*

2. ERRORS
*   **Mass Status Inconsistency:** The Properties table lists the mass as **Verified** (3+ independent roots). However, the "Sources behind each value" section lists individual lattice QCD and experimental determinations (BaBar, NOMD, various LATT papers) as distinct roots. While the *average* is well-established, the individual values vary significantly (1159 MeV to 1348 MeV). The status "Verified" is appropriate for the *average* value, but the card implies the specific value `1272.9 ± 4.5 MeV` is a direct measurement from multiple independent roots, which is misleading. It is a *derived* average. The status should perhaps be "Verified (Average)" or the notes should clarify that the individual roots do not agree on a single value but contribute to the weighted average.
*   **Missing Antiparticle Charge Check:** The CPT check passes, but the card does not explicitly list the charge of the charm antiquark ($-2/3 e$) in the Properties section, only in the relationship. This is minor but could be clearer for automated checks.

3. MORE SOURCES
*   **PDG 2024/2025:** To confirm the mass average hasn't shifted significantly in the last two years. *Source: Particle Data Group, Review of Particle Physics (2024, 2025).*
*   **Lattice QCD Collaborations:** Direct confirmation of the lattice inputs. *Source: HPQCD Collaboration, Phys. Rev. D 102, 054511 (2020); MILC Collaboration, Phys. Rev. D 98, 014513 (2018).*
*   **Experimental Spectroscopy:** Confirmation of charm quark properties via charmonium states. *Source: Belle II Collaboration, PRL 128, 081801 (2022) (for $J/\psi$ mass, which constrains $m_c$).*

4. MISSING UNKNOWNS
*   **Running Mass Scale Dependence:** The card lists a single mass value. It does not specify the renormalization scale ($\mu$) at which this mass is defined (typically $\overline{\text{MS}}$ at $\mu = m_c$). The mass is a running quantity in QCD. *Source: PDG 2026, "Quark Masses" review; Chetyrkin et al., Phys. Lett. B 391 (1997).*
*   **Non-perturbative Effects:** The card does not address the uncertainty in the mass due to non-perturbative corrections in the extraction from lattice QCD or experimental data. *Source: PDG 2026, "Quark Masses" review.*
