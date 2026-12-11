# Decision log and open questions

Every significant decision, with its reason, so agents do not reopen settled questions or undo work.
Newest at the bottom. "Proposed" means recommended but not yet confirmed by the creator.

## Decisions

| # | Date | Decision | Reason | Status |
|---|---|---|---|---|
| 1 | 2026-12-09 | Every report uses Passed / Unresolved / Unverified (platform QA), extended to Passed / Failed / Unresolved / Unverified / Blocked / Not applicable for the storage subsystem | Creator's requirements (`specs/01` §11, `specs/02` §20) | Confirmed |
| 2 | 2026-12-09 | Build the platform as one thin working path (controller → think tank → separate builds → QA gate → record → dashboard) before widening any division | Every part is provable early; avoids many half-built divisions | In progress (all but dashboard built) |
| 3 | 2026-12-09 | First game target: small 2D browser games (Phaser or Godot web export) | Easiest to build, run headless and test automatically with Playwright | Proposed |
| 4 | 2026-12-09 | Shared coordination core, two separated domains, a one-way logged bridge, enforcement in infrastructure | Creator's design requirement; see `docs/architecture/swarm-separation.md` | Confirmed (requirement); design proposed |
| 5 | 2026-12-09 | The AI inventory is a structured registry (YAML plus validator) rather than a prose list | Lets the controller filter by capability, cost, license, hardware and test status | Done |
| 6 | 2026-12-09 | Every registry entry starts Unverified; Passed needs stored evidence (enforced by the validator) | Creator's evidence-based approval rule | Done |
| 7 | 2026-12-09 | License data is "reported", with a separate commercial-use field; using a knowledge source for facts is distinguished from copying its content | Licenses vary by version and change; the distinction matters if games are sold | Done |
| 8 | 2026-12-09 | Knowledge sources (anatomy, materials, species, history, terrain, design writing, API docs) are a registry category with a `feeds` field | Creator asked for sources whose understanding improves generation even if they generate nothing | Done |
| 9 | 2026-12-09 | Research findings record source links and evidence strength (official / multiple / single / conflicting) | Secondary sources often conflict | Done |
| 10 | 2026-12-09 | Storage is content-addressed (SHA-256), replicated local-first, versioned, soft-deleting, with an audit log and permission-checked handles | Spec §§2, 6, 7, 19; integrity, deduplication and the swarm separation | Done |
| 11 | 2026-12-09 | Simulated back ends are used only for tests and never counted as capacity; verified capacity stays 0 until a live connection test passes | Spec §16 and §20: no fabricated capacity | Done |
| 12 | 2026-12-09 | Database capacity, local disk and file storage are reported separately and never added together | Spec §16 | Done |
| 13 | 2026-12-09 | rclone is the leading candidate for connecting remote storage providers | One tool supports 70+ providers, including most on the spec's list | Proposed |
| 14 | 2026-12-09 | First providers: Cloudflare R2 or Backblaze B2 (10 GB each, proper APIs) plus MEGA (20 GB) | Largest agent-usable free allowances with official APIs | Proposed; needs the creator's accounts |
| 15 | 2026-12-09 | API keys are supplied only through the environment's secure credential store, never in chat, files or the repository | Spec §14 | Confirmed |
| 16 | 2026-12-09 | Canonical repository: `kbn41891-code/You-eye` (private), default branch `main` | Creator created it and granted Claude access | Confirmed |
| 17 | 2026-12-09 | Games are single-file HTML5 canvas with a `window.GAME_TEST` contract (state/reset(seed)/step/press/release/pause), seeded randomness and a fixed timestep | Makes every game testable headlessly and every bug reproducible | Done |
| 18 | 2026-12-09 | A repair is accepted only if the full QA suite shows it fixed something and broke nothing; the author never repairs or reviews its own build; review fixes are verified by the reviewer | Master concept §11, §13 | Done |
| 19 | 2026-12-09 | Default model Claude Opus 5.5 via the official SDK with server-side refusal fallback enabled; every run has a hard USD cap (default $5) | Quality first, but no silent overspend (spec 02 §15) | Done |
| 20 | 2026-12-09 | Until a second provider is connected, think-tank diversity comes from distinct personas on one model; reports must say so | Honest about what "multi-AI" means today | Done |
| 21 | 2026-12-09 | Never suggest a service that asks for card details to sign up (Cerebras did: excluded), or a service or model whose free use is a one-time credit pool that does not renew. Only renewing free tiers (limits that reset) or permanently free allowances are suggested; `trial` entries are never suggested or counted | Creator's rule | Done: enforced in `hive/onboard.py` (`ALLOWED_FREE`) |
| 22 | 2026-12-10 | Resource division (`hive/resources.py`): one registry of every resource with expiry and renewal, live probes, warnings, a continuity check before any temporary resource ends, a workload planner, and a research pipeline (proposed → exists_verified → tested → measured → integrated, or rejected; no step skipped, integration needs a measured benefit). Backups now also cover git-ignored project folders and the hive's own trained adapters. Decision 21 still applies at intake: the directive's mention of "temporary trials" and "expiring subscriptions" does not override it; trials and non-renewing pools stay excluded unless the creator changes decision 21 | Creator's continuity directive; no fabricated or unverified resources | Done; the creator may revisit the trials rule |
| 23 | 2026-12-10 | Always-on runner: a scheduled GitHub Actions job (3 runs a day, 20 min each, self-capped at 1,500 of the 2,000 free minutes a month) runs the work queue, resource probes and backups between sessions. One writer at a time through a lock file in the private HF backup dataset; restores never go backwards (a backup replaces local files only if its ledger is longer). Keys only as GitHub Actions secrets added by the creator. The runner never approves work | Creator approved ("yes set up the scheduled GitHub job"); finding B-2 | Built; needs the creator to add secrets and the workflow to be on `main` |
| 24 | 2026-12-11 | Creator's phone interface: decisions inbox in the hive app (creator's tap is final, with a warning when Claude and Manus have not checked the work), a Tell mode for notes, and an Android home-screen widget app built for free on GitHub Actions. Everything sensitive travels sealed; only a count notice is plain. Runner every 4 hours | Creator's request ("my own interface ... widget on my home screen"); Pixel 9 Pro XL | Built; widget untested on a real device |
| 25 | 2026-12-11 | BADE: two teams build each task from opposite ends (forward from the foundation, backward from the requirements) in separate worktrees against fixed contract tests; every foundation x top combination is tested (contract, cross-team, security, regression); failures traced by comparison and repaired once; an independent council chooses only among candidates that passed every gate; the choice is staged as a normal upgrade needing Claude or creator approval | Creator directive (Bidirectional Autonomous Development Engine). Reuses ledger, minds, upgrade pipeline; measured per task so two teams are not assumed better than one | docs/hive/bade.md |
| 26 | 2026-12-11 | Plan before every task or test: check every member's live status, limits and remaining credits (resting after rate limits, learned request ceilings, context windows, Manus's daily credit share and prompt cut, Kaggle GPU hours) and its measured record, then assign roles to the best feasible members (distinct providers first, a small random share from the better half), record the plan and its reasons in the ledger, and do not start if a role cannot be filled. Limits are learned from refusals | Creator's standing rule: "always checks all available resources ... and coordinates them all accordingly before starting the task or test". Today's trial council sent Groq a request over its 8,000-token limit and relied on Manus with no credits left | hive/planner.py |
| 27 | 2026-12-11 | Disagreement is allowed and kept: each member's position is recorded as given and never overwritten, and no one is asked to change it to reach agreement. When the real outcome is known (creator's decision, final review, upgrade approved or denied) each position is scored right or wrong (positions the outcome does not settle stay unscored). The smoothed track record per member and kind of judgement steers the planner's review and council seats | Creator: "If models disagree they are allowed to and that doesn't change their opinion but the system does monitor which opinion proves more correct over time and learns from those experiences" | hive/dissent.py |

## Open questions for the creator

1. ~~GitHub repository~~: settled, see decision 16.
2. **AI provider API keys available?** Without them, development uses mock or local models.
3. **First storage providers:** confirm decision 14 and create the accounts.
4. **Missing text:** `specs/03` section 6 onward (3D modeling). (`specs/01` was completed in version 2.)
5. ~~Confirm decisions 2 and 3~~: the creator asked to start building; built as proposed.

## Open research items

- Spec `02` §4: which AI services (Claude, ChatGPT, Gemini, Grok, DeepSeek, Mistral, Qwen, Copilot) allow automated storage and retrieval of conversations and files.
- Free-tier sizes not yet found: Firebase Storage, Appwrite, ImageKit, UploadThing, Oracle Cloud, Qdrant Cloud, Firestore.
- Confirm on official pages: any registry entry marked `report: single` or `conflicting`.
