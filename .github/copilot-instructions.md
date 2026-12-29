# Face2Face repository instructions

## Project goals
Face2Face is a multi-user AI-avatar social application. Work only in the existing project; do not rebuild or replace it wholesale. Preserve current architecture and existing behavior unless a change is necessary and explained.

## Working rules
- Inspect the relevant source, documentation, assets, and tests before changing anything.
- Make small, integrated changes. Do not create disconnected demo code and call it complete.
- Never claim a feature, build, test, APK, asset, or deployment succeeded unless the corresponding command or external result proves it.
- Run available focused tests and then the broadest feasible test/build. Report exact commands and results, including blocked infrastructure.
- Keep changes on the requested working branch. Do not merge to main, deploy, publish, spend money, add paid services, or change secrets without explicit approval.
- Do not add credentials, tokens, private keys, or personal data to source control.
- Prefer free/open-source tools and local processing. Check code, model, checkpoint, and asset licenses separately before redistribution.
- Treat generated 3D files as untrusted until validated in the actual Face2Face renderer.
- Keep existing avatar skeleton compatibility. Do not silently replace the current rig, animation format, or asset pipeline.
- For adult-mode infrastructure, support adult-only eligibility checks, explicit participant consent, revocation, cleanup, and safe non-graphic character rendering. Do not implement graphic sexual-action animation or explicit sexual imagery.
- Distinguish implemented, tested, and verified work in every report.

## 3D asset acceptance
A model is not complete merely because it renders in Blender. Check scale, transforms, topology, normals, UVs, materials, texture paths, polygon budgets, skeleton compatibility, skin weights, morph targets where applicable, animation clips, and successful loading in the Face2Face runtime.

## Toolchain research
See face-to-face/docs/3D_RENDERING_TOOLCHAIN.md for candidate tools, license cautions, hardware limits, and the proposed pipeline. Do not assume any tool is installed or that a cloud runner has a GPU or Blender. Detect capabilities first and provide a reproducible fallback when unavailable.
