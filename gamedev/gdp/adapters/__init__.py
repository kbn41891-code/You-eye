"""One adapter per tool. Adding or replacing a tool means adding a class here; nothing else knows how a tool works."""
from .ai import AI
from .base import Adapter, Result
from .blender import Blender
from .comfyui import ComfyUI
from .meshy import Meshy
from .unity import Unity
from .web import Web

ADAPTERS: dict[str, type[Adapter]] = {a.name: a for a in (AI, Blender, Meshy, ComfyUI, Unity, Web)}
