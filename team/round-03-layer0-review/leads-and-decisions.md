# Round 3: Layer 0 review — leads and decisions

Reviewers so far: Qwen3.8-27B (17 cards; the last 9 from compact cards because full cards
with every decay mode exceed Groq's 7,000 input tokens per minute). GPT-OSS-120B reviews when
its allowance resets; Nemotron when its provider is back. Every lead below must be confirmed
from a real source before anything enters the store: a reviewer's statement is never a fact.

## Fixed because of the review

| Lead | Outcome |
|---|---|
| Electron card showed two different statuses for the same MeV mass (Qwen, electron) | **Real bug, fixed.** PDG's entry name was used as a condition, splitting PDG from CODATA. Electron mass is now Verified (CODATA + two Penning-trap experiments). |
| Electron lifetime limit printed as 6.599999999999999e+28 (Qwen, electron) | **Real, fixed.** Limits now use PDG's significant digits; a related bug that dropped PDG's power of ten (electron EDM) was found and fixed at the same time. |
| Cards lack magnetic moments, CPT tests, decay modes, widths (Qwen, several) | **Fixed for everything PDG tabulates:** every PDG property and decay mode is now ingested with its measurements. |

## Accepted: research tasks (need a source first)

| Lead | Where to get it from a source | Status |
|---|---|---|
| Additive quantum numbers of quarks: baryon number, isospin, strangeness, charm, bottomness, topness (Qwen, charm/bottom) | PDG review "Quark Model", table of additive quantum numbers (PDF on pdg.lbl.gov) | To do |
| Lepton numbers, weak isospin, colour charge, which interactions each particle takes part in (Qwen, several) | PDG review "Standard Model and Related Topics" / Electroweak model review | To do |
| Neutrino mass limits (e.g. tritium beta decay) are missing from the neutrino cards (Qwen, electron neutrino) | PDG neutrino mass listings, which the API keeps under separate entries, not under nu_e | To do; then the neutrino mass shows "Bound only" instead of "Hypothesis" |
| Decays into heavier particles (tau → pions...) | Link decay products when Layer 1 exists | After Layer 1 |
| More independent roots for charge and spin (29 of 30 are Single source) | Sources other than PDG that state them; Wikidata only counts where it cites one | Research |

## Rejected, with reasons

| Lead | Why rejected |
|---|---|
| "Spin and charge are fixed by theory, so mark them Verified" (Qwen, gluon, neutrino, bottom) | Directive D3: Verified needs three independent sources; theory being well established is not a source count. A separate "Predicted (theory)" status for values that a source states as theoretical (e.g. PDG: gluon mass 0, theoretical value) is proposed for team decision. |
| "Mass status inconsistent: summary vs individual measurements" (Qwen, bottom, charm) | Not an inconsistency: the summary (PDG's evaluation) and the individual measurements are listed separately by design; status counts distinct experiments that agree. |
| "The bottom quark is in a weak-isospin doublet with the tau neutrino" (Qwen, bottom) | Wrong (the bottom quark's partner is the top quark). Example of why an AI answer is never a source. |
| "Higgs mass Verified may be overconfident" (Qwen, Higgs) | Verified here means three or more independent experiments agree within uncertainties, which they do (ATLAS, CMS and others). |

## Open for team decision

1. Add a "Predicted (theory)" status for values a source itself labels theoretical.
2. Whether lattice-QCD calculations by independent groups count as independent roots for quark
   masses (currently yes, one root per paper).
