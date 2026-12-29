# How it fits together

    plan (plans/*.json)
       |
    runner (gdp/run.py) ---- asset list (assets/registry.json)
       |                \--- file checks (gdp/glb.py)
       |
       +-- ai        Claude first, others behind it     words, prop recipes
       +-- comfyui   pictures and textures   ---+
       +-- meshy     models from words or pictures --+
       +-- blender   builds, rigs, animates, cleans up <-+   gives GLB (checked) and FBX (for Unity)
       +-- unity     gets the checked files and the content list, makes the scene, tests, builds

Claude has two jobs. As the developer (a Claude Code session) it writes and tests all of this. Inside a plan it is the `ai` tool, which can be replaced.

## What was already there and is reused
- `hive/providers.py`: switchable AI providers and spending limits. The `ai` tool uses it as it is.
- `face-to-face/page/site/body/`: the app's body and recorded moves. Blender turns them into game characters.
- The app itself is untouched.

## The one interface (gdp/adapters/base.py)
Every tool has `ops` (what it can do), `status()` (ready or not, never costs money) and `run(op, params, out)`, which returns a `Result`: files, data, kind, licence.

| Tool | Operations | Talks through |
|---|---|---|
| ai | ask, design_prop | official Claude SDK, or any OpenAI-style server |
| comfyui | image | ComfyUI's web API (`/api/prompt`, `/api/history`, `/api/view`) |
| meshy | text_to_3d, image_to_3d | Meshy API v2 (v1 stops in March 2027) |
| blender | prop, character, process, scene | Blender without its window; `job.json` in, `result.json` out |
| web | build | Node; the same delivery as one page that plays on a phone |
| unity | deliver, import, test, build | files in `Assets/Pipeline/Incoming`, Unity's batch mode |

To add or replace a tool: write a class in `gdp/adapters/`, add it to `ADAPTERS`, give it a part in `pipeline.json`.

## Plans
A step has `id`, `tool`, `op`, `params`, and if you like `optional` and `fallback` (one step, or a list to go through).
`"${crate.glb}"` is a file from an earlier step, `"${idea.data.spec}"` a value, `"${wood.image?}"` is empty if that step was skipped.
A finished step is kept until its settings, input files or Blender script change.

## When something goes wrong (gdp/errors.py)
| Error | Meaning | What happens |
|---|---|---|
| Temporary | busy, timed out | tried again, up to 3 times, then the fallback |
| NotReady | not installed, no key | fallback |
| NotSupported | the tool or its rules say no | fallback to another tool. The request is never reworded or sent again |
| NeedsApproval | would cost money | fallback; nothing is spent |
| BadAsset | the file failed its checks | fallback, or stop. It never reaches Unity |

Each run writes `out/<plan>/report.json`. Running again carries on where it stopped. A Meshy order is written down the moment it is placed, so it is never paid for twice.

## Checks on every model
Whole file, faces that point at real corners, triangle count, texture size and format, texture coordinates, bone count, at most 4 bones a corner, weights that add up, the bones a person needs, a sane height, and moves that only turn bones the body has. Limits are in `pipeline.json`.

## Content packs
A folder in `content/` with a `pack.json` adds things to the game: which asset, where it stands, what you can do with it (look, pick_up, sit, open, talk, play_move, music, browse; the last two work in the web and app versions, not yet in Unity). Delete the folder or set `enabled` to false and it is gone. Mistakes are listed all at once.

## Assets and git
`assets/registry.json` holds each asset's fingerprint, recipe, licence and what it was made from. The files are in `out/`, which is not in git: the plan makes them again. `python -m gdp assets` says `missing` for those.

## Each tool's own rules
The pipeline does not touch any provider's safety settings. Another tool may take a job one of them does not do, under that tool's own rules and licence. The characters here are adults and always dressed.
