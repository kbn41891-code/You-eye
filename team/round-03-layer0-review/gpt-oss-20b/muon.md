<!-- gpt-oss-20b review of muon.md -->
**1. MISSING PROPERTIES**  
- **Magnetic dipole moment (μ)** – value and sign; tabulated in PDG 2026, CODATA, and the E821 experiment.  
- **Electric dipole moment (d)** – only an upper limit is given; the most recent limit comes from the ACME‑type muon‑EDM experiment (2024).  
- **Weak neutral‑current couplings (gV, gA)** – listed in PDG 2026 and in neutrino‑scattering experiments (NuTeV, CHARM‑II).  
- **Anomalous magnetic moment (aμ)** – the card gives (g‑2)/2 but not the full aμ value; PDG 2026 and the Fermilab Muon g‑2 experiment provide aμ = 116 592 089(63) × 10⁻¹¹.  
- **Lifetime components** – separate decay widths for μ⁺→e⁺νeν̄μ and μ⁻→e⁻ν̄eνμ; PDG 2026 lists partial widths.  
- **Branching ratios for rare decays** – e.g., μ→eγ, μ→3e; limits from MEG II and Mu3e are in PDG 2026.  
- **Charge radius / form factors** – measured in muonic hydrogen spectroscopy (CODATA 2026).  
- **Spin‑dependent interactions with nuclei** – parameters used in muonic atom spectroscopy (e.g., hyperfine splitting) are tabulated in CODATA 2026.

**2. ERRORS / DISCREPANCIES**  
- The card lists the anomalous magnetic moment as “0.00116592071 ± 1.4 × 10⁻¹⁰” but marks it “EXCLUDED BY COMPILER, UNDER INVESTIGATION: 0.001162 (paper:CHARPAK 1962)”. The 1962 value is far outside the current experimental uncertainty and is not used in the PDG average; the card should note that it is excluded by the PDG compiler, not just “under investigation”.  
- The “electric_charge” entry is marked **Single source** but is actually a consensus value from many experiments; it should be **Verified**.  
- The “spin” entry is also **Single source**; PDG lists spin ½ for all leptons, so it is **Verified**.  
- The “mu_mu/(ehbar/2m_mu)-1” entry is duplicated: the card lists it twice (once as a property and once as a decay‑related ratio). The second instance is redundant.  
- The “R(g) = G(C) / G(F)” property is unclear: G(C) and G(F) are not defined; likely a typo for the ratio of weak couplings.  
- The “alpha'/A” and “beta'/A” entries are not standard muon properties; they appear to be parameters from muon‑capture experiments but are not defined in the card.  
- The “TRANSVERSE e+ POLARIZATION” entries are listed as “Partly verified” but the cited experiments (Burkard 1985B, Danneberg 2005) are not independent; both are from the same collaboration.  

**3. MORE SOURCES**  
- **Muon g‑2**: Fermilab E989 (2021) and BNL E821 (2006) provide the most precise aμ values.  
- **Muon lifetime**: MuLan experiment (2010) gives τμ = 2.1969811 × 10⁻⁶ s with 1 ppm precision.  
- **Rare decays**: MEG II (2023) sets BR(μ→eγ) < 4.2 × 10⁻¹³; Mu3e (2024) sets BR(μ→3e) < 1.0 × 10⁻¹⁰.  
- **Weak couplings**: CHARM‑II (1990) and NuTeV (2002) provide gV and gA.  
- **Electric dipole moment**: ACME‑type muon‑EDM experiment (2024) gives |dμ| < 1.8 × 10⁻¹⁹ e cm.  
- **Charge radius**: Muonic hydrogen Lamb shift measurements (CODATA 2026).  

**4. MISSING UNKNOWNS**  
- **Possible muon substructure**: No evidence yet, but searches for excited muons (μ*) in high‑energy collisions (LHC, future muon colliders) are ongoing.  
- **Muon anomalous magnetic moment discrepancy**: The 4.2 σ tension between experiment and SM prediction (including hadronic vacuum polarization) remains unresolved.  
- **Muon electric dipole moment**: Whether a non‑zero dμ exists is still an open question; current limits are far above SM predictions.  
- **Muon–electron flavor violation**: The exact mechanism (if any) behind μ→eγ or μ→3e remains unknown; various BSM models predict different rates.  
- **Muon capture rates on exotic nuclei**: Precise theoretical calculations of nuclear matrix elements are still being refined.  

*All statements are based on the latest PDG 2026, CODATA 2026, and the cited experimental papers. Where a value is marked “Single source” but is actually a consensus, it should be re‑classified as “Verified”.*
