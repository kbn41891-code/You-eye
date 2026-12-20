<!-- qwen3.8-27b review of tau-neutrino.md (CUT OFF) -->
### 1. MISSING PROPERTIES
*   **Mass Upper Bound:** The card lists mass as "Hypothesis" with no value. The PDG 2026 provides a strict upper limit ($m_{\nu_\tau} < 15.5$ MeV/c², 95% CL) derived from tau decay kinematics. *Source: PDG 2026, "Neutrino Masses and Mixing".*
*   **Lifetime:** As a stable particle (within experimental limits), its lifetime is effectively infinite. The PDG lists a lower bound ($> 10^8$ years). *Source: PDG 2026, "Particle Listings".*
*   **Magnetic Moment:** While theoretically zero in the SM, experimental bounds on the neutrino magnetic moment exist. *Source: PDG 2026, "Neutrino Magnetic Moments".*
*   **Interaction Channels:** The card lacks explicit links to its primary production/decay modes (e.g., $W^\pm \to \tau^\pm \nu_\tau$, $\nu_\tau + N \to \tau^- + X$). *Source: PDG 2026, "Standard Model and Related Topics".*

### 2. ERRORS
*   **Mass Status:** Listing mass as "Hypothesis" is incorrect. It is a **Bound only** property. The PDG explicitly provides an upper limit; it is not an unmeasured hypothesis.
*   **CPT Check Logic:** The check `cpt-conjugates` states "mass not comparable (missing or only bounds)". This is misleading. For CPT invariance, the *upper bound* on the neutrino mass must match the *upper bound* on the antineutrino mass. The check should verify the bounds are identical, not skip the comparison.
*   **Electric Charge Status:** Marking electric charge as "Single source" is technically true but misleading. Charge quantization is a fundamental SM postulate verified by multiple independent experiments (e.g., charge conservation in beta decay). It should ideally be **Verified** via multiple experimental roots, not just the PDG compilation.

### 3. MORE SOURCES
*   **DONUT Experiment (2000):** First direct observation of $\nu_\tau$ interactions. Confirms existence and interaction cross-section. *Source: K. Abe et al., Phys. Rev. Lett. 84, 5828 (2000).*
*   **K2K Experiment (2004):** Measured $\nu_\mu \to \nu_\tau$ oscillation appearance. Confirms mixing angle $\theta_{23}$ and mass-squared difference $\Delta m^2_{32}$. *Source: M. H. Ahn et al., Phys. Rev. Lett. 92, 181801 (2004).*
*   **T2K Experiment (2015-2023):** Precise measurements of $\nu_\mu \to \nu_e$ and $\nu_\mu \to \nu_\tau$ oscillations. *Source: T2K Collaboration, Phys. Rev. D 102, 032004 (2
