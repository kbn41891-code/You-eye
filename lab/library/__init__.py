"""The growing model library. Every module here is imported automatically and registers its models with
`lab.models.register`. To add a model, add a module (or extend one) and a test in tests/test_model_library.py
that checks it against a published value. Rules for every model: see lab/library/CONTRIBUTING.md.
"""
import importlib
import pkgutil

for _m in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
    if not _m.name.startswith("_"):
        importlib.import_module(f"{__name__}.{_m.name}")
