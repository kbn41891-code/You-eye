# Game development pipeline

Claude, Blender, Unity, Meshy and ComfyUI working from one plan. Each tool stays separate, keeps its own rules, and can be swapped out.

    python -m gdp status          which tools are ready, and what to do about the ones that are not
    python -m gdp run starter     run plans/starter.json
    python -m gdp check x.glb prop   check any model file
    python -m gdp assets          every asset, its version, licence, and whether it was changed or is missing
    python -m pytest tests        the tests

Run these inside `gamedev/`. Python 3.10 or newer; the pipeline itself installs nothing.

- [docs/SETUP.md](docs/SETUP.md): what you have to do yourself, step by step
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how it fits together and how to add to it
- [docs/STATUS.md](docs/STATUS.md): what has really been tested, and what has not
