"""Tests for dtpl (detection-templates)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from dtpl import render as R  # noqa: E402

MANIFEST = os.path.join(ROOT, "dtpl", "templates.json")
EXAMPLES = os.path.join(ROOT, "dtpl", "examples", "silverfox.json")


class TestRenderText(unittest.TestCase):
    def test_replaces_known(self):
        self.assertEqual(R.render_text("a {{x}} b {{ y }}", {"x": "1", "y": "2"}), "a 1 b 2")

    def test_missing_raises(self):
        with self.assertRaises(R.TemplateError) as cm:
            R.render_text("a {{x}}", {})
        self.assertIn("x", str(cm.exception))

    def test_placeholders(self):
        self.assertEqual(R.placeholders("{{a}} {{b}} {{a}}"), ["a", "b"])


class TestManifest(unittest.TestCase):
    def test_load(self):
        tpls = R.load_manifest(MANIFEST)
        self.assertGreaterEqual(len(tpls), 8)
        kinds = {t.kind for t in tpls}
        for k in ("sigma", "splunk", "defender-xdr", "elastic-eql", "suricata", "yara"):
            self.assertIn(k, kinds)

    def test_unique_ids(self):
        tpls = R.load_manifest(MANIFEST)
        self.assertEqual(len(tpls), len({t.id for t in tpls}))

    def test_find_unknown(self):
        with self.assertRaises(R.TemplateError):
            R.find_template(R.load_manifest(MANIFEST), "nope.nope")

    def test_validate_clean(self):
        self.assertEqual(R.validate(MANIFEST), [])

    def test_validate_detects_undeclared_placeholder(self):
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "t"))
            with open(os.path.join(td, "t", "x.yml"), "w", encoding="utf-8") as fh:
                fh.write("title: {{title}}\nid: {{missing_var}}\n")
            manifest = {
                "templates": [{
                    "id": "x", "kind": "sigma", "path": "t/x.yml", "title": "x",
                    "vars": {"title": {"required": True}},
                }]
            }
            mp = os.path.join(td, "templates.json")
            with open(mp, "w", encoding="utf-8") as fh:
                json.dump(manifest, fh)
            errors = R.validate(mp)
            self.assertTrue(any("missing_var" in e for e in errors), errors)

    def test_validate_duplicate_id(self):
        with tempfile.TemporaryDirectory() as td:
            manifest = {"templates": [
                {"id": "a", "kind": "sigma", "path": "a.yml", "title": "a"},
                {"id": "a", "kind": "sigma", "path": "b.yml", "title": "b"},
            ]}
            mp = os.path.join(td, "templates.json")
            with open(mp, "w", encoding="utf-8") as fh:
                json.dump(manifest, fh)
            self.assertTrue(any("duplicate" in e for e in R.validate(mp)))


class TestRenderTemplate(unittest.TestCase):
    def setUp(self):
        self.root, self.templates = R._load_manifest_file(MANIFEST)
        self.vars = R.load_vars_file(EXAMPLES)

    def test_render_all_with_examples(self):
        for tpl in self.templates:
            out = R.render_template(tpl, self.vars, self.root)
            self.assertNotIn("{{", out, tpl.id)
            self.assertGreater(len(out), 20, tpl.id)

    def test_unknown_var_ignored_by_default(self):
        tpl = R.find_template(self.templates, "yara.sha256_match")
        out = R.render_template(tpl, dict(self.vars, bogus="x"), self.root)
        self.assertNotIn("{{", out)

    def test_unknown_var_strict_raises(self):
        tpl = R.find_template(self.templates, "yara.sha256_match")
        minimal = {"rule_name": "R", "description": "d", "sha256": "0" * 64, "bogus": "x"}
        with self.assertRaises(R.TemplateError) as cm:
            R.render_template(tpl, minimal, self.root, strict=True)
        self.assertIn("bogus", str(cm.exception))

    def test_missing_required_raises(self):
        tpl = R.find_template(self.templates, "suricata.dns_query_domain")
        with self.assertRaises(R.TemplateError) as cm:
            R.render_template(tpl, {}, self.root)
        self.assertIn("rule_msg", str(cm.exception))

    def test_default_used(self):
        tpl = R.find_template(self.templates, "elastic_eql.service_imagepath")
        out = R.render_template(tpl, {}, self.root)
        self.assertIn("TCLService", out)

    def test_override_default(self):
        tpl = R.find_template(self.templates, "elastic_eql.service_imagepath")
        out = R.render_template(tpl, {"service_name": "OtherSvc"}, self.root)
        self.assertIn("OtherSvc", out)

    def test_sigma_renders_parseable_yaml(self):
        try:
            import yaml  # type: ignore
        except ImportError:
            self.skipTest("pyyaml not installed")
        tpl = R.find_template(self.templates, "sigma.win_service_nonbin")
        out = R.render_template(tpl, self.vars, self.root)
        doc = yaml.safe_load(out)
        self.assertEqual(doc["id"], self.vars["rule_uuid"])
        self.assertIn("detection", doc)

    def test_suricata_has_sid(self):
        tpl = R.find_template(self.templates, "suricata.dns_query_domain")
        out = R.render_template(tpl, {"rule_msg": "m", "domain": "x.test", "sid": "42"}, self.root)
        self.assertIn("sid:42;", out)
        self.assertIn("content:\"x.test\"", out)

    def test_yara_compiles(self):
        try:
            import yara  # type: ignore
        except ImportError:
            self.skipTest("yara-python not installed")
        tpl = R.find_template(self.templates, "yara.sha256_match")
        out = R.render_template(tpl, self.vars, self.root)
        rules = yara.compile(source=out)
        self.assertIn("SilverFox_TrueSight_Driver", [r.identifier for r in rules])


class TestCli(unittest.TestCase):
    def _run(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "dtpl", *args], cwd=ROOT,
            capture_output=True, text=True, encoding="utf-8",
        )

    def test_list_and_validate(self):
        r = self._run("list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("templates", r.stdout)
        r = self._run("validate")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("ok:", r.stdout)

    def test_render_single(self):
        r = self._run("render", "suricata.dns_query_domain",
                      "--var", "rule_msg=test", "--var", "domain=evil.test", "--var", "sid=7")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("sid:7;", r.stdout)

    def test_render_all(self):
        with tempfile.TemporaryDirectory() as td:
            r = self._run("render-all", "--vars", EXAMPLES, "--out", td)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertGreaterEqual(len(os.listdir(td)), 8)

    def test_render_missing_var_fails(self):
        r = self._run("render", "suricata.dns_query_domain")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("missing", r.stderr.lower())


if __name__ == "__main__":
    unittest.main()
