"""Shared helpers for the offline test suite (stdlib unittest only)."""
import importlib.util
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(ROOT, "plugins", "science-kit")
SCRIPTS = os.path.join(PLUGIN, "scripts")


def load_scitools():
    spec = importlib.util.spec_from_file_location("scitools", os.path.join(SCRIPTS, "scitools.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
