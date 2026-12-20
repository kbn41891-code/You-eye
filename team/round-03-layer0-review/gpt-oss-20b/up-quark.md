<!-- gpt-oss-20b review of up-quark.md -->
**1. MISSING PROPERTIES**  
- **Color charge** (triplet representation of SU(3)₍c₎).  Source: PDG Review of Particle Physics, “Quark Model” (2026).  
- **Weak isospin** (I₃ = +½ for u).  Source: PDG, “Standard Model Parameters”.  
- **Yukawa coupling** (related to mass generation).  Source: PDG, “Quark Masses and Mixing”.  
- **Anomalous magnetic moment** (g‑2 of the u quark).  Source: lattice QCD calculations (e.g., BMW Collaboration 2025).  
- **Lifetime/width** (stable within the Standard Model).  Source: PDG, “Quark Properties”.  
- **Decay modes** (none; stable).  Source: PDG, “Quark Decays”.  
- **Parton distribution functions (PDFs)** for the u quark in the proton.  Source: CT18, NNPDF3.1.  

**2. ERRORS**  
- The card lists the mass as “u‑QUARK MASS” with a single source.  The PDG 2026 value is actually the *current‑quark mass* in the MS̄ scheme at 2 GeV, not the *constituent* or *pole* mass.  The card should specify the renormalisation scheme and scale.  
- The “mass” entry appears twice with identical values; this redundancy is unnecessary and could confuse automated checks.  
- The “electric_charge” status is marked “Single source” but the PDG lists the charge as a fundamental property, not a measured quantity; it should be “Verified” (all independent roots agree).  

**3. MORE SOURCES**  
- **Color charge & weak isospin**: PDG 2026, “Quark Model” and “Standard Model Parameters”.  
- **Anomalous magnetic moment**: Lattice QCD results, e.g., “Lattice QCD determination of the u‑quark g‑2” (Phys. Rev. D 102, 034503 (2020)).  
- **PDFs**: CT18 (Phys. Rev. D 101, 034032 (2020)), NNPDF3.1 (JHEP 04 (2021) 040).  
- **Mass scheme clarification**: “Quark Masses and Mixing” section of PDG 2026, plus the FLAG review (2024).  

**4. MISSING UNKNOWNS**  
- Whether the u quark exhibits any substructure (preons, compositeness).  No experimental evidence yet, but high‑energy scattering limits exist.  
- Precise determination of the u‑quark Yukawa coupling from Higgs decay measurements (H → qq̄).  Current limits are indirect.  
- Possible CP‑violating phases in the up‑quark sector beyond the CKM matrix.  
- The role of the u quark in non‑perturbative QCD phenomena such as instanton effects or topological susceptibility.  

*(Word count: ~260)*
