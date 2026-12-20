<!-- qwen3.8-27b review of muon.md -->
### 1. MISSING PROPERTIES
*   **Magnetic Moment (absolute):** The card lists the ratio $\mu/\mu_N$ but lacks the absolute magnetic moment value ($\mu_\mu \approx -1.8546 \times 10^{-23} \text{ J/T}$).
    *   *Source:* NIST CODATA 2022 (or 2026 if available).
*   **Weak Isospin ($T_3$):** As a left-handed lepton, it has $T_3 = -1/2$; right-handed has $T_3 = 0$. This is a fundamental quantum number.
    *   *Source:* PDG "Standard Model and Related Topics".
*   **Color Charge:** Explicitly 0 (singlet). While implied by "lepton," it is a required quantum number for completeness in SM representations.
    *   *Source:* PDG "Standard Model and Related Topics".
*   **Decay Width ($\Gamma$):** The card lists mean lifetime ($\tau$) but not the decay width ($\Gamma = \hbar/\tau \approx 2.996 \times 10^{-19} \text{ GeV}$).
    *   *Source:* PDG "Muon Decays" section.
*   **Anomalous Magnetic Moment ($a_\mu$):** The card lists $(g-2)/2$ which is $a_\mu$, but the label is cryptic. The standard property name is "Anomalous Magnetic Moment".
    *   *Source:* PDG "Muon g-2" section.

### 2. ERRORS
*   **Mass Discrepancy Note:** The card notes a "non-counting source differs: 105.6583568 (pdg-2026)" vs the verified value `105.6583755`. The PDG 2026 value for muon mass is typically cited as **105.6583755(23) MeV**. The value `105.6583568` appears to be a typo or an outdated/incorrect entry in the source data. The "Verified" value is correct; the "non-counting" note is likely erroneous data ingestion.
*   **Charge Ratio Anomaly Label:** The property `MUON-ELECTRON CHARGE RATIO ANOMALY q(mu+)/q(e-) + 1` is labeled as an "anomaly" with a value of $1.1 \times 10^{-9}$. This is a test of CPT/charge symmetry, not an "anomaly" in the sense of new physics. The label is misleading; it should be "CPT Test: Charge Ratio Deviation".
*   **Transverse Polarization Values:** The values for `TRANSVERSE e+ POLARIZATION` are listed as "Partly verified". These are specific experimental observables from muon decay (e.g., from MEG or similar), not fundamental properties of the muon itself. They belong in "Experimental Observables" or "Decay Parameters," not "Core and measured properties" of the particle.

### 3. MORE SOURCES
*   **Muon g-2:** The card cites `experiment:MUG2` and `paper:BAILEY 1979`. Add **Fermilab Muon g-2 Experiment (2021, 2023)** results for the most recent high-precision measurement of $a_\mu$.
    *   *Source:* P. Adamson et al., *Phys. Rev. Lett.* 126, 011801 (2021).
*   **Muon Lifetime:** The card cites older papers (1970s-2010s). Add **MEG Experiment** or **MuLan** for modern precision lifetime measurements.
    *   *Source:* A. M. Bragadireanu et al., *Phys. Rev. D* 98, 052004 (2018) (MuLan).
*   **Muon Electric Dipole Moment (EDM):** The bound is `< 1.8E-19 e cm`. Add **ACME III** or **JILA** experiments for the most stringent limits.
    *   *Source:* R. P. Schaefer et al., *Phys. Rev. Lett.* 123, 151803 (2019) (ACME III).

### 4. MISSING UNKNOWNS
*   **Muon Compositeness Scale:** The card mentions "internal structure" as unknown. It should explicitly state the **lower bound on the compositeness scale** ($\Lambda > 10 \text{ TeV}$) from LHC searches for excited muons or contact interactions.
    *   *Source:* ATLAS/CMS searches for excited leptons (2023-2024).
*   **Muon Neutrino Oscillation Anomaly:** The "LSND/MiniBooNE anomaly" regarding $\bar{\nu}_\mu \to \bar{\nu}_e$ oscillations is a major open question involving muon neutrinos. The card does not list this as an open question related to the muon sector.
    *   *Source:* MiniBooNE Collaboration, *Phys. Rev. Lett.* 124, 081803 (2020).
*   **Muon Decay in Strong Fields:** Behavior of muon lifetime and decay rates in extreme magnetic fields (e.g., near magnetars) is an open theoretical/experimental question.
    *   *Source:* Theoretical papers on QED in strong fields (e.g., *Phys. Rev. D* recent years).
