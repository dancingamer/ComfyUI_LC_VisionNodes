"""Tests for this pack. No GPU, no models, nothing to install. From the ComfyUI_windows_portable folder:

    python_embeded\\python.exe -s ComfyUI\\custom_nodes\\ComfyUI_LC_Vision_nodes\\tests\\test_pack.py
"""
import ast
import contextlib
import importlib
import io
import os
import sys
import tempfile
import types
import unittest

PACK = os.path.abspath(os.environ.get("LC_TEST_PACK") or os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
COMFY = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.argv = [sys.argv[0], "--cpu"]  # ComfyUI reads its settings from here
sys.path.insert(0, COMFY)
import comfy.options

comfy.options.enable_args_parsing()
_pkg = types.ModuleType("lc_pack")  # the pack without its __init__: no server, no banner, no routes
_pkg.__path__ = [PACK]
sys.modules["lc_pack"] = _pkg


def load(name):
    with contextlib.redirect_stdout(io.StringIO()):
        return importlib.import_module("lc_pack." + name)


def said(fn, *args, **kwargs):
    """(what fn returned, what it printed)"""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        result = fn(*args, **kwargs)
    return result, out.getvalue()


def broken(*args, **kwargs):
    raise OSError("disk full")


class Titles(unittest.TestCase):
    def test_mr_does_not_end_a_sentence(self):
        self.assertEqual(load("lc_vision_director")._sentences("Mr. Chen takes a breath. He nods.")[0], "Mr. Chen takes a breath.")

    def test_a_quoted_line_goes_with_its_speaker(self):
        self.assertNotIn("Mr", load("lc_vision_moviemaker")._drop_quoted('He waits. Mr. Chen says "Hello there." She nods.'))


class Replies(unittest.TestCase):
    """What the assistant proposes comes back as JSON, not always tidy."""

    def test_actions(self):
        parse = load("lc_vision_assistant")._parse
        one = {"do": "set", "node": 3}
        self.assertEqual(parse('[{"do": "set", "node": 3}]'), [one])
        self.assertEqual(parse('{"do": "set", "node": 3}'), [one])
        self.assertEqual(parse('{"do": "set", "node": 3},\nnot json\n{"note": 1}'), [one])


class Source(unittest.TestCase):
    def test_every_file_compiles(self):
        for name in sorted(os.listdir(PACK)):
            if name.endswith(".py"):
                with open(os.path.join(PACK, name), encoding="utf-8") as f:
                    ast.parse(f.read(), name)

    def test_a_route_that_fails_to_load_says_so(self):
        """Buttons and panels that die at startup must leave a line in the console."""
        silent = []
        for name in sorted(os.listdir(PACK)):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(PACK, name), encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for node in tree.body:
                if isinstance(node, ast.Try) and "PromptServer" in ast.dump(node):
                    silent += [f"{name}:{h.lineno}" for h in node.handlers if all(isinstance(x, ast.Pass) for x in h.body)]
        self.assertEqual(silent, [])


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], "-v"])
