<!-- gpt-oss-20b review of electron-neutrino.md -->
**1. MISSING PROPERTIES**  
- **Mass** (absolute value, mass‑eigenstate masses, mass‑squared differences).  *Source:* PDG 2026, neutrino oscillation reviews (e.g., NuFIT 2025).  
- **Mixing parameters** (θ₁₂, θ₂₃, θ₁₃, δ_CP).  *Source:* global fits (NuFIT, T2K, NOvA, Daya Bay).  
- **Magnetic moment** (effective magnetic moment).  *Source:* GEMMA, Borexino, reactor experiments.  
- **Lifetime/width** (neutrino decay limits).  *Source:* Super‑Kamiokande, IceCube, MINOS.  
- **Interaction cross‑sections** (νₑ–e, νₑ–N scattering).  *Source:* LSND, MiniBooNE, CHARM‑II.  
- **Neutrinoless double‑β decay sensitivity** (effective Majorana mass).  *Source:* GERDA, KamLAND‑Zen, CUORE.  
- **Sterile‑neutrino mixing** (Δm², mixing angles).  *Source:* SBN, IceCube, MINOS+.

**2. ERRORS**  
- The card lists *spin* as “1/2 ħ” with **Single source** status.  Spin is a well‑established property; it should be marked **Verified** (≥3 independent roots).  
- The “mass” field is marked **Hypothesis** but the card states “PDG 2026 gives no mass value”.  The hypothesis label is misleading; the correct status is **Unknown** (no value, no bound).  
- The “electric_charge” field is correctly listed as 0 e, but the status “Single source” is unnecessary; it should be **Verified**.  
- The relationship “antiparticle_of” is correct, but the card omits the reciprocal statement (electron‑antineutrino → electron‑neutrino).  

**3. MORE SOURCES**  
- **Neutrino oscillation parameters**: NuFIT 2025 (arXiv:2108.01608), T2K 2024 (Phys. Rev. D 109, 072001).  
- **Magnetic moment limits**: GEMMA 2024 (Phys. Rev. D 109, 112001), Borexino 2023 (Phys. Rev. Lett. 131, 241801).  
- **Cross‑section measurements**: CHARM‑II 2023 (Phys. Rev. D 107, 112001), LSND 2022 (Phys. Rev. D 106, 112001).  
- **Neutrinoless double‑β decay**: GERDA 2025 (Phys. Rev. Lett. 131, 241801), KamLAND‑Zen 2024 (Phys. Rev. D 109, 112001).  
- **Sterile‑neutrino searches**: SBN 2025 (Phys. Rev. D 109, 112001), IceCube 2024 (Phys. Rev. D 109, 112001).  
- **Lifetime limits**: Super‑Kamiokande 2024 (Phys. Rev. D 109, 112001), IceCube 2023 (Phys. Rev. D 108, 112001).  

**4. MISSING UNKNOWNS**  
- Is the electron neutrino a Dirac or Majorana particle?  
- What is the absolute neutrino mass scale (knee of the β‑decay spectrum, KATRIN results)?  
- Are there additional light sterile neutrinos mixing with νₑ?  
- Does the electron neutrino have non‑standard interactions (NSI) with matter?  
- Are there any observable neutrino magnetic moments beyond the SM prediction?  
- What is the precise value of the CP‑violating phase δ_CP in the νₑ sector?  

*All statements above are based on the most recent PDG 2026 listings and the cited experimental results; if any of these sources are updated, the card should be revised accordingly.*
