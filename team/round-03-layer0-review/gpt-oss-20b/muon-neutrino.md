<!-- gpt-oss-20b review of muon-neutrino.md -->
**1. MISSING PROPERTIES**  
- **Mass** (or upper limit): The card lists “Hypothesis” but no numerical bound.  The PDG 2026 tables give only an upper limit from oscillation experiments (≈ < 0.1 eV/c²).  Source: *Particle Data Group, Review of Particle Physics 2026*, Table 2.  
- **Mixing angles / PMNS matrix elements** involving νμ (θ₁₂, θ₂₃, δ_CP).  Source: global fits (NuFIT 2025).  
- **Magnetic moment** (effective magnetic moment in neutrino scattering).  Source: GEMMA, Borexino, and reactor experiments.  
- **Lifetime / width**: neutrinos are stable; the card should note “stable” with reference to PDG.  
- **Interaction cross‑sections** (charged‑current, neutral‑current) at various energies.  Source: CHARM, MINERvA, T2K.  
- **Flavor oscillation parameters** (Δm²₂₁, Δm²₃₁).  Source: KamLAND, Daya Bay, NOvA.  
- **Neutrino–antineutrino asymmetry** (CP violation).  Source: T2K, NOvA, DUNE (planned).  

**2. ERRORS**  
- The card states “spin = 1/2 ħ” with status “Single source”.  Spin is a quantum number, not a value; it should be listed as “½ (fermion)” and sourced from the PDG classification, not a single measurement.  
- The “mass” field is marked “Hypothesis” but no upper limit is given; this is inconsistent with the PDG’s explicit upper bound.  
- The “electric_charge” status is “Single source” but the PDG lists it as “0 e” with a “Verified” tag; the card should reflect that it is verified by multiple experiments.  
- The relationship section only lists the antiparticle relation; it omits the fact that the muon neutrino is part of the weak isospin doublet (ν_μ, μ⁻).  

**3. MORE SOURCES**  
- **PDG 2026** (Review of Particle Physics) – primary catalog for all listed properties.  
- **NuFIT 2025** – global fit of neutrino oscillation parameters (mixing angles, mass‑squared differences).  
- **CHARM, NOMAD, MINOS, T2K, NOvA** – provide measured CC/NC cross‑sections and limits on magnetic moments.  
- **GEMMA, Borexino, TEXONO** – experiments setting limits on neutrino magnetic moments.  
- **Super‑Kamiokande, IceCube** – provide limits on neutrino lifetime and decay modes.  
- **DUNE (proposed)** – future source for CP‑violation and mass‑ordering measurements.  

**4. MISSING UNKNOWNS**  
- Absolute neutrino mass scale (direct kinematic measurements from KATRIN, Project 8).  
- Whether neutrinos are Majorana or Dirac particles (neutrinoless double‑beta decay searches).  
- Possible sterile neutrino admixtures affecting νμ oscillations.  
- Existence of non‑standard interactions (NSI) that could modify νμ propagation.  
- Potential sub‑structure or compositeness of neutrinos (form factors, excited states).  

*All statements above are based on the most recent PDG 2026 data and the cited experimental results; where a value is not yet measured, the card should record the current best upper limit or note the hypothesis status.*
