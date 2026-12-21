# Round 2: Mistral's MISSING lines that were not added, and why

All 567 distinct lines (exact repeats removed) were scored by how much of their wording falls inside the
closest base item. Each of the 373 lines below 65% was then read against the whole base list, not only that
closest item: a low score often meant the same requirement in other words, or spread across two items. The 194
at 65% or more were taken as repeats after a sample read. Nothing was marked
WRONG or CONTRADICTS.

Their kinds:

| Kind of line | Why not added | Example |
|---|---|---|
| A base item repeated nearly word for word | Already there | "A fact is Verified only when 3 or more independent sources agree" = D-12 |
| A base item split into one line per word of a list | Already there, as the whole list | "Entity records must include history" (and 10 more) = III-3, III-4; "The coordinating system is responsible for resource allocation" = XIV-2 |
| A requirement said in other words | Already there | "Must not depend on anyone remembering details" = D-19; "Verification in both directions" = VIII-2; "Don't attempt the whole universe at once" = XXI-1; review outcomes = A-11; disciplines = A-8; the three components and their meanings = XX-1, IV-1, V-1, VII, VIII, XV |
| "Possible implementation includes ..." (XIII) and "Potential applications include ..." (XVI) | The spec offers these as options and examples, not obligations. They stay as NOTE lines | "Possible implementation includes cached results" |
| Front matter as instructions to write the document ("Include the operating cycle in the document") | The specification is kept in full (F-1, XXIII-2) | P1-10 to P1-17 |
| Team details already in the later directive items | D-30 to D-35 | "Each type must be built only once" = D-33 |

The bulk of the output restated the base list. Mistral was told to report only real omissions, so its
precision was low; even so, it surfaced four real gaps (`accepted.md`). Some of its 16 answers stopped at the
2,000-token limit, and the checks that stopped mid-list (compare-qwen 01-03 and 05, compare-gpt-oss 01, 02
and 04, spec-check 01 and 03) may have more to say. The spec-check parts that stopped cover sections I-XVIII
and the addendum, and those sections were checked line by line in round 1 and again by Nemotron
(round 4). A follow-up with a smaller base list per prompt is listed as optional.
