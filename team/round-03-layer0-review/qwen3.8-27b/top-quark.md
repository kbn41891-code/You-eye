<!-- qwen3.8-27b review of top-quark.md (CUT OFF) -->
1. MISSING PROPERTIES
*   **Magnetic Moment**: The top quark’s magnetic moment (anomalous magnetic moment, $a_t$) is a well-defined quantum property. It is not listed on the card.
    *   *Source:* PDG 2026 Review of Particle Physics (Table 10.1 or equivalent); theoretical calculations in arXiv:hep-th.
*   **Specific Coupling Constants**: While $F_+$ and $F_0$ are listed, the specific strong coupling constant ($\alpha_s(m_t)$) or the top-bottom-charge current coupling ($g_{tbb}$) are not explicitly listed as standalone properties.
    *   *Source:* PDG 2026; NIST Codata.
*   **Lifetime**: The card lists the decay width ($\Gamma_t \approx 1.36$ GeV), but the corresponding lifetime ($\tau_t = \hbar/\Gamma_t$) is not explicitly stated as a property.
    *   *Source:* PDG 2026; standard QFT relations.

2. ERRORS
*   **Mass Discrepany**: The card lists "t-Quark Mass (Direct)" as $172.604 \pm 0.270$ Ge (Verified) and "Pole Mass" as $172.054 \pm 0.610$ GE (Verified). While these are different definitions, the card does not clearly distinguish the *definition* in the property name for the user, potentially causing confusion. More critically, the "unspecified mass definition (Wikipedia)" is listed as a separate value. This is not an error in value, but a lack of clarity.
*   **Cross-Section Discrepany**: The card lists `t W Z Production Cross Section` as $354 \pm 110$ fb (Single source, CMS) but notes an "EXCLUDED BY COMPILER" value of 1140.0 fb. This is a significant internal contradiction/discrepancy that is not resolved, only noted.
*   **Charge Redundancy/Inconsistency**: The card lists `electric_charge` as $2/3 e$ (Single source, PDG) and `t-Quark Electric Charge` as $0.64 \pm 0.082$ (Single source, ATLA). These are the same physical quantity. Listing them as separate properties with different sources and slightly different values (one exact, one measured) is confusing and potentially erroneous in presentation. The $0.64$ value is a measurement, $2/3$ is the theoretical value. They should be linked or clarified.

3. MORE SOURCES
*   **Mass**: The "Direct" mass ($172.604$ Ge) is marked "Verified" with 4 experiments. To confirm, check the original PDG 2026 review text and the individual ATLA, CMS, CDF, D0 papers (e.g., ATLA 2023, CMS 2023, CDF 2016, D0 2016).
*   **Width**: The decay width ($1.36
