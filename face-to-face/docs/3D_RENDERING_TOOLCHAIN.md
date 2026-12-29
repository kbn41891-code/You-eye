# Free 3D Character, Asset and Animation Toolchain Research

Research note for Face2Face. This catalog focuses on free/open-source or genuinely usable free-tier tools for building, rigging, texturing, animating and rendering **adult fictional characters and non-graphic character systems**. It is not a claim that any tool produces production-ready assets without cleanup.

## Short recommendation

Build a local-first pipeline around:

1. **Blender** as the main modeling, rigging, simulation, rendering and export environment.
2. **MPFB2** or **Ara 3D Gen** for parametric human base meshes.
3. **TRELLIS.2**, **Hunyuan3D-2.1**, **Stable Fast 3D**, or **Modly** for general object/prop asset generation from reference images.
4. **Rokoko Studio Starter** for limited video motion capture and FBX export; **Animato** for locally generated text-described animation on an already-rigged model.
5. **Cascadeur Free** for animation editing/physics assistance where its non-commercial and export restrictions are acceptable.
6. A Face2Face-specific Blender automation/export adapter to validate topology, skeleton compatibility, materials, texture sizes, polygon budgets, GLB exports and Three.js loading before assets enter the app.

No single free tool covers all of realistic anatomy, correct deformation, rigging, facial animation, interaction, and app-ready optimization. Keep a human/automated QA gate between generation and release.

## Candidate tools

| Tool | What it can contribute | Free status / license caveat | Best fit |
|---|---|---|---|
| [Blender](https://www.blender.org/) | Full 3D modeling, sculpting, retopology, UVs, rigging, animation, cloth/physics simulation, rendering, Python automation, GLB export | Free/open source, GPL-3.0; individual assets retain their own licenses | Core production workstation and automation host |
| [MPFB2](https://download.makehumancommunity.org/mpfb/) | Parametric humanoid base meshes, body-shape controls, clothing/body-part assets, procedural skin/eye materials, automatic rigs with IK/FK and Rigify support | Free/open source; compatible MakeHuman assets have separate asset licenses. Requires Blender 4.2+ | Editable human base meshes and rig starting points |
| [Ara 3D Gen](https://github.com/TuriaArt/3d-gen-TU) | Local/self-hosted human character generation, body shaping, hair/beard/tattoos, preset animations, export to GLB/FBX/OBJ | Repository states MIT license, free local use; verify bundled assets and model-specific licenses before shipping | Alternative human character generator; promising for repeatable generation |
| [CharacterCreator](https://github.com/kblood/CharacterCreator) | Blender + MPFB/MakeHuman-based rigged character generation, morph targets, GLB export and a Three.js viewer; includes body-shape morph systems | Check repository license and every bundled asset before commercial distribution; prototype-quality project, inspect current status | Reference implementation for bridging a parametric character generator into a Three.js app |
| [TRELLIS.2](https://github.com/microsoft/TRELLIS.2) | High-fidelity image-to-3D assets, complex topology and PBR materials; 4B model | MIT code/model card; dependencies have separate licenses. Requires substantial GPU resources; published timings use an NVIDIA H100 | High-detail props and general assets, not a complete human rigging solution |
| [Hunyuan3D-2.1](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1) | Image-to-3D shape and PBR material generation | Open source release; read the exact model/code license and restrictions for the selected checkpoint and dependencies | General props, clothing/accessory prototypes and environment objects |
| [Stable Fast 3D](https://github.com/Stability-AI/stable-fast-3d) | Fast single-image reconstruction into UV-unwrapped textured meshes with material parameters | Stability AI Community License: free for commercial use only within its stated revenue threshold; review current license and model access conditions | Quick single-image conversion for props and static assets |
| [Modly](https://modly3d.app/) | Local desktop image/prompt-to-3D front end; offers model choices including Hunyuan3D 2, TripoSG, TRELLIS 2 and Pixal3D; mesh smoothing and decimation | App states MIT, local, no credits. The underlying model weights/checkpoints have separate licenses and hardware requirements | Easiest local GUI to test several image-to-3D backends |
| [Rokoko Studio Starter](https://www.rokoko.com/products/studio) | Record/clean motion capture, FBX export; Rokoko Create offers limited monthly video-to-motion processing and text-to-motion imports | Starter is $0; current page lists 30 seconds/month AI video processing and 5 text-to-motion Studio imports/month. Verify plan limits at signup | Capture human movement and retarget/export FBX |
| [Animato](https://github.com/otdnnc/Animato) | Local text-to-animation for an existing rigged FBX/GLTF/OBJ character; generates Blender Python animation scripts and bakes them | Project describes itself as zero-cost/open source; inspect current license and its configured AI backend. The tool is not a 3D body generator | Experimental agent for generating new motion clips |
| [Cascadeur Free](https://cascadeur.com/plans) | Physics-assisted keyframe animation, rigging and inbetweening tools | Free tier is limited: export to .casc only and non-commercial use; do not assume FBX export is included | Animation authoring/cleanup experiments, not the production export route |
| [MakeHuman](https://www.makehumancommunity.org/) | Standalone parametric human mesh creation and export; broad community asset ecosystem | Free/open source software; check each downloaded asset's license | Alternative to MPFB for generating base human meshes |
| [Mixamo](https://www.mixamo.com/) | Auto-rigging and a library of prebuilt humanoid animations | Free with an Adobe account in supported workflows; service terms and supported file formats apply; it is a hosted service, not a self-hosted agent | Fast baseline rigging and movement clips |
| [AccuRIG](https://actorcore.reallusion.com/auto-rig) | Automatic character rigging for imported humanoid meshes | Free tool availability; review current license and export terms | Alternative auto-rigging pass for meshes that do not rig cleanly in MPFB/Blender |

## How these fit Face2Face's missing systems

### A. Adult character body meshes and deformation
For fictional adult characters, generate a neutral, non-graphic full-body base mesh with MPFB2 or Ara 3D Gen. Use Blender to retopologize, UV-map, build corrective shape keys, and validate joint deformation. Do not rely on a raw AI-generated mesh for animation: it commonly lacks clean edge flow, consistent topology, a usable skeleton, or stable deformation.

### B. Clothing and wearable assets
Create clothing as separate fitted meshes in Blender, with body-conforming weights and cloth simulation used during authoring. MPFB2's asset library can provide starting assets. Generate generic accessories/props with TRELLIS.2, Hunyuan3D, Stable Fast 3D or Modly, then repair topology and collisions in Blender.

### C. Animation
Use existing Face2Face skeletons and clips as the compatibility target. Rokoko can provide captured reference motion; Animato can be tested for text-described clips on a rigged character; Blender remains the retargeting and export host. Cascadeur is useful for offline editing but its free export restrictions make it unsuitable as the only pipeline.

### D. Rendering and runtime integration
Keep authoring/rendering in Blender and runtime display in the existing Three.js/WebGL client. Export GLB/glTF with PBR materials, named bones, morph targets and animation clips. Add automated checks for:
- expected skeleton/bone names and hierarchy;
- mesh manifoldness and normals;
- skin-weight sums and maximum influences;
- morph-target naming and bounds;
- texture dimensions and material slots;
- triangle/vertex budgets and draw calls;
- animation duration, root motion and foot sliding;
- GLB parse/load in the actual Face2Face viewer.

## Hardware and practical limitations

- Local image-to-3D models are not truly zero-cost if the computer lacks a capable GPU; cloud inference may charge or impose queues.
- TRELLIS.2 is a 4B-parameter model and its published performance numbers use an H100. Do not assume it will run acceptably on an ordinary phone or low-memory PC.
- Modly's free app does not remove the hardware and model-license requirements of the backend it launches.
- Online services can change free quotas. Confirm current limits before designing a permanent dependency.
- A generated mesh is not automatically rigged, anatomically correct, game-ready, performant, or legally cleared for redistribution.

## Suggested integration order

1. Prototype MPFB2/Ara base mesh export to GLB and load it in the existing Face2Face avatar viewer.
2. Build a Blender Python batch pipeline that imports, validates, optimizes and exports GLB assets.
3. Test Rokoko FBX retargeting onto the existing Face2Face skeleton.
4. Test Animato with one existing rigged character and a small set of generic non-graphic actions.
5. Add one image-to-3D backend (Modly front end with TRELLIS.2 or Hunyuan3D) for props first; measure topology repair and mobile runtime cost.
6. Only after these pass, expand to additional generators and asset categories.

## Licensing gate

Before shipping any generated or downloaded model, record: tool version, model/checkpoint version, license URL and version, source asset license, generation date, attribution requirements, commercial-use restrictions, and whether redistribution of the resulting mesh is allowed. Never assume that an open-source wrapper makes its model weights or downloaded assets open source.
