# What has been tested

| Part | State |
|---|---|
| Runner, checks, asset list, content packs, fallbacks | Tested |
| Blender | **Tested for real** with 5.3.1: props, room, characters, moves, clean-up of a foreign model |
| ComfyUI | **Tested for real** with 0.50.0 on a processor: AI-made texture and the plain swatch |
| AI: Groq | **Tested for real**: designed the table |
| AI: Claude | Not called, because it costs money. The code comes from `hive` |
| AI: OpenRouter | Not tested since its model name was updated |
| Meshy | Tested against a stand-in built from its published API. The real service answered, but **no real model was made**: that needs a key and credits |
| Web version | **Tested** in a phone-sized browser on a computer: walking, walls, lifting, carrying, putting down, sitting, talking (`web/play.test.cjs`). Not yet on a real phone |
| Unity: delivering files | Tested. The FBX files were read back in Blender |
| Unity: scripts | Compile without errors against Unity 2021.1 libraries. **Never run in Unity.** A few lines meant only for newer versions were not compiled |
| Unity: import, tests, phone build | **Not tested.** Needs the editor and your sign-in |

Known limits
- Characters have plain colours, simple hair and no face movement yet.
- Fingers are relaxed and do not grip. A picked-up thing follows the right hand.
- The Unity project uses the built-in renderer and the older input system. Both work in 6000.3 but Unity is phasing them out.
