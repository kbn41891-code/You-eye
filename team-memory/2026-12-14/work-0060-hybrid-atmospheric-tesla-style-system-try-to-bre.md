# Work task 60: Hybrid atmospheric + Tesla-style system: try to break the first pass

| Field | Value |
|---|---|
| Record | work-60 |
| Type | Work task |
| Started | 2026-12-14T21:45:19Z |
| Active on | 2026-12-14, 2026-12-15 |
| Outcome | in_review |
| File | team-memory/2026-12-14/work-0060-hybrid-atmospheric-tesla-style-system-try-to-bre.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |
| gemini-3.6-flash | worker (individual) |
| gemini-3.6-flash | author (individual) |

### Contents

1. The task
2. Review chain (who checks whom)
3. The work (by gemini-3.6-flash, round 1)
4. Timeline

## The task

Division: reasoning  |  Priority: 7  |  Added by: the work feeder (hive)

```
Creator's request verbatim in docs/lab/research/hybrid-atmospheric/REQUEST.md; first pass in README.md beside it, models lab/hybrid_atmos/model.py, raw numbers results/first-pass.json. Try to break it: (1) check every number labelled [unverified] (ionosphere potential about 250 kV, ion production about 10 pairs per cm^3 per s, capacitor self-discharge times, insulator surface leakage) against published sources with DOIs; (2) test the collector formula P = (E h)^2 sigma C / (4 eps0) against measured currents from real elevated collectors, kites, balloons or point-discharge experiments; (3) say what the lumped circuit model leaves out (ground-wave propagation, corona, space charge near the ground, wind) and whether any of it could change the conclusions; (4) find what Tesla's own patents and measurements actually claim for the receiving station, and whether any measurement since has shown more received power than the transmitter supplied. Energy supplied by the transmitter is never harvested atmospheric energy. Judged on: specific, checkable objections with numbers and DOIs.
```

## Review chain (who checks whom)

```json
{
 "division": "reasoning",
 "author": "gemini-3.6-flash",
 "peers": [
  "gemma-4-31b-it",
  "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free"
 ],
 "checkers": [
  "groq:openai/gpt-oss-120b",
  "gemini-3-flash-preview",
  "gemini-3.1-flash-lite",
  "gemini-3.8-flash"
 ],
 "open_floor": "gemini-3.1-flash-lite-preview",
 "automatic": null,
 "final": "claude"
}
```

## The work (by gemini-3.6-flash, round 1)

```
# ERMHA Team 10: Scientific Critique & Audit of the First-Pass Hybrid Atmospheric / Tesla-Style Model

This report presents an independent scientific critique of the first-pass hybrid model (`lab/hybrid_atmos/model.py` and `docs/lab/research/hybrid-atmospheric/README.md`). We evaluate all unverified parameters against peer-reviewed literature with DOIs, test the collector power formulas against historical field measurements, analyze unmodelled field physics, and audit Nikola Tesla's original patents against modern conservation laws.

---

## 1. Verification of `[unverified]` Parameters Against Peer-Reviewed Literature

| Parameter | First-Pass Value | Peer-Reviewed Literature Range | Status & DOI / Reference |
| :--- | :--- | :--- | :--- |
| **Ionospheric Potential ($V_I$)** | $\approx 250\text{ kV}$ | $200\text{ kV} - 300\text{ kV}$ (mean $\approx 240 - 250\text{ kV}$) | **Verified.** Rycroft et al. (2008), *Space Sci. Rev.*, 137(1-4), 83–105. [DOI: 10.1007/s11214-008-9368-6]. Markson (2007), *Bull. Amer. Meteor. Soc.*, 88(2), 223–241 [DOI: 10.1175/BAMS-88-2-223]. |
|
```

## Timeline

- 2026-12-15T02:32:34Z: run state=in_review
