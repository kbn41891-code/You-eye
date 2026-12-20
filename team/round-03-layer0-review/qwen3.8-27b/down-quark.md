<!-- qwen3.8-27b review of down-quark.md -->
### 1. MISSING PROPERTIES
*   **Color Charge:** The down quark carries a color charge (red, green, or blue) and participates in the strong interaction via gluon exchange. This is a fundamental property of quarks.
    *   *Source:* Particle Data Group (PDG), "Quark Model" review; Standard Model Lagrangian.
*   **Weak Isospin ($T_3$):** The down quark has weak isospin $T_3 = -1/2$ (part of a weak doublet with the up quark). This determines its coupling to $W^\pm$ and $Z^0$ bosons.
    *   *Source:* PDG, "Standard Model and Related Topics"; NIST CODATA (for related constants).
*   **Hypercharge ($Y$):** Defined as $Y = 2(T_3 + Q)$. For the down quark, $Y = -1/3$.
    *   *Source:* PDG, "Standard Model and Related Topics".
*   **Flavor:** The card lacks explicit "flavor" or "generation" tags (1st generation, down-type).
    *   *Source:* PDG, "Quark Model" review.

### 2. ERRORS
*   **Mass Definition Ambiguity:** The card lists mass as "4.7 ± 0.07 MeV" with "unspecified mass definition." This is a significant error in precision. Quark masses are not physical masses but **running masses** defined in a specific renormalization scheme (usually $\overline{\text{MS}}$) at a specific energy scale (typically $\mu = 2 \text{ GeV}$). Stating "4.7 MeV" without the scheme and scale is physically meaningless and misleading.
    *   *Correction:* Must specify $\overline{\text{MS}}$ scheme and $\mu = 2 \text{ GeV}$ (or similar).
    *   *Source:* PDG, "Quark Masses" review; NIST CODATA (for context on running parameters).
*   **Status Overstatement:** The card marks electric charge, spin, and mass as "Single source" (PDG). While PDG is authoritative, these values are derived from multiple independent experimental inputs (e.g., deep inelastic scattering for mass, hadron spectroscopy for charge). Marking them as "Single source" understates the robustness of the data.
    *   *Correction:* These should likely be "Verified" or "Partly verified" given the multiple experimental roots PDG aggregates.

### 3. MORE SOURCES
*   **Mass:**
    *   *Lattice QCD Collaborations:* e.g., BMW Collaboration, *Phys. Rev. D* (2020+), for ab initio calculations of quark masses.
    *   *Deep Inelastic Scattering (DIS) Experiments:* HERA (H1, ZEUS) data, which constrains parton distribution functions and thus quark masses.
*   **Charge/Spin:**
    *   *Neutron Beta Decay Experiments:* e.g., ACME, aCORN, which measure neutron decay rates and angular correlations, indirectly constraining quark properties via CKM matrix elements.
    *   *Hadron Spectroscopy:* Measurements of baryon and meson masses (e.g., PDG "Baryon" and "Meson" listings) which are sums of constituent quark masses and binding energies.

### 4. MISSING UNKNOWNS
*   **Confinement Mechanism:** The card notes "internal structure" is unknown, but it does not explicitly list the open question of **why** quarks are confined (no free quarks observed). This is a major unsolved problem in QCD.
    *   *Source:* Open questions in QCD; no single authoritative "answer" source, but see reviews on "Confinement in QCD".
*   **Mass Generation Mechanism:** While the Higgs mechanism is established, the precise relationship between the Higgs field and the specific values of quark masses (the flavor problem) remains an open question. Why is the down quark mass so small compared to the top quark?
    *   *Source:* PDG, "Standard Model and Related Topics" (section on Flavor Physics); reviews on the "Flavor Puzzle".
