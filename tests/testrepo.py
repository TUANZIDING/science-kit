"""Repository consistency: versions, manifests, skills and the commands they cite."""
import json
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import ROOT, PLUGIN, load_scitools  # noqa: E402

st = load_scitools()


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def subcommands():
    return set(re.findall(r'= add\("([a-z0-9_-]+)"', read(PLUGIN, "scripts", "scitools.py")))


def skill_dirs():
    d = os.path.join(PLUGIN, "skills")
    return sorted(x for x in os.listdir(d) if os.path.isdir(os.path.join(d, x)))


class Versions(unittest.TestCase):
    def test_all_versions_agree(self):
        v = st.__version__
        cc = json.loads(read(PLUGIN, ".claude-plugin", "plugin.json"))
        cx = json.loads(read(PLUGIN, ".codex-plugin", "plugin.json"))
        mk = json.loads(read(ROOT, ".claude-plugin", "marketplace.json"))
        self.assertEqual(cc["version"], v, "Claude Code plugin.json")
        self.assertEqual(cx["version"], v, "Codex plugin.json")
        self.assertEqual(mk["metadata"]["version"], v, "marketplace metadata")
        self.assertEqual(mk["plugins"][0]["version"], v, "marketplace plugin entry")
        self.assertIn(f"version: {v}", read(ROOT, "CITATION.cff"))
        self.assertIn(f'__version__ = "{v}"', read(PLUGIN, "scripts", "guidelinecheck.py"))
        first = re.search(r"^## (\S+)", read(ROOT, "CHANGELOG.md"), re.M).group(1)
        self.assertEqual(first, v, "top CHANGELOG entry")

    def test_codex_manifest_points_at_skills(self):
        cx = json.loads(read(PLUGIN, ".codex-plugin", "plugin.json"))
        self.assertTrue(os.path.isdir(os.path.join(PLUGIN, cx["skills"])))
        mk = json.loads(read(ROOT, ".agents", "plugins", "marketplace.json"))
        self.assertTrue(os.path.isdir(os.path.join(ROOT, mk["plugins"][0]["source"]["path"])))


class Skills(unittest.TestCase):
    def test_frontmatter(self):
        for d in skill_dirs():
            text = read(PLUGIN, "skills", d, "SKILL.md")
            m = re.match(r"---\n(.*?)\n---\n", text, re.S)
            self.assertIsNotNone(m, d)
            name = re.search(r"^name:\s*(\S+)", m.group(1), re.M)
            desc = re.search(r"^description:\s*(.+)", m.group(1), re.M)
            self.assertTrue(name and name.group(1) == d, f"{d}: name must equal folder")
            self.assertTrue(desc and len(desc.group(1)) > 40, f"{d}: description too short")

    def test_cited_commands_exist(self):
        cmds = subcommands()
        files = [os.path.join(PLUGIN, "skills", d, "SKILL.md") for d in skill_dirs()]
        cdir = os.path.join(PLUGIN, "commands")
        files += [os.path.join(cdir, f) for f in os.listdir(cdir)]
        missing = []
        for fp in files:
            for c in re.findall(r"`scitools(?:\.py)? ([a-z][a-z0-9_-]*)", read(fp)):
                if c not in cmds:
                    missing.append(f"{os.path.relpath(fp, PLUGIN)}: {c}")
        self.assertEqual(missing, [], "skills cite subcommands that do not exist")

    def test_cited_flags_exist(self):
        """Every --flag shown next to a scitools command in a skill is accepted by that command."""
        import io
        from contextlib import redirect_stdout
        helps = {}

        def flags_of(cmd):
            if cmd not in helps:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    try:
                        st.main([cmd, "-h"])
                    except SystemExit:
                        pass
                helps[cmd] = set(re.findall(r"(--[a-z][a-z0-9-]*)", buf.getvalue()))
            return helps[cmd]

        cmds = subcommands()
        bad = []
        for d in skill_dirs():
            text = read(PLUGIN, "skills", d, "SKILL.md")
            for span in re.findall(r"`(scitools(?:\.py)? [^`]+)`", text):
                c = span.split()[1]
                if c not in cmds:
                    continue
                for fl in re.findall(r"(?<![\w-])(--[a-z][a-z0-9-]*)", span):
                    if fl not in flags_of(c):
                        bad.append(f"{d}: scitools {c} {fl}")
        self.assertEqual(sorted(set(bad)), [], "skills show flags the command does not accept")

    def test_documented_counts(self):
        n_sk, n_cmd = len(skill_dirs()), len(subcommands())
        readme = read(PLUGIN, "README.md")
        self.assertIn(f"{n_sk} 个技能", readme)
        self.assertIn(f"{n_cmd} 个子命令", readme)
        cx = json.loads(read(PLUGIN, ".codex-plugin", "plugin.json"))
        self.assertIn(f"{n_cmd} commands", cx["interface"]["longDescription"])


if __name__ == "__main__":
    unittest.main()
