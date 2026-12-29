# Face2Face Blender development environment

The repository Dev Container now installs Blender from the Ubuntu 24.04 package repository alongside the existing Node.js, Python, Java, and Android SDK tools.

## What this environment provides

- Blender command-line/background mode for scripted modeling, scene generation, mesh inspection, and rendering tasks that do not require a visible desktop.
- Blender's bundled Python runtime and built-in glTF/GLB exporter.
- A repeatable smoke test that creates a cube, exports a GLB, and validates the GLB container and mesh data.
- The existing Face2Face Node/Android development setup remains in place.

## Verify Blender

Run:

```bash
bash .devcontainer/verify-blender.sh
```

The test creates its temporary GLB under a temporary directory and removes it afterward.

## Important limitations

- This is a headless environment. It does not provide a visible Blender desktop window.
- GitHub-hosted development containers generally should be treated as CPU environments unless a GPU is explicitly available and verified.
- Large image-to-3D models (TRELLIS.2, Hunyuan3D, and similar) are not downloaded or installed automatically. Their checkpoints can be large, require substantial GPU memory, and have separate license terms.
- Blender Agent Studio is not silently installed: its add-on and agent bridge require a separately configured compatible agent endpoint and, for interactive workflows, a Blender desktop session. Do not treat the headless Blender install as proof that the Agent Studio connection is active.
- The Ubuntu package version may differ from current Blender releases. Check `blender --version` before choosing add-ons that require a minimum Blender version. In particular, do not assume MPFB2 compatibility without checking its current Blender version requirement.

## Next integration stage

After the environment smoke test passes, inspect Face2Face's existing avatar skeleton and asset loader. Build a Blender-side export/validation adapter against the actual runtime format before generating replacement character assets. Preserve the existing skeleton and animation contracts.
