"""Black-box checks for the read-only audit. Fixtures never use a live vault."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit_plugin.py"


class PluginAuditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.metadata = {
            "id": "marker-shelf",
            "name": "Marker Shelf",
            "version": "1.0.0",
            "minAppVersion": "1.13.0",
            "author": "Test Author",
            "description": "Collect highlights in a note.",
            "isDesktopOnly": False,
        }
        self.write("manifest.json", self.metadata)
        self.package = {
            "version": "1.0.0",
            "scripts": {"build": "tsc", "lint": "eslint ."},
            "devDependencies": {"obsidian": "1.16.0", "eslint-plugin-obsidianmd": "0.6.0"},
        }

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

    def source(self):
        self.write("package.json", self.package)
        self.write("package-lock.json", {})
        self.write("tsconfig.json", {"compilerOptions": {"strict": True}})
        self.write("src/main.ts", "export default class Shelf extends Plugin {}")
        self.write("README.md", "Collect highlights.")
        self.write("LICENSE", "Test fixture")

    def invoke(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.root), *args],
            capture_output=True, text=True, timeout=15,
        )

    def audit(self, *args, status=0):
        process = self.invoke("--json", *args)
        self.assertEqual(process.returncode, status, process.stdout + process.stderr)
        report = json.loads(process.stdout)
        self.assertEqual(report["root"], str(self.root.resolve()))
        self.assertEqual(sum(report["counts"].values()), len(report["findings"]))
        self.assertEqual(bool(report["counts"]["ERROR"]), status == 1)
        self.report = report
        return {item["code"]: item for item in report["findings"]}

    def test_clean_source_and_text_output(self):
        self.source()
        self.audit()
        self.assertEqual(self.report["mode"], "source")
        self.assertEqual(self.report["counts"]["WARN"], 0)
        result = self.invoke()
        self.assertEqual(result.returncode, 0)
        self.assertIn("Mode: source", result.stdout)

    def test_new_and_existing_ids(self):
        self.source()
        for plugin_id in ("obsidian-git", "marker_2", "shelf-plugin"):
            with self.subTest(plugin_id=plugin_id):
                self.write("manifest.json", dict(self.metadata, id=plugin_id))
                self.audit()
                self.audit("--published-id", plugin_id)
                self.assertEqual(self.audit("--submission", status=1)["plugin-id"]["level"], "ERROR")

    def test_published_id_change_is_an_error_even_for_valid_new_name(self):
        self.source()
        self.assertIn("published-id-mismatch", self.audit("--published-id", "other-id", status=1))
        self.assertEqual(self.invoke("--submission", "--published-id", "other-id").returncode, 2)

    def test_empty_or_path_id_is_always_invalid(self):
        for invalid in ("", " ", "..", "../notes", "folder\\file", "name\n"):
            with self.subTest(invalid=invalid):
                self.write("manifest.json", dict(self.metadata, id=invalid))
                self.assertIn("plugin-id", self.audit(status=1))

    def test_missing_parse_error_and_wrong_shape_are_distinct(self):
        self.source()
        (self.root / "manifest.json").unlink()
        self.assertIn("missing-file", self.audit(status=1))
        for value in (
            "{", '{"id": "shelf",}', '{"id": NaN}', '// comment\n{}',
            '{"id":"other",' + json.dumps(self.metadata)[1:],
        ):
            self.write("manifest.json", value)
            self.assertIn("invalid-json", self.audit(status=1))
            self.assertEqual(self.report["counts"]["ERROR"], 1)
        for value in ("null", "[]", "true"):
            self.write("manifest.json", value)
            self.assertIn("manifest-shape", self.audit(status=1))
            self.assertEqual(self.report["counts"]["ERROR"], 1)

    def test_null_optional_files_are_invalid_when_present(self):
        self.source()
        self.write("versions.json", "null")
        self.write("package.json", "null")
        result = self.audit(status=1)
        self.assertIn("versions-shape", result)
        self.assertIn("package-shape", result)

    def test_version_mapping_only_checks_current_version_if_listed(self):
        self.source()
        self.write("versions.json", {"0.8.0": "1.1.0"})
        self.audit()
        self.write("versions.json", {"1.0.0": "1.5.0"})
        self.assertIn("versions-mismatch", self.audit(status=1))
        self.write("package.json", dict(self.package, version="1.0.1"))
        self.assertIn("package-version-mismatch", self.audit(status=1))

    def test_scanner_selects_first_script_without_running_it(self):
        self.source()
        write_marker = 'node -e "require(\'fs\').writeFileSync(\'ran\', \'bad\')"'
        for names, expected in (
            (["compile"], "compile"),
            (["compile", "build:plugin"], "build:plugin"),
            (["compile", "build:plugin", "build"], "build"),
        ):
            scripts = dict.fromkeys(names, write_marker)
            self.write("package.json", dict(self.package, scripts=scripts))
            result = self.audit()
            self.assertNotIn("missing-build-script", result)
            self.assertIn(repr(expected), result["scanner-build-script"]["message"])
            self.assertFalse((self.root / "ran").exists())
        self.write("package.json", dict(self.package, scripts={"dev": "watch"}))
        self.assertIn("missing-build-script", self.audit())

    def test_invalid_first_script_does_not_select_later_build(self):
        self.source()
        self.write("package.json", dict(self.package, scripts={"build": "", "compile": "tsc"}))
        result = self.audit()
        self.assertIn("invalid-build-script", result)
        self.assertNotIn("scanner-build-script", result)

    def test_lint_script_with_source_only_scope(self):
        self.source()
        self.assertNotIn("lint-scope", self.audit())
        self.package["scripts"]["lint"] = "eslint src"
        self.write("package.json", self.package)
        self.assertIn("lint-scope", self.audit())
        self.package["scripts"]["lint"] = "eslint src manifest.json package.json LICENSE"
        self.write("package.json", self.package)
        self.assertNotIn("lint-scope", self.audit())

    def test_javascript_source_skips_typescript_config_check(self):
        self.source()
        (self.root / "src/main.ts").rename(self.root / "src/main.js")
        (self.root / "tsconfig.json").unlink()
        result = self.audit()
        self.assertEqual(self.report["mode"], "source")
        self.assertNotIn("missing-tsconfig", result)
        self.assertNotIn("source-entrypoint", result)

    def test_installation_with_only_test_typescript_stays_artifact_only(self):
        self.write("main.js", "// src/main.ts\nmodule.exports = class Shelf {};")
        self.write("src/example.spec.ts", "console.log('test only');")
        result = self.audit()
        self.assertEqual(self.report["mode"], "artifact-only")
        self.assertIn("bundle-boundaries", result)
        self.assertNotIn("console-log", result)

    def test_jsonc_comments_and_trailing_commas_preserve_quoted_text(self):
        self.source()
        self.write("tsconfig.json", r'''{
          // line comment
          "compilerOptions": {
            "paths": {"@/*": ["src/*",], "url": ["https://example.test/a,}"]},
            /* a multi-line
               comment */ "strict": true, // trailing comma
          },
        }''')
        self.audit()
        self.assertEqual(self.report["counts"]["WARN"], 0)

    def test_tsconfig_inheritance_and_invalid_config(self):
        self.source()
        self.write("tsconfig.json", {"extends": "./base.json"})
        self.write("base.json", {"compilerOptions": {"strict": True}})
        self.assertNotIn("typescript-strict", self.audit())
        self.write("tsconfig.json", {"extends": "./base.json", "compilerOptions": {"strict": False}})
        self.assertIn("typescript-strict", self.audit())
        self.write("tsconfig.json", "{ broken }")
        result = self.audit()
        self.assertIn("tsconfig-unverified", result)
        self.assertNotIn("missing-tsconfig", result)

    def test_test_and_tool_files_do_not_mask_runtime_findings(self):
        self.source()
        for path in ("src/a.test.ts", "lib/b.spec.js", "tests/c.ts", "scripts/check.js",
                     "src/__mocks__/fake.ts", "vite.config.ts", "src/a.d.ts", "e2e/setup.ts",
                     "src/testUtils/trace.ts", "vite/build.ts"):
            self.write(path, 'console.log("test");')
        self.assertNotIn("console-log", self.audit())
        self.write("src/settings.config.ts", '\nconsole.log("production");')
        item = self.audit()["console-log"]
        self.assertEqual((item["path"], item["line"]), ("src/settings.config.ts", 2))

    def test_unrelated_file_does_not_supply_settings_fallback(self):
        self.source()
        self.write("manifest.json", dict(self.metadata, minAppVersion="1.12.0"))
        self.write("src/view.ts", "export function display() {}")
        self.write("src/tab.ts", "class Tab extends PluginSettingTab { getSettingDefinitions() {} }")
        item = self.audit()["declarative-settings-compatibility"]
        self.assertEqual(item["path"], "src/tab.ts")
        self.write("src/tab.ts", "class Tab extends PluginSettingTab { getSettingDefinitions() {} display() {} }")
        self.assertNotIn("declarative-settings-compatibility", self.audit())
        self.write("manifest.json", self.metadata)
        self.assertNotIn("declarative-settings-compatibility", self.audit())

    def test_mobile_builtin_and_desktop_exemption(self):
        self.source()
        self.write("src/files.ts", "import 'node:fs/promises';")
        self.assertIn("mobile-node-api", self.audit())
        self.write("manifest.json", dict(self.metadata, isDesktopOnly=True))
        self.assertNotIn("mobile-node-api", self.audit())

    def test_artifact_maintenance_and_initial_submission(self):
        self.write("main.js", "module.exports = class Shelf {};")
        result = self.audit()
        self.assertEqual(self.report["mode"], "artifact-only")
        for code in ("missing-readme", "missing-license"):
            self.assertEqual(result[code]["level"], "INFO")
        result = self.audit("--submission", status=1)
        for code in ("missing-readme", "missing-license"):
            self.assertEqual(result[code]["level"], "ERROR")

    def test_submission_flags_empty_documents_and_reviews_alternative_names(self):
        self.source()
        self.write("README.md", "  \n")
        self.write("LICENSE", "")
        result = self.audit("--submission", status=1)
        for code in ("empty-readme", "empty-license"):
            self.assertEqual(result[code]["level"], "ERROR")
        self.source()
        (self.root / "README.md").rename(self.root / "README")
        (self.root / "LICENSE").rename(self.root / "LICENSE.md")
        self.assertEqual(self.audit()["repository-mode"]["level"], "INFO")
        self.assertEqual(self.report["counts"]["WARN"], 0)
        result = self.audit("--submission")
        for code in ("readme-filename", "license-filename"):
            self.assertEqual(result[code]["level"], "WARN")

    @unittest.skipUnless(shutil.which("node"), "Node required for bundle syntax")
    def test_mixed_repository_checks_bundle_syntax_without_execution(self):
        self.source()
        self.write("main.js", 'throw new Error("do not execute"); module.exports = {};')
        self.assertEqual(self.audit()["bundle-syntax"]["level"], "INFO")
        self.assertEqual(self.report["mode"], "mixed source-and-artifact")
        self.write("main.js", "module.exports = ;")
        self.assertEqual(self.audit(status=1)["bundle-syntax"]["level"], "ERROR")


if __name__ == "__main__":
    unittest.main()
