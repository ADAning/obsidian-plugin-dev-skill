#!/usr/bin/env python3
"""Run a conservative, read-only audit of an Obsidian plugin repository."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable


SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
PLUGIN_ID = re.compile(r"^[a-z]+(?:-[a-z]+)*$")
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
    "fixtures",
    "mocks",
}
SOURCE_SUFFIXES = {".ts", ".tsx", ".js", ".jsx"}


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
    return parser.parse_args()


def read_json(audit: Audit, path: Path, required: bool = False) -> Any | None:
    if not path.is_file():
        if required:
            audit.add("ERROR", "missing-file", f"Required file is missing: {path.name}", path)
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        audit.add("ERROR", "invalid-json", f"Cannot parse {path.name}: {error}", path)
        return None


def iter_code_files(root: Path) -> Iterable[Path]:
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix not in SOURCE_SUFFIXES:
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts[:-1]):
            continue
        yield path


def line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def semver_tuple(value: object) -> tuple[int, int, int] | None:
    if not isinstance(value, str) or SEMVER.fullmatch(value) is None:
        return None
    return tuple(int(part) for part in value.split("."))  # type: ignore[return-value]


def validate_manifest(audit: Audit, manifest: Any) -> dict[str, Any] | None:
    path = audit.root / "manifest.json"
    if not isinstance(manifest, dict):
        if manifest is not None:
            audit.add("ERROR", "manifest-shape", "manifest.json must contain an object", path)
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
        if PLUGIN_ID.fullmatch(plugin_id) is None:
            audit.add(
                "ERROR",
                "plugin-id",
                "Plugin id must contain lowercase letters and hyphens only",
                path,
            )
        if "obsidian" in plugin_id.lower():
            audit.add("ERROR", "plugin-id", "Plugin id must not contain 'obsidian'", path)
        if plugin_id.endswith("plugin"):
            audit.add("ERROR", "plugin-id", "Plugin id must not end with 'plugin'", path)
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

    if isinstance(manifest.get("name"), str) and not manifest["name"].strip():
        audit.add("ERROR", "manifest-value", "Plugin name must not be empty", path)
    if isinstance(manifest.get("description"), str) and not manifest["description"].strip():
        audit.add("ERROR", "manifest-value", "Plugin description must not be empty", path)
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
    if not isinstance(versions, dict):
        audit.add("ERROR", "versions-shape", "versions.json must contain an object", path)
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
    source_files = [
        path
        for path in code_files
        if path != main_path and ("src" in path.relative_to(audit.root).parts or path.suffix in {".ts", ".tsx"})
    ]
    has_package = package_path.is_file()
    has_main = main_path.is_file()
    has_source = bool(source_files)

    if has_package and has_source and has_main:
        mode = "mixed source-and-artifact"
    elif has_package and has_source:
        mode = "source"
    elif has_main and not has_package and not has_source:
        mode = "artifact-only"
    else:
        mode = "unclassified"
    audit.add("INFO", "repository-mode", f"Repository mode: {mode}")

    if mode == "artifact-only":
        module_comments = len(re.findall(r"(?m)^//\s+src/[^\n]+", main_path.read_text(encoding="utf-8", errors="replace")))
        if module_comments:
            audit.add(
                "INFO",
                "bundle-boundaries",
                f"Bundled main.js retains {module_comments} source-module comments",
                main_path,
            )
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
    if not isinstance(package, dict):
        audit.add("ERROR", "package-shape", "package.json must contain an object", path)
        return
    scripts = package.get("scripts", {})
    if not isinstance(scripts, dict):
        audit.add("ERROR", "package-scripts", "package.json scripts must be an object", path)
    elif mode in {"source", "mixed source-and-artifact"}:
        if "build" not in scripts:
            audit.add(
                "WARN",
                "missing-build-script",
                "Source project has no production build script",
                path,
            )
        if "lint" not in scripts:
            audit.add(
                "WARN",
                "missing-lint-script",
                "Source project has no lint script",
                path,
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
    if mode in {"source", "mixed source-and-artifact"} and "obsidian" not in dependencies:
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
    if mode in {"source", "mixed source-and-artifact"} and not lockfiles:
        audit.add("WARN", "missing-lockfile", "Source project has no recognized package-manager lockfile")
    if len(lockfiles) > 1:
        audit.add("WARN", "multiple-lockfiles", f"Multiple package-manager lockfiles found: {', '.join(lockfiles)}")


def validate_source_tooling(audit: Audit, mode: str) -> None:
    if mode not in {"source", "mixed source-and-artifact"}:
        return

    tsconfig_path = audit.root / "tsconfig.json"
    tsconfig = read_json(audit, tsconfig_path)
    if tsconfig is None:
        audit.add(
            "WARN",
            "missing-tsconfig",
            "Source project has no tsconfig.json",
            tsconfig_path,
        )
    elif isinstance(tsconfig, dict):
        compiler_options = tsconfig.get("compilerOptions")
        if not isinstance(compiler_options, dict) or compiler_options.get("strict") is not True:
            audit.add(
                "WARN",
                "typescript-strict",
                "Enable TypeScript strict mode or document why this project cannot",
                tsconfig_path,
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


def validate_project_files(audit: Audit) -> None:
    if not any((audit.root / name).is_file() for name in ("README.md", "README")):
        audit.add(
            "WARN",
            "missing-readme",
            "Initial Community submission requires a repository-root README",
            audit.root / "README.md",
        )
    if not any(
        (audit.root / name).is_file()
        for name in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING")
    ):
        audit.add(
            "WARN",
            "missing-license",
            "Community plugins must include a recognizable license file",
            audit.root / "LICENSE",
        )


def validate_source_entrypoint(audit: Audit, mode: str) -> None:
    if mode not in {"source", "mixed source-and-artifact"}:
        return
    candidates = [audit.root / "src" / "main.ts", audit.root / "main.ts"]
    entrypoint = next((path for path in candidates if path.is_file()), None)
    if entrypoint is None:
        audit.add(
            "WARN",
            "source-entrypoint",
            "Could not find src/main.ts or main.ts; confirm the bundler entry point exports the plugin",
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
        if mode == "artifact-only":
            audit.add("ERROR", "missing-main", "Artifact-only plugin is missing main.js", path)
        elif mode == "source":
            audit.add(
                "INFO",
                "bundle-missing",
                "main.js is not built yet; create and verify it before live testing or release",
                path,
            )
        return
    text = path.read_text(encoding="utf-8", errors="replace")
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
    result = subprocess.run(
        [node, "--check", str(path)],
        cwd=audit.root,
        capture_output=True,
        text=True,
        check=False,
    )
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
            "Use FileManager.trashFile instead of Vault.delete",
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
                r"(?:from\s*|require\s*\()\s*[\"'](?:node:)?(?:fs|path|electron|os|child_process|crypto|http|https|stream|zlib)[\"']"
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

    runtime_files = [
        path
        for path in code_files
        if not (
            mode in {"source", "mixed source-and-artifact"}
            and path == audit.root / "main.js"
        )
    ]

    for path in runtime_files:
        text = path.read_text(encoding="utf-8", errors="replace")
        for level, code, message, pattern, enabled in checks:
            if not enabled:
                continue
            match = pattern.search(text)
            if match is not None:
                audit.add(level, code, message, path, line_number(text, match.start()))

    source_text = "\n".join(
        path.read_text(encoding="utf-8", errors="replace") for path in runtime_files
    )
    if (
        mode in {"source", "mixed source-and-artifact"}
        and re.search(r"\bextends\s+(?:\w+\.)?Plugin\b", source_text) is None
    ):
        audit.add(
            "WARN",
            "plugin-class",
            "Could not find a plugin class extending Obsidian Plugin; confirm the default entry export is loadable",
        )

    placeholder = re.search(
        r"\b(?:MyPlugin|MyPluginSettings|SamplePlugin|SampleSettingTab)\b",
        source_text,
    )
    if placeholder is not None:
        audit.add(
            "WARN",
            "sample-placeholder",
            "Remove or rename sample-plugin placeholder classes before submission",
        )

    minimum = semver_tuple(manifest.get("minAppVersion")) if manifest is not None else None
    if (
        minimum is not None
        and minimum < (1, 13, 0)
        and "getSettingDefinitions" in source_text
        and re.search(r"\bdisplay\s*\(", source_text) is None
    ):
        audit.add(
            "WARN",
            "declarative-settings-compatibility",
            "getSettingDefinitions requires Obsidian 1.13.0+; add an imperative display fallback or raise minAppVersion",
        )

    plugin_id = manifest.get("id") if manifest is not None else None
    if isinstance(plugin_id, str):
        duplicated_id = re.search(
            rf"\baddCommand\s*\(\s*\{{[\s\S]{{0,1200}}?\bid\s*:\s*[\"']{re.escape(plugin_id)}(?:-|[\"'])",
            source_text,
        )
        if duplicated_id is not None:
            audit.add(
                "WARN",
                "command-id-prefix",
                "A command-like id repeats the plugin id; Obsidian prefixes command ids automatically",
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
    manifest = validate_manifest(audit, read_json(audit, root / "manifest.json", required=True))
    validate_versions(audit, manifest)
    code_files = list(iter_code_files(root))
    mode = classify_repository(audit, code_files)
    validate_package(audit, mode, manifest)
    validate_source_tooling(audit, mode)
    validate_project_files(audit)
    validate_source_entrypoint(audit, mode)
    validate_bundle(audit, mode)
    scan_code(audit, manifest, code_files, mode)
    return report(audit, mode, args.json)


if __name__ == "__main__":
    raise SystemExit(main())
