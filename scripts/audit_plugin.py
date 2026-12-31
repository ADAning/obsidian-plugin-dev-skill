#!/usr/bin/env python3
"""Run a conservative, read-only audit of an Obsidian plugin repository."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable


SEMVER = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
PLUGIN_ID = re.compile(r"[a-z]+(?:-[a-z]+)*")
BUILD_SCRIPTS = ("build", "build:plugin", "compile")
SOURCE_MODES = {"source", "mixed source-and-artifact"}
SKIP_DIRS = {
    ".git",
    "node_modules",
    "dist",
    "build",
    "coverage",
    ".obsidian",
    "test",
    "tests",
    "__tests__",
    "testUtils",
    "fixtures",
    "mocks",
    "__mocks__",
    "test-vault",
    "e2e",
    "e2e-tests",
    "docs",
    "scripts",
    "automation",
    "vite",
    ".pnpm-store",
    "pkg",
}
SOURCE_SUFFIXES = {".ts", ".tsx", ".js", ".jsx"}
TEST_FILE = re.compile(r"\.(?:tests?|specs?|e2e)\.")
TOOL_FILE = re.compile(
    r"^(?:eslint|jest|vite|vitest|playwright|webpack|rollup|esbuild|tsup|babel|postcss|"
    r"prettier|stylelint|tailwind|svelte)\.config\."
)


@dataclass(frozen=True)
class Finding:
    level: str
    code: str
    message: str
    path: str | None = None
    line: int | None = None


class Audit:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.findings: list[Finding] = []

    def add(
        self,
        level: str,
        code: str,
        message: str,
        path: Path | None = None,
        line: int | None = None,
    ) -> None:
        relative = None
        if path is not None:
            try:
                relative = str(path.relative_to(self.root))
            except ValueError:
                relative = str(path)
        self.findings.append(Finding(level, code, message, relative, line))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit an Obsidian plugin repository without modifying it."
    )
    parser.add_argument("root", nargs="?", default=".", help="Plugin repository root")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    release = parser.add_mutually_exclusive_group()
    release.add_argument(
        "--submission", action="store_true",
        help="Apply new-ID and repository file requirements for a first Community submission",
    )
    release.add_argument(
        "--published-id", metavar="ID",
        help="Check the manifest against an existing listing or released manifest ID",
    )
    return parser.parse_args()


def reject_constant(value: str) -> None:
    raise ValueError(f"{value} is not valid JSON")


def unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Do not silently discard the first of two conflicting IDs or version mappings."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate field {key!r}")
        result[key] = value
    return result


def read_json(audit: Audit, path: Path, required: bool = False) -> dict[str, Any] | None:
    """All three plugin metadata files must be strict JSON objects when present."""
    if not path.is_file():
        if required:
            audit.add("ERROR", "missing-file", f"Required file is missing: {path.name}", path)
        return None
    try:
        value = json.loads(
            path.read_text(encoding="utf-8"),
            parse_constant=reject_constant,
            object_pairs_hook=unique_fields,
        )
    except (OSError, ValueError) as error:
        audit.add("ERROR", "invalid-json", f"Cannot parse {path.name}: {error}", path)
        return None
    if not isinstance(value, dict):
        audit.add("ERROR", f"{path.stem}-shape", f"{path.name} must contain an object", path)
        return None
    return value


def iter_code_files(root: Path) -> Iterable[Path]:
    # Prune dependency trees before traversal. Runtime warnings should point at shipped code.
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(name for name in dirs if name not in SKIP_DIRS)
        for name in sorted(files):
            path = Path(folder) / name
            if (
                path.suffix not in SOURCE_SUFFIXES
                or name.endswith(".d.ts")
                or TEST_FILE.search(name)
                or TOOL_FILE.match(name)
            ):
                continue
            if path.is_file() and not path.is_symlink():
                yield path


def line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def semver_tuple(value: object) -> tuple[int, int, int] | None:
    if not isinstance(value, str) or SEMVER.fullmatch(value) is None:
        return None
    return tuple(int(part) for part in value.split("."))  # type: ignore[return-value]


def validate_manifest(
    audit: Audit, submission: bool, published_id: str | None
) -> dict[str, Any] | None:
    path = audit.root / "manifest.json"
    manifest = read_json(audit, path, required=True)
    if manifest is None:
        return None

    expected: dict[str, type] = {
        "id": str,
        "name": str,
        "version": str,
        "minAppVersion": str,
        "description": str,
        "author": str,
        "isDesktopOnly": bool,
    }
    for key, expected_type in expected.items():
        if key not in manifest:
            audit.add("ERROR", "manifest-field", f"manifest.json is missing {key!r}", path)
        elif type(manifest[key]) is not expected_type:
            audit.add(
                "ERROR",
                "manifest-type",
                f"manifest.json field {key!r} must be {expected_type.__name__}",
                path,
            )

    plugin_id = manifest.get("id")
    if isinstance(plugin_id, str):
        if published_id is not None and plugin_id != published_id:
            audit.add(
                "ERROR", "published-id-mismatch",
                f"Manifest id {plugin_id!r} differs from the published id {published_id!r}. "
                "Preserve the existing installation identity",
                path,
            )
        if (
            not plugin_id.strip()
            or plugin_id in {".", ".."}
            or re.search(r"[/\\\x00-\x1f\x7f]", plugin_id)
        ):
            audit.add("ERROR", "plugin-id", "Plugin id must be a nonempty folder name", path)
        elif (
            not PLUGIN_ID.fullmatch(plugin_id)
            or "obsidian" in plugin_id.lower()
            or plugin_id.lower().endswith("plugin")
        ):
            if submission:
                audit.add(
                    "ERROR", "plugin-id",
                    "Use lowercase words separated by hyphens for a new id. "
                    "It cannot contain 'obsidian' or end with 'plugin'", path,
                )
            elif published_id is None:
                audit.add(
                    "INFO", "legacy-id",
                    "Preserve published ids. For a new listing, check this id with --submission", path,
                )
        if audit.root.parent.name == "plugins" and audit.root.name != plugin_id:
            audit.add(
                "WARN",
                "folder-id-mismatch",
                f"Local plugin folder {audit.root.name!r} does not match manifest id {plugin_id!r}",
                path,
            )

    for key in ("version", "minAppVersion"):
        value = manifest.get(key)
        if isinstance(value, str) and SEMVER.fullmatch(value) is None:
            audit.add("ERROR", "semver", f"{key} must use exact x.y.z format", path)

    for field in ("name", "description", "author"):
        if isinstance(manifest.get(field), str) and not manifest[field].strip():
            audit.add("ERROR", "manifest-value", f"Plugin {field} must not be empty", path)
    description = manifest.get("description")
    if isinstance(description, str) and description.strip():
        if len(description) > 250:
            audit.add(
                "WARN",
                "manifest-description",
                "Community directory descriptions must be at most 250 characters",
                path,
            )
        if not description.rstrip().endswith("."):
            audit.add(
                "WARN",
                "manifest-description",
                "Community directory descriptions should end with a period",
                path,
            )
    return manifest


def validate_versions(audit: Audit, manifest: dict[str, Any] | None) -> None:
    path = audit.root / "versions.json"
    versions = read_json(audit, path)
    if versions is None:
        return
    for plugin_version, app_version in versions.items():
        if not isinstance(plugin_version, str) or SEMVER.fullmatch(plugin_version) is None:
            audit.add("ERROR", "versions-key", f"Invalid plugin version key: {plugin_version!r}", path)
        if not isinstance(app_version, str) or SEMVER.fullmatch(app_version) is None:
            audit.add(
                "ERROR",
                "versions-value",
                f"Invalid minimum app version for {plugin_version!r}: {app_version!r}",
                path,
            )
    if manifest is None:
        return
    current = manifest.get("version")
    minimum = manifest.get("minAppVersion")
    if isinstance(current, str) and current in versions and versions[current] != minimum:
        audit.add(
            "ERROR",
            "versions-mismatch",
            f"versions.json maps {current} to {versions[current]!r}, not manifest minAppVersion {minimum!r}",
            path,
        )


def classify_repository(audit: Audit, code_files: list[Path]) -> str:
    package_path = audit.root / "package.json"
    main_path = audit.root / "main.js"
    has_source = any(
        path != main_path
        and ("src" in path.relative_to(audit.root).parts or path.suffix in {".ts", ".tsx"})
        for path in code_files
    )
    has_package = package_path.is_file()
    has_main = main_path.is_file()

    if has_package and has_source and has_main:
        mode = "mixed source-and-artifact"
    elif has_package and has_source:
        mode = "source"
    elif has_main and not has_package and not has_source:
        mode = "artifact-only"
    else:
        mode = "unclassified"
    audit.add("INFO", "repository-mode", f"Repository mode: {mode}")

    if mode == "unclassified":
        audit.add(
            "WARN",
            "repository-mode",
            "Could not identify a normal source project or artifact-only plugin layout",
        )
    return mode


def validate_package(
    audit: Audit, mode: str, manifest: dict[str, Any] | None
) -> None:
    path = audit.root / "package.json"
    package = read_json(audit, path)
    if package is None:
        return
    scripts = package.get("scripts", {})
    if not isinstance(scripts, dict):
        audit.add("ERROR", "package-scripts", "package.json scripts must be an object", path)
    elif mode in SOURCE_MODES:
        selected = next((key for key in BUILD_SCRIPTS if key in scripts), None)
        if selected is None:
            audit.add(
                "WARN",
                "missing-build-script",
                "No scanner build script found (build, build:plugin, compile)",
                path,
            )
        elif not isinstance(scripts[selected], str) or not scripts[selected].strip():
            audit.add("WARN", "invalid-build-script", f"First scanner script {selected!r} is invalid", path)
        else:
            audit.add(
                "INFO", "scanner-build-script",
                f"Scanner selects {selected!r} first. Verify that it produces a production bundle", path,
            )
        lint = scripts.get("lint")
        if not isinstance(lint, str) or not lint.strip():
            audit.add(
                "WARN",
                "missing-lint-script",
                "Source project has no lint script",
                path,
            )
        elif re.fullmatch(r"(?:npx\s+)?eslint\s+(?:\./)?src/?", lint.strip()):
            audit.add(
                "WARN", "lint-scope",
                "The lint script targets src only. Verify root manifest, license and package "
                "coverage separately from the plugin root", path,
            )

    package_version = package.get("version")
    manifest_version = manifest.get("version") if manifest is not None else None
    if (
        isinstance(package_version, str)
        and isinstance(manifest_version, str)
        and package_version != manifest_version
    ):
        audit.add(
            "ERROR",
            "package-version-mismatch",
            f"package.json version {package_version!r} does not match manifest version {manifest_version!r}",
            path,
        )

    dependencies: dict[str, Any] = {}
    for key in ("dependencies", "devDependencies"):
        value = package.get(key)
        if isinstance(value, dict):
            dependencies.update(value)
    if mode in SOURCE_MODES and "obsidian" not in dependencies:
        audit.add(
            "WARN",
            "obsidian-types",
            "Source project does not declare the obsidian package for API types",
            path,
        )
    if "moment" in dependencies:
        audit.add(
            "WARN",
            "bundled-moment",
            "Import moment from obsidian instead of adding a second moment dependency",
            path,
        )
    if "eslint" in dependencies and "eslint-plugin-obsidianmd" not in dependencies:
        audit.add(
            "WARN",
            "obsidian-eslint",
            "Add the official eslint-plugin-obsidianmd checks or document an equivalent shared configuration",
            path,
        )

    lockfiles = [
        name
        for name in ("package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb")
        if (audit.root / name).is_file()
    ]
    if mode in SOURCE_MODES and not lockfiles:
        audit.add("WARN", "missing-lockfile", "Source project has no recognized package-manager lockfile")
    if len(lockfiles) > 1:
        audit.add("WARN", "multiple-lockfiles", f"Multiple package-manager lockfiles found: {', '.join(lockfiles)}")


JSON_STRING = r'"(?:[^"\\]|\\.)*"'
JSONC_COMMENT = re.compile(JSON_STRING + r"|//[^\r\n]*|/\*[\s\S]*?\*/")
JSONC_TRAILING_COMMA = re.compile(JSON_STRING + r"|,(?=\s*[\]}])")


def check_tsconfig(audit: Audit) -> None:
    path = audit.root / "tsconfig.json"
    if not path.is_file():
        audit.add("WARN", "missing-tsconfig", "TypeScript project has no root tsconfig.json", path)
        return

    # Only tsconfig permits JSONC. Match strings first so URLs and globs survive both passes.
    try:
        text = path.read_text(encoding="utf-8-sig")
        text = JSONC_COMMENT.sub(lambda m: " " if m[0].startswith("/") else m[0], text)
        text = JSONC_TRAILING_COMMA.sub(lambda m: "" if m[0] == "," else m[0], text)
        config = json.loads(text, parse_constant=reject_constant)
        if not isinstance(config, dict) or not isinstance(config.get("compilerOptions", {}), dict):
            raise ValueError("Expected object-valued config and compilerOptions")
    except (OSError, ValueError):
        audit.add(
            "WARN", "tsconfig-unverified",
            "Cannot interpret tsconfig.json statically. Check the project's tsc --showConfig", path,
        )
        return

    options = config.get("compilerOptions", {})
    if "strict" not in options and ("extends" in config or "references" in config):
        audit.add(
            "INFO", "tsconfig-unverified",
            "Check inherited or referenced options with the project's tsc --showConfig -p <config>", path,
        )
    elif options.get("strict") is not True:
        audit.add("WARN", "typescript-strict", "Review TypeScript strict mode and project requirements", path)


def validate_source_tooling(audit: Audit, mode: str, code_files: list[Path]) -> None:
    if mode not in SOURCE_MODES:
        return
    if any(path.suffix in {".ts", ".tsx"} for path in code_files):
        check_tsconfig(audit)
    audit.add(
        "INFO", "lint-coverage",
        "Run the project's lint checks separately. Verify type information, minAppVersion and "
        "root metadata coverage with eslint-plugin-obsidianmd",
    )

    for path in audit.root.glob("*.map"):
        audit.add(
            "WARN",
            "source-map-artifact",
            "Do not ship source maps as Community plugin release assets",
            path,
        )

    data_path = audit.root / "data.json"
    if data_path.is_file():
        audit.add(
            "WARN",
            "development-data",
            "Repository root contains data.json; do not commit development settings or secrets",
            data_path,
        )


def validate_project_files(audit: Audit, mode: str, submission: bool) -> None:
    level = "ERROR" if submission else ("INFO" if mode == "artifact-only" else "WARN")
    for kind, names in (
        ("readme", ("README.md", "README")),
        ("license", ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING")),
    ):
        expected = audit.root / names[0]
        found = next((audit.root / name for name in names if (audit.root / name).is_file()), None)
        if found is None:
            audit.add(
                level, f"missing-{kind}",
                f"Initial Community submission requires a repository-root {expected.name}", expected,
            )
        elif submission:
            if found != expected:
                audit.add(
                    "WARN", f"{kind}-filename",
                    f"The submission guide specifies {expected.name}. Verify recognition of {found.name}",
                    found,
                )
            try:
                if not found.read_text(encoding="utf-8", errors="replace").strip():
                    audit.add("ERROR", f"empty-{kind}", f"{found.name} contains no text", found)
            except OSError as error:
                audit.add("WARN", f"{kind}-unverified", f"Cannot read {found.name}: {error}", found)


def validate_source_entrypoint(audit: Audit, mode: str) -> None:
    if mode not in SOURCE_MODES:
        return
    candidates = [
        folder / f"main.{suffix}"
        for folder in (audit.root / "src", audit.root)
        for suffix in ("ts", "tsx", "js", "jsx")
        if folder != audit.root or suffix != "js"
    ]
    entrypoint = next((path for path in candidates if path.is_file()), None)
    if entrypoint is None:
        audit.add(
            "WARN",
            "source-entrypoint",
            "Confirm the bundler entry point exports the plugin. No conventional source entry found",
        )
        return
    text = entrypoint.read_text(encoding="utf-8", errors="replace")
    has_default_export = re.search(r"\bexport\s+default\b", text) is not None
    reexports_default = re.search(r"\bexport\s*\{[^}]*\bdefault\b[^}]*\}\s*from\b", text) is not None
    if not has_default_export and not reexports_default:
        audit.add(
            "WARN",
            "source-entrypoint",
            "Plugin source entry point has no visible default export",
            entrypoint,
        )


def validate_bundle(audit: Audit, mode: str) -> None:
    path = audit.root / "main.js"
    if not path.is_file():
        if mode == "source":
            audit.add(
                "INFO",
                "bundle-missing",
                "main.js is not built yet; create and verify it before live testing or release",
                path,
            )
        return
    text = path.read_text(encoding="utf-8", errors="replace")
    if mode == "artifact-only":
        module_comments = len(re.findall(r"(?m)^//\s+src/[^\n]+", text))
        if module_comments:
            audit.add(
                "INFO", "bundle-boundaries",
                f"Bundled main.js retains {module_comments} source-module comments", path,
            )
    if "module.exports" not in text and "exports." not in text:
        audit.add("WARN", "bundle-format", "main.js does not visibly expose a CommonJS export", path)
    if "sourceMappingURL=" in text:
        audit.add(
            "WARN",
            "bundle-sourcemap",
            "main.js contains a source-map reference; install a production bundle before release",
            path,
        )

    node = shutil.which("node")
    if node is None:
        audit.add("WARN", "node-missing", "Node.js is unavailable; skipped `node --check main.js`")
        return
    try:
        result = subprocess.run(
            [node, "--check", str(path)],
            cwd=audit.root,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        audit.add("WARN", "bundle-unverified", f"Could not run node --check: {error}", path)
        return
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip().splitlines()
        useful_detail = next(
            (line.strip() for line in detail if "SyntaxError" in line),
            detail[0].strip() if detail else "unknown syntax error",
        )
        audit.add(
            "ERROR",
            "bundle-syntax",
            f"node --check failed: {useful_detail}",
            path,
        )
    else:
        audit.add("INFO", "bundle-syntax", "main.js passes `node --check`", path)


def scan_code(
    audit: Audit,
    manifest: dict[str, Any] | None,
    code_files: list[Path],
    mode: str,
) -> None:
    mobile = manifest is not None and manifest.get("isDesktopOnly") is False
    checks: list[tuple[str, str, str, re.Pattern[str], bool]] = [
        (
            "WARN",
            "browser-fetch",
            "Review browser fetch/axios use; Obsidian plugins normally prefer requestUrl",
            re.compile(r"\bfetch\s*\(|\baxios\s*\."),
            True,
        ),
        (
            "WARN",
            "permanent-delete",
            "Review deletion and confirmation. Check FileManager.trashFile support (1.6.6+)",
            re.compile(r"\b(?:this\.)?app\.vault\.delete\s*\(|\bvault\.delete\s*\("),
            True,
        ),
        (
            "WARN",
            "adapter-api",
            "Prefer Vault/FileManager APIs over direct adapter access",
            re.compile(r"\.(?:vault\.)?adapter\."),
            True,
        ),
        (
            "WARN",
            "vault-modify",
            "Review full-document Vault.modify use; prefer Editor or Vault.process and protect concurrent edits",
            re.compile(r"\.vault\.modify\s*\("),
            True,
        ),
        (
            "WARN",
            "hardcoded-config-dir",
            "Do not hardcode .obsidian; use Vault.configDir",
            re.compile(r"[\"'`]\.obsidian(?:/|[\"'`])"),
            True,
        ),
        (
            "WARN",
            "console-log",
            "Remove development console.log calls from production code",
            re.compile(r"\bconsole\.log\s*\("),
            True,
        ),
        (
            "WARN",
            "unsafe-html",
            "Avoid innerHTML, outerHTML, and insertAdjacentHTML for user or vault content; build DOM nodes instead",
            re.compile(r"\.(?:innerHTML|outerHTML)\s*=|\.insertAdjacentHTML\s*\("),
            True,
        ),
        (
            "WARN",
            "default-hotkey",
            "Avoid default command hotkeys because they can conflict with user and plugin bindings",
            re.compile(r"\bhotkeys\s*:\s*\[(?!\s*\])"),
            True,
        ),
        (
            "WARN",
            "global-app",
            "Use the App reference supplied by the plugin instead of window.app",
            re.compile(r"\bwindow\.app\b"),
            True,
        ),
        (
            "WARN",
            "scan-for-path",
            "Resolve known paths directly instead of scanning Vault.getFiles() with find",
            re.compile(r"\.vault\.getFiles\s*\(\s*\)\s*\.find\s*\("),
            True,
        ),
        (
            "WARN",
            "mobile-node-api",
            "Mobile-compatible plugin references a Node/Electron module; gate and load it dynamically or mark desktop-only",
            re.compile(
                r"\b(?:from\s*|import\s*|require\s*\()\s*['\"](?:node:)?"
                r"(?:fs|path|electron|os|child_process|crypto|http|https|stream|zlib)(?:/[^'\"]+)?['\"]"
            ),
            mobile,
        ),
        (
            "WARN",
            "mobile-platform",
            "Mobile-compatible plugin uses process.platform; use Obsidian Platform",
            re.compile(r"\bprocess\.platform\b"),
            mobile,
        ),
    ]

    minimum = semver_tuple(manifest.get("minAppVersion")) if manifest is not None else None
    plugin_id = manifest.get("id") if manifest is not None else None
    has_plugin_class = False
    for path in code_files:
        if mode in SOURCE_MODES and path == audit.root / "main.js":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if re.search(r"\bextends\s+(?:\w+\.)?Plugin\b", text):
            has_plugin_class = True
        for level, code, message, pattern, enabled in checks:
            if not enabled:
                continue
            match = pattern.search(text)
            if match is not None:
                audit.add(level, code, message, path, line_number(text, match.start()))

        placeholder = re.search(r"\b(?:MyPlugin|MyPluginSettings|SamplePlugin|SampleSettingTab)\b", text)
        if placeholder:
            audit.add(
                "WARN", "sample-placeholder", "Review sample-plugin classes before submission",
                path, line_number(text, placeholder.start()),
            )

        if minimum is not None and minimum < (1, 13, 0):
            definitions = re.search(r"\bgetSettingDefinitions\s*\(", text)
            if definitions and not re.search(r"\bdisplay\s*\(", text):
                audit.add(
                    "WARN", "declarative-settings-compatibility",
                    "No display() fallback visible in this file. Check each PluginSettingTab "
                    "with settings-tab/require-display for Obsidian below 1.13.0",
                    path, line_number(text, definitions.start()),
                )

        if isinstance(plugin_id, str) and plugin_id:
            duplicated_id = re.search(
                rf"\baddCommand\s*\(\s*\{{[\s\S]{{0,1200}}?\bid\s*:\s*['\"]{re.escape(plugin_id)}(?:-|['\"])",
                text,
            )
            if duplicated_id:
                audit.add(
                    "WARN", "command-id-prefix",
                    "Check for a repeated plugin prefix. Preserve existing bindings for published commands",
                    path, line_number(text, duplicated_id.start()),
                )

    if mode in SOURCE_MODES and not has_plugin_class:
        audit.add(
            "WARN",
            "plugin-class",
            "Could not find a plugin class extending Obsidian Plugin; confirm the default entry export is loadable",
        )


def report(audit: Audit, mode: str, as_json: bool) -> int:
    counts = {
        level: sum(1 for finding in audit.findings if finding.level == level)
        for level in ("ERROR", "WARN", "INFO")
    }
    if as_json:
        print(
            json.dumps(
                {
                    "root": str(audit.root),
                    "mode": mode,
                    "counts": counts,
                    "findings": [asdict(finding) for finding in audit.findings],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"Obsidian plugin audit: {audit.root}")
        print(f"Mode: {mode}")
        for finding in audit.findings:
            location = ""
            if finding.path is not None:
                location = f" {finding.path}"
                if finding.line is not None:
                    location += f":{finding.line}"
            print(f"[{finding.level}] {finding.code}:{location} {finding.message}")
        print(f"Summary: {counts['ERROR']} error(s), {counts['WARN']} warning(s), {counts['INFO']} info")
    return 1 if counts["ERROR"] else 0


def main() -> int:
    args = parse_args()
    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"error: not a directory: {root}", file=sys.stderr)
        return 2

    audit = Audit(root)
    manifest = validate_manifest(audit, args.submission, args.published_id)
    validate_versions(audit, manifest)
    code_files = list(iter_code_files(root))
    mode = classify_repository(audit, code_files)
    validate_package(audit, mode, manifest)
    validate_source_tooling(audit, mode, code_files)
    validate_project_files(audit, mode, args.submission)
    validate_source_entrypoint(audit, mode)
    validate_bundle(audit, mode)
    scan_code(audit, manifest, code_files, mode)
    return report(audit, mode, args.json)


if __name__ == "__main__":
    raise SystemExit(main())
