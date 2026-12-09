# Free AI ecosystem for the game-development platform

**Research inventory, December 8, 2026. Master project specification.** Provided by the creator on 2026-12-09. Stored as a canonical requirement; do not edit. Record changes as new versions.

> **Notes on this copy.**
> - The pasted document was cut off at the start of section 6 (3D modeling). Section 6 below holds only what arrived; the rest is **[MISSING]**.
> - The paste also contained scraped image captions and article titles from web search results (in several languages) and citation markers such as "Free Intelligence +3" and "GPU Guide +1". Those are web-page residue, not part of the specification, and are omitted.
> - The structured, machine-readable version of this inventory is the AI Capability Registry in `registry/`.

Yes. And I think we should approach this much more broadly than simply collecting free chatbots.

The platform should have access to every useful category of AI, including systems that generate text, write code, create images, produce video, generate music, synthesize voices, build 3D objects, animate characters, research information, simulate environments, and control software.

I would organize this as a permanent AI Capability Registry. Every system gets an entry showing its capabilities, cost, connection method, hardware requirements, licensing, limitations and whether it has actually been tested.

One important distinction:

- **Free hosted AI:** You use another company's servers, usually with usage limits.
- **Free open-weight AI:** You can download the model and run it yourself. The model may be free, but the computing hardware and electricity aren't.
- **Free software tools:** They provide the infrastructure to operate AI models, generate assets or build games.
- **Free trials:** Temporary credits. These should not be counted as permanently free.

There is no honest way to guarantee a list of literally every AI system worldwide, because new models appear constantly. This is a broad working inventory of useful systems and model families, not a claim that every entry has been tested or has unlimited free access.

## 1. Text, reasoning, research and general intelligence

These are the brains of the think tank.

| AI / model family | Potential contribution |
|---|---|
| Gemini | Research, reasoning, coding, multimodal analysis |
| Gemma | Local reasoning and development assistance |
| DeepSeek | Reasoning, research, mathematics, programming |
| Qwen | Coding, reasoning, vision and tool use |
| Llama | General intelligence and agent tasks |
| Mistral | Reasoning, programming and text processing |
| GLM | Reasoning, coding and agent workflows |
| Kimi | Long-context research and reasoning |
| Phi | Lightweight reasoning and local tasks |
| OLMo | Open research and language tasks |
| gpt-oss | Reasoning, coding and general tasks |
| Granite | Enterprise-style reasoning and code |
| Command R | Retrieval and research |
| Yi | General language and reasoning |

These should be investigated as independent contributors, not merely as backup chatbots.

Particularly useful roles: independent game-design teams; technical researchers; critical reviewers; story and world designers; programming architects; creative brainstorming agents; mathematical and scientific problem solvers.

The free API situation is changing rapidly. Gemini, Groq, OpenRouter, Cloudflare and other providers have offered free access to selected models, but their limits and available models vary.

## 2. Programming and autonomous coding

These systems should be able to write, inspect, repair and improve the game's actual source code.

| System | Useful work |
|---|---|
| Qwen Coder | Code generation and debugging |
| DeepSeek Coder | Programming and code analysis |
| Code Llama | Code completion and generation |
| StarCoder2 | Code generation |
| Codestral | Programming assistance |
| Granite Code | Code analysis and generation |
| OpenHands | Autonomous coding workflows |
| SWE-agent | Fixing software issues |
| Aider | Editing and maintaining code |
| Continue | Development integration |
| Cline | Autonomous coding and tool use |
| Roo Code | Multi-role coding workflows |
| Goose | Computer and development automation |
| OpenCode | Multi-provider coding assistance |

These are not all equivalent: some are models, while others are agents that use models to perform actual work.

The platform should combine both.

## 3. Image generation and visual design

These systems can produce concept art, textures, characters, environments, weapons, icons, interfaces and reference images.

| Model / system | Potential contribution |
|---|---|
| Stable Diffusion | Image generation |
| SDXL | High-quality image creation |
| FLUX | Detailed image generation |
| PixArt | Concept art |
| Kandinsky | Visual generation |
| Kolors | Image generation |
| Hunyuan Image | Visual assets |
| Janus | Image understanding and generation |
| ComfyUI | Connecting and automating image models |
| Fooocus | Image creation workflows |

Additional specialist functions: character reference sheets; consistent character appearances; texture creation; sprite sheets; material generation; UI and icon design; image upscaling; background removal; inpainting and outpainting; image-to-image transformations.

## 4. Audio, speech, music and sound effects

This is particularly important because the game platform should be able to create its own sound library.

| Model / system | Capability |
|---|---|
| Whisper | Speech recognition and transcription |
| WhisperX | Word-level timing and speaker alignment |
| Kokoro | Voice synthesis |
| Piper | Lightweight voice generation |
| Coqui TTS | Speech synthesis |
| XTTS | Voice generation |
| StyleTTS 2 | Expressive dialogue |
| Parler-TTS | Voice characteristics |
| F5-TTS | Speech synthesis |
| MusicGen | Music composition |
| AudioCraft | Music and sound workflows |
| ACE-Step | Music generation |
| YuE | Songs and vocal music |
| Stable Audio Open | Sound effects and audio |
| AudioLDM | Sound effect generation |
| AudioLDM 2 | Audio and sound generation |
| RVC | Voice conversion |
| Demucs | Separating music stems |
| UVR | Removing or isolating audio elements |
| DeepFilterNet | Noise removal |

Game-specific jobs: character dialogue; different NPC voices; background music; adaptive music; footsteps; weapons; explosions; weather; environmental ambience; creature sounds; vehicle sounds; procedural sound effects; dialogue localization; real-time speech recognition.

These tools have different hardware, licensing and commercial-use restrictions. Free model weights do not automatically mean every generated voice or dataset can be used without conditions.

## 5. Video generation and animation

Video systems can help create cutscenes, trailers, animated backgrounds, story sequences, reference animations and prototypes.

| Model / system | Potential contribution |
|---|---|
| Wan | Text-to-video and image-to-video |
| LTX-Video | Video generation |
| HunyuanVideo | Video generation |
| Mochi 1 | Video generation |
| CogVideoX | Video generation |
| AnimateDiff | Animating images |
| Stable Video Diffusion | Image animation |
| LivePortrait | Facial animation |
| MuseTalk | Lip synchronization |
| Wav2Lip | Dialogue animation |
| RIFE | Smoother motion |
| Real-ESRGAN | Visual enhancement |

Potential uses in the game: cinematic scenes; character introductions; environmental animations; animated promotional material; storyboard generation; reference movement for animators; facial animation; lip synchronization; motion interpolation.

The open-weight video generation field includes Wan, HunyuanVideo, LTX-Video, Mochi and CogVideoX. Their quality, licensing and hardware requirements differ substantially.

## 6. 3D modeling and asset generation

Only the start of this section arrived. It referred to TRELLIS.2 (Microsoft, single image to PBR 3D model), Hunyuan 3D 2.5 (image to 3D model) and Stable Fast 3D (rapid 3D asset generation from single images).

**[MISSING: the rest of section 6 and any later sections.]**

## Additions made later at the creator's request

On 2026-12-09 the creator asked for "as many [systems] as possible for each task, even if it's just knowledge based": sources whose understanding helps coding, image or 3D generation even if they generate nothing themselves. This led to the registry's knowledge, retrieval, vision, simulation, testing, automation and engine categories, and to a web research pass for models released after mid-2026. See `registry/` and `docs/decisions.md`.
