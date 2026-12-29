# What you need to do

Blender, Unity and ComfyUI need a computer (Windows, Mac or Linux). None of them runs on a phone. Meshy and the AI only need a key.
You can do these in any order. After each one, run `python -m gdp status` in the `gamedev` folder.

Settings for your own computer go in `gamedev/pipeline.local.json`. Git ignores that file. **Never put a key in it, in any other file, or in a chat.**

## 1. AI
Works at once with the free providers if their key is set (`GROQ_API_KEY` or `OPENROUTER_API_KEY`).
To use Claude, which costs money per use:
1. `pip install anthropic`
2. `ant auth login`, or set `ANTHROPIC_API_KEY` (ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart). A Claude app subscription does not include this.
3. In `pipeline.local.json`: `{"adapters": {"ai": {"allow_paid": true, "max_usd": 1.0}}}`

## 2. Blender (free)
1. Get it from https://www.blender.org/download/ and install it.
2. Tell the pipeline where it is, for example on Windows:
   `{"adapters": {"blender": {"program": "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"}}}`

Tested with 5.3.1.

## 3. Unity (free for small earners; see unity.com for the limits)
1. Install Unity Hub from https://unity.com/download and sign in. That gives you the licence.
2. In the Hub: Installs, Install Editor, version **6000.3** (LTS). Tick **Android Build Support** with both boxes under it.
3. Tell the pipeline where it is, for example:
   `{"adapters": {"unity": {"program": "C:/Program Files/Unity/Hub/Editor/6000.3.31f1/Editor/Unity.exe"}}}`
4. Close Unity, then run `python -m gdp run starter`. The phone app is `unity/Builds/game.apk`.

By hand instead: in the Hub choose Add, pick `gamedev/unity`, open it, then use the menu Pipeline, Import delivery, and press Play.
If keys and touches do nothing: Edit, Project Settings, Player, Active Input Handling, choose Both.

## 4. Meshy (paid plan)
1. Making models through the API uses credits. Check your plan on https://www.meshy.ai first.
2. Make a key at https://www.meshy.ai/developers/keys
3. Set it as `MESHY_API_KEY` on your computer. In a Claude cloud session, ask Claude for the secure form for `api.meshy.ai` and set `MESHY_API_KEY` to any filler word.
4. When you agree to spend credits: `{"adapters": {"meshy": {"allow_paid": true, "max_credits": 60}}}`. Once a run has used `max_credits`, it orders nothing more; the last model can go a little over.

## 5. ComfyUI (free)
1. Get it from https://www.comfy.org/download. A graphics card with 4 GB or more helps a lot.
2. Download `v1-5-pruned-emaonly-fp16.safetensors` from https://huggingface.co/Comfy-Org/stable-diffusion-v1-5-archive into ComfyUI's `models/checkpoints`. Its licence, CreativeML OpenRAIL-M, has rules on use.
3. Start ComfyUI. If its address is not `http://127.0.0.1:8188`, set `{"adapters": {"comfyui": {"url": "..."}}}`

## 6. Web version (free)
Install Node from https://nodejs.org, then run `npm install` in `gamedev/web`. The starter plan then also makes `out/starter/page/game.html`, which plays in a browser. No Unity needed.

Other ComfyUI models: add them to `comfy/models.json` with their licence. Other workflows: save in ComfyUI in API format, put it in `comfy/workflows/`, and write `{{prompt}}` or `{{seed}}` where a value goes in.
