# Round 3: Layer 0 review — leads and decisions

Reviewers (all 17 cards unless noted): Qwen3.8-27B; GPT-OSS-20B (Groq); Nemotron-3.5-Super
(OpenRouter; 14 of 17 on 2026-12-20, rest re-running); Mistral-Small-3.1-24B (Kaggle GPU);
Phi-4-reasoning (Kaggle GPU; all 17: the 10 whose reasoning ran past 4,096 tokens were re-run with 9,000 on
2026-12-20, against the cards as they stood before that day's fixes). GPT-OSS-120B reviews when its allowance allows. Every lead below must be confirmed
from a real source before anything enters the store: a reviewer's statement is never a fact.

## Fixed because of the review

| Lead | Outcome |
|---|---|
| Electron card showed two different statuses for the same MeV mass (Qwen, electron) | **Real bug, fixed.** PDG's entry name was used as a condition, splitting PDG from CODATA. Electron mass is now Verified (CODATA + two Penning-trap experiments). |
| Electron lifetime limit printed as 6.599999999999999e+28 (Qwen, electron) | **Real, fixed.** Limits now use PDG's significant digits; a related bug that dropped PDG's power of ten (electron EDM) was found and fixed at the same time. |
| Cards lack magnetic moments, CPT tests, decay modes, widths (Qwen, several) | **Fixed for everything PDG tabulates:** every PDG property and decay mode is now ingested with its measurements. |

### Round of 2026-12-20 (GPT-OSS-20B, Nemotron-3.5-Super, Mistral, Phi-4): each lead checked against the data

| Lead | Outcome |
|---|---|
| W width shown as 2202 ± 47 MeV, not PDG's average (GPT-OSS-20B, W) | **Real, fixed.** The card showed the most precise single experiment (ATLAS) instead of PDG's average. The value shown is now the compiler's average of several experiments when there is one: 2137 ± 54 MeV. PDG averages that use LEP or Tevatron combinations now carry the experiments behind them (ALEPH, DELPHI, L3, OPAL; CDF, D0). The reviewer's own figure (2085 ± 2) was wrong. |
| "t-Quark Electric Charge 0.64 ± 0.08" is a separate, unit-less row (GPT-OSS-20B, Mistral, top) | **Real, fixed, and better than the reviewers said.** It is ATLAS's direct measurement of the top charge, so it now counts toward electric_charge (unit e; sign kept for the antiquark). Top-quark charge is now Partly verified (PDG + ATLAS). |
| Neutrino mass shown as "Hypothesis" (Nemotron, GPT-OSS-20B, Phi-4; 3 neutrinos) | **Real, fixed.** The row came only from an unreferenced Wikidata value (0.28 eV). A new status, **Unknown** (spec X), now covers "no counting source has a value". Hypothesis is kept for proposals. |
| Job says "Nothing missing" and job-complete passes though neutrino mass is unknown (Nemotron) | **Real, fixed.** A property counts as on record only with a counted value or a limit. The card now says "Missing: mass", and the check passes only because the gap is recorded as an explicit unknown. |
| CPT check "passes" for neutrinos though masses can't be compared (Nemotron) | **Real, fixed.** The check is now "not evaluated", with "opposite charge, equal spin confirmed; mass not comparable". |
| Quark masses appear "twice" (GPT-OSS-20B, Mistral, Phi-4: up, down, strange, top) | **Real, fixed.** Wikidata citing a pdglive.lbl.gov link was not recognised as a copy of PDG, so it counted as its own source. It is now a copy, and copy-only rows are listed under the table instead of as a second row. |
| Muon mass "conflicts" with a pdg-2026 value 105.6583568 (Nemotron) | **Display fixed.** That is an older result superseded by the same experiment. The note now says why it is not counted. |
| m_b − m_c = 3.45 GeV and m_b/m_c = 4.578 "look wrong" (Nemotron, Phi-4) | **Rejected.** Both are PDG's own entries: a difference from B-decay fits and a ratio of running masses at a common scale, not m_b(m_b)/m_c(m_c). The scheme belongs on the card, and adding it is a research task. |
| Down quark 4.7 should be 4.18; strange 92.9 should be 95.0; tau mass should be 1776.86; W mass should be 80379 (GPT-OSS-20B, Nemotron) | **Rejected.** The card shows PDG 2026's own values. The reviewers quoted older editions or wrong numbers. |
| "PDG id Q005/2026 is not standard", "PDG 2026 does not exist" (Nemotron) | **Rejected.** These are PDG's own API identifiers in the 2026 edition read for this build (reviewer knowledge cut-off). |
| Photon charge limit should be 1e-44; electron lifetime should be 1e28 yr; Higgs "HH < 2.4" has no unit (GPT-OSS-20B) | **Rejected.** All three are PDG 2026 as printed. The HH value is a signal-strength limit, which has no unit. |
| Charge and spin should be "Verified" because they are well established (all 5 reviewers) | **Rejected as a change of status (D3), accepted as the top research task.** It is the reviewers' most common point. Three independent sources must actually be found (see below). |
| Compiler-excluded results lack PDG's reason (GPT-OSS-20B, Nemotron: CDF W mass, ATLAS tau g-2, Z asymmetries) | **Accepted, research task:** fetch PDG's footnote for each excluded measurement and show it. |
| Spin shown as "1/2 hbar" (Nemotron, GPT-OSS-20B) | Accepted as a display detail: "1/2 (in units of ħ)". Low priority. |

### Phi-4 re-run (10 cards, collected 2026-12-21): each lead checked against today's data

| Lead | Decision |
|---|---|
| Top quark has two charge entries, 2/3 e and 0.64 ± 0.082 (top) | **Already fixed before the review arrived.** ATLAS's measurement is now read as a measurement of the charge, and the row is Partly verified (PDG + ATLAS). |
| Neutrino mass labelled "Hypothesis"; gluon mass "Hypothesis" (muon neutrino, gluon) | **Already fixed:** both now show **Unknown**. The gluon mass is listed under "What is not known", with no value invented. |
| Z card lacks a width, parity and C (Z) | **Width rejected:** the card has it, 2495.5 ± 2.3 MeV, Verified from 11 experiments. **Parity and C accepted** as a research task (the PDG API leaves them empty for the Z). |
| Higgs mass "conflicts" with Wikidata values 118000, 251000 and 52000 MeV (Higgs) | **Rejected as an error; the display stays.** These are unreferenced Wikidata numbers. They don't count and are already shown as "not counted, origin unknown". |
| Lepton numbers, colour, weak isospin and interactions missing (electron, muon, tau, up, top, W, Z) | Weak isospin of the fermions is in now. The rest is the existing quantum-number task. |
| "Lifetime should be listed beside the width" (Higgs, top, W) | **Rejected as an observation:** a lifetime computed as ħ/Γ is a derived value, not a measurement. It can be shown as derived later. Low priority. |
| Branching ratios not detailed (Higgs, W, top) | **Rejected:** they are on record (the cards summarise them by count). They link to decay products at Layer 1. |
| Up-quark mass scheme unclear (up) | Same as the existing mass-scheme task. |
| More sources for the excluded tau g-2 and CDF W mass (tau, W) | PDG's exclusion notes are shown now. Nothing more until the team checks the papers. |

## Accepted: research tasks (need a source first)

| Lead | Where to get it from a source | Status |
|---|---|---|
| Additive quantum numbers of quarks: baryon number, isospin, strangeness, charm, bottomness, topness (Qwen, charm/bottom) | PDG review "Quark Model", table of additive quantum numbers (PDF on pdg.lbl.gov) | **Done 2026-12-20:** baryon number, Iz, S, C, B', T from Table 15.1 and section 15.2 (snapshot `data/layer0/raw/pdg-quark-model-2026.json`). A new check, `gell-mann-nishijima` (the review's eq. 15.1), passes for all 12 quarks and antiquarks. Isospin, intrinsic parity and C parity from the PDG API were added too. |
| Lepton numbers, weak isospin, colour charge, which interactions each particle takes part in (Qwen, several) | PDG review "Standard Model and Related Topics" / Electroweak model review | **Weak isospin done 2026-12-20:** T3 for left- and right-handed fermions, from the Electroweak Model review section 10.1 (snapshot `pdg-electroweak-2026.json`). A new check, `weak-doublet-partners`, passes for all 6 doublets. Still to do: lepton numbers, colour, and which interactions each particle takes part in (as relationships, spec VI). Antiparticles are not filled in: the passage does not state them. |
| Neutrino mass limits (e.g. tritium beta decay) are missing from the neutrino cards (Qwen, electron neutrino) | PDG neutrino mass listings, which the API keeps under separate entries, not under nu_e | To do; then the neutrino mass shows "Bound only" instead of "Hypothesis" |
| Decays into heavier particles (tau → pions...) | Link decay products when Layer 1 exists | After Layer 1 |
| More independent roots for charge and spin (27 of 30 charges and 29 of 30 spins are Single source). **Top priority: every reviewer raised it** | Direct measurements first, as with the top-quark charge (ATLAS): R-ratio and deep-inelastic-scattering determinations of quark charges, the Higgs spin-parity analyses (ATLAS, CMS), photon and neutrino charge limits, CODATA for the electron | Research |
| PDG's reason for each compiler-excluded result | PDG footnotes (pdg API `footnotes`) | **Done 2026-12-20:** each excluded result shows PDG's own note |
| Mass scheme and scale shown for every quark-mass row (MS-bar at 2 GeV, running mass at m_q, pole mass, kinetic ...) | PDG quark mass review | To do |
| Open questions the cards lack: CP-violating phase, mass ordering, Dirac or Majorana, sterile neutrinos (neutrinos; 9–22 reviews each); colour confinement (quarks, gluon); EDMs; top Yukawa; Higgs self-coupling | PDG reviews "Neutrino Masses, Mixing and Oscillations", "Quantum Chromodynamics", "Status of Higgs Boson Physics", each cited as where the gap is documented | To do |
| Higgs CP / parity (Phi-4); C and P of the W and Z (Phi-4); weak isospin of the W, Z and Higgs | The PDG API gives only J for the H, W and Z (P, C and I are empty), so they need the Higgs review's spin-parity section (ATLAS and CMS 0+ results) and the Electroweak Model review | To do. Recorded as missing, not filled in from what "everyone knows" |
| Magnetic moment of the electron in J/T (Phi-4) | CODATA 2022 (electron magnetic moment) and PDG's mu_e/mu_B | To do |
| Label PDG's Michel parameters and the W's multiplicities (<N(K±)> ...) so a reader knows they are decay measurements, not intrinsic properties (Phi-4) | PDG listing headers | Display detail, low priority |
| Job too thin: colour charge, weak isospin, baryon and lepton numbers and interactions should be required (Nemotron, several) | Add to JOBS once their sources are in, so that cards say "Missing" until then | To do, with the quantum-number task |

## Rejected, with reasons

| Lead | Why rejected |
|---|---|
| "Spin and charge are fixed by theory, so mark them Verified" (Qwen, gluon, neutrino, bottom) | Directive D3: Verified needs three independent sources; theory being well established is not a source count. A separate "Predicted (theory)" status for values that a source states as theoretical (e.g. PDG: gluon mass 0, theoretical value) is proposed for team decision. |
| "Mass status inconsistent: summary vs individual measurements" (Qwen, bottom, charm) | Not an inconsistency: the summary (PDG's evaluation) and the individual measurements are listed separately by design; status counts distinct experiments that agree. |
| "The bottom quark is in a weak-isospin doublet with the tau neutrino" (Qwen, bottom) | Wrong (the bottom quark's partner is the top quark). Example of why an AI answer is never a source. |
| "Higgs mass Verified may be overconfident" (Qwen, Higgs) | Verified here means three or more independent experiments agree within uncertainties, which they do (ATLAS, CMS and others). |

## Open for team decision

1. ~~Add a "Predicted (theory)" status~~ Settled by the specification: section X already has **Predicted**
   and **Simulated**, and every fact now shows its section X class. A value a source labels as theoretical
   will be classed Predicted.
2. Whether lattice-QCD calculations by independent groups count as independent roots for quark
   masses (currently yes, one root per paper).

## From the literature watch (leads to check against the paper itself; never observations until verified)

| Found | Lead | Why it matters | Status |
|---|---|---|---|
| 2026-12-21, GPT-OSS-20B reading as the bottom quark | arXiv:2605.07618 ("New determinations of the charm and bottom quark masses using QCD quarkonium sum rules", 2026-05-08) states, **word for word**, m̄_b(m̄_b) = 4161.0 ± 9.0 MeV | The record (PDG 2026 average, Verified) is 4186 ± 6 MeV in the same scheme (MS-bar at its own mass). That is 25 MeV lower, about 2.3 combined standard deviations. This may be a real tension, or the paper may later enter PDG's average. | To verify: read the paper's result section, check the scheme and the uncertainty breakdown. Then enter it as a paper-root observation only if it holds |
| 2026-12-21, as the muon | doi:10.1016/j.jspc.2026.100610 quotes a_μ = 1165920705(148) × 10⁻¹² | It agrees with the record (Fermilab final result, already on the card through PDG). The quote check failed only on formatting. | Nothing to do |
| 2026-12-22, GPT-OSS-20B reading as the Higgs boson | INSPIRE 3225905 states, word for word, "The measured value, 125.04 ± 0.12 GeV" (mass) | The record is 125131 ± 110 MeV (Verified). The difference is 0.09 GeV, about 0.6 combined standard deviations: in agreement. | To verify: whether it is a new independent measurement (its experiment and dataset). If so, add it as a paper-root observation |
| 2026-12-23, GPT-OSS-20B reading as the Higgs boson | Word-for-word: width Γ_H = 5.1 (+2.0/−1.8) MeV (INSPIRE 3183548) and 3.6 (+2.1/−1.6) MeV (3188737); mass 125.13 ± 0.15 and 125.06 ± 0.14 GeV (3184961) | All agree with the record (width 3.0 ± 1.5 MeV, Partly verified; mass 125131 ± 110 MeV). The width has only 2 roots, so a third independent determination would make it Verified | To verify: which experiment and data each paper is, and whether it's independent of the ATLAS and CMS results already counted |
| 2026-12-23, as the top quark | Word-for-word: m_top = 172.52 ± 0.14 (stat) ± 0.30 (syst) GeV (INSPIRE 3181333) | Agrees with the record (172604 ± 270 MeV, Verified). It is probably the ATLAS+CMS combination, already in PDG | To verify: if it's the combination, it adds no new root |
