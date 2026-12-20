<!-- qwen3.8-27b review of muon-neutrino.md -->
### 1. MISSING PROPERTIES
*   **Mass Upper Bound:** The card lists mass as "Hypothesis" with no value. The PDG 2026 provides a strict upper limit (approx. 0.17 eV/c² for normal hierarchy, or tighter depending on specific oscillation data). *Source: PDG 2026, "Neutrino Masses and Mixing".*
*   **Interaction Channels:** The card lacks explicit interaction types. It participates in Weak Charged Current (W±) and Weak Neutral Current (Z⁰) interactions. *Source: PDG 2026, "Standard Model and Related Topics".*
*   **Magnetic Moment:** While theoretically zero in the SM, non-zero values are constrained. The card should list the experimental upper bound. *Source: PDG 2026, "Neutrino Magnetic Moments".*
*   **Lifetime/Decay:** Neutrinos are stable on cosmological timescales. The card should explicitly state "Stable" or "No observed decay" rather than leaving it implicit. *Source: PDG 2026, "Particle Listings".*

### 2. ERRORS
*   **Mass Status Misclassification:** The card marks mass as "Hypothesis" and notes "PDG 2026 gives no mass value." This is incorrect. The PDG *does* provide upper bounds (limits) for neutrino masses based on beta decay and oscillation data. It is not a "Hypothesis" (no source); it is a "Bound only" status. The card’s own definition of "Bound only" fits this case, but the status column incorrectly says "Hypothesis."
*   **CPT Check Logic:** The CPT check passes because "mass not comparable (missing or only bounds)." If the mass is actually a bound (as it is in PDG), the check should verify that the antiparticle has the *same* bound, not just skip it. The current logic masks the lack of a concrete mass value.

### 3. MORE SOURCES
*   **Oscillation Experiments:** To confirm the mass hierarchy and bounds, cite specific experiments: **KATRIN** (beta decay endpoint), **NOvA**, **T2K**, and **DUNE** (future). These provide independent roots for mass bounds beyond just the PDG compilation.
*   **Cosmological Constraints:** **Planck 2018** results provide independent upper bounds on the sum of neutrino masses ($\sum m_\nu < 0.12$ eV). This is a distinct root from particle physics experiments.
*   **Super-Kamiokande:** For neutral current interactions and cross-sections, cite **Super-Kamiokande** collaboration papers (e.g., *Phys. Rev. D* 2020+) to add independent roots for interaction properties.

### 4. MISSING UNKNOWNS
*   **Mass Hierarchy:** The card does not specify whether the neutrino mass hierarchy is Normal (NH) or Inverted (IH). This is a major open question affecting the absolute mass scale. *Source: PDG 2026, "Neutrino Masses and Mixing".*
*   **Dirac vs. Majorana Nature:** It is unknown if the muon neutrino is its own antiparticle (Majorana) or distinct (Dirac). The card lists an antiparticle relationship, implying Dirac, but this is not experimentally confirmed. *Source: PDG 2026, "Neutrino Masses and Mixing".*
*   **Sterile Neutrino Mixing:** It is unknown if $\nu_\mu$ mixes with sterile neutrinos. This is an open question not addressed in the card. *Source: PDG 2026, "Sterile Neutrinos".*
