# Resource forecast: how far the free resources go

Written 2026-12-20 after Layer 0 was built. Counts of known entities are measured from the
sources (PDG 2026 API, IAEA nuclear data API); costs are estimates and are revised as each
layer is built.

## What is available now

| Resource | Allowance | Used for |
|---|---|---|
| Claude (this build lead) | The creator's Claude plan (usage limit not visible from here) | Designing, building, checking, writing every layer |
| GPT-OSS-120B (Groq, free) | 100 requests/day, 8,000 tokens/minute | Reviewer |
| Qwen3.8-27B (Groq, free) | 100 requests/day, 8,000 tokens/minute | Reviewer / backup |
| Nemotron-3-Ultra (OpenRouter, free) | 50 requests/day shared by all OpenRouter free models; provider was down on 19 Dec | Reviewer when available |
| Manus | Not renewed | Joins when renewed |
| PDG, NIST CODATA, IAEA, PubChem, Wikidata | Free; Wikidata is throttled to about 1 query/minute during its current outage | Facts (the only place facts come from) |
| GitHub repository | Files up to 100 MB; repositories are expected to stay under a few GB | Code, saved source data, cards |

The other projects that used the Groq and OpenRouter allowances are paused, so these numbers
are now Betterment's alone.

## Layer by layer

| Layer | Known building blocks (measured) | Source data | Team reviews needed | Time on free tiers | Runs out of |
|---|---|---|---|---|---|
| 0 Fundamental particles | 30 (17 + antiparticles) | PDG, CODATA, Wikidata | 17 per reviewer | **Done** (reviews 1 day) | nothing |
| 1 Composite particles | 419 PDG hadron entries (227 mesons, 192 baryons), about 800 with antiparticles | PDG | ~420 per reviewer | about 1 week | nothing; reviewers set the pace |
| 2 Elements and isotopes | 118 elements; 3,387 nuclide ground states (IAEA), plus isomers | IAEA, NIST, CODATA | 118 element reviews; isotopes checked by code, reviewed by sample | 2–3 weeks | nothing; reviewers set the pace |
| 3 Molecules | Over 100 million compounds in PubChem | PubChem, NIST WebBook | Impossible to review all | Thousands of molecules: weeks. Millions: no | **Reviews** (about 200/day at most) and **storage** (millions of molecules is many GB, more than a repository should hold) |
| 4+ Proteins, cells, organisms | Hundreds of millions of protein sequences (UniProt); millions of species names | UniProt, PDB, NCBI | Far beyond free tiers | Only on demand, entity by entity | Reviews, storage and Claude usage |

## Where the money runs out, in order

1. **Reviewer requests, at Layer 3 (molecules).** Two free Groq reviewers give about 200
   reviews a day. That covers Layers 1 and 2 in a few weeks, but only thousands of molecules,
   not millions. Code checks still run on everything; only the AI review is sampled.
2. **Storage, only if molecules are pre-built.** The specification (XVII-22, XIII) asks for
   on-demand decomposition, selective composition, caching and sparse storage, and it never asks
   for anything to run full-time. Each entity's knowledge is still kept permanently once built
   (persistent memory, history and sources: III, IX). Built on demand, molecules stay small: about
   10 KB each, so 100,000 molecules is about 1 GB. Only pre-building all 100+ million PubChem
   compounds would need a large drive (roughly 1 TB). Added 2026-12-20 after the creator pointed
   this out; the creator chose on demand (directive D7).
3. **Claude usage, from Layer 3 onward.** Each layer so far takes one or two long build
   sessions. Whether the plan's limit is reached depends on how fast we push.
4. **Above molecules, everything is on demand.** Entities are created when something needs
   them (spec XVII-22), not all at once. This was always the design; the free tiers make it
   necessary.

## What would stretch it

- Manus renewing: one more full reviewer.
- A small paid OpenRouter balance: OpenRouter has offered higher free-model limits to accounts that have
  bought credit, and gives access to the stronger paid reviewers.
- A free-tier database host when Layer 3 grows past the repository.
