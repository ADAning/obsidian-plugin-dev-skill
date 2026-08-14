---
name: obsidian-plugin-dev-skill
description: Build, modify, debug, test, review, and release Obsidian community plugins across TypeScript source projects and artifact-only repositories. Use for manifests, lifecycle, commands, views, settings, Vault or Editor operations, CodeMirror extensions, Secret Storage, network calls, CSS, desktop/mobile compatibility, local Obsidian verification, packaging, or Community Plugins submission.
---

# Obsidian Plugin Development

Develop against the repository's actual structure, installed `obsidian` types, and declared compatibility range. Treat vault contents as user-owned, concurrently editable data. Verify user-visible behavior inside Obsidian whenever a development vault is available.

## Establish repository truth

1. Read every applicable `AGENTS.md` and inspect the initial dirty state.
2. Inspect `manifest.json`, `versions.json`, `package.json`, lockfiles, TypeScript and bundler configuration, source folders, workflows, tests, `main.js`, and `styles.css` as available.
3. Resolve this skill's directory from the loaded `SKILL.md`, then run:

   ```bash
   python3 <skill-dir>/scripts/audit_plugin.py <plugin-root>
   ```

4. Classify the repository:
   - **Source project**: edit source and rebuild generated artifacts.
   - **Artifact-only**: patch `main.js` narrowly; do not invent a toolchain for a focused fix.
   - **Mixed**: follow the repository's documented policy for tracked or release-only bundles.
5. Derive the package manager from the lockfile and the supported Obsidian API from `manifest.minAppVersion`, installed type declarations, and compatibility metadata. Do not copy a current documentation example into an older target without checking availability.

Read [project-setup-and-build.md](references/project-setup-and-build.md) before creating, scaffolding, restructuring, or changing build tooling.

## Select the task route

- **Create**: start from the current official `obsidian-sample-plugin` unless the user supplied another template. Use a disposable development vault and make the local plugin folder match `manifest.id`.
- **Implement or fix**: trace registrations and visible entry points into domain logic and persistence. Change source rather than bundle output when source exists.
- **Diagnose**: reproduce and isolate the cause. Do not implement a fix unless requested.
- **Review**: prioritize data loss, race conditions, lifecycle leaks, private or deprecated API use, mobile failures, compatibility errors, security/policy violations, and missing verification.
- **Release**: read [release-and-submission.md](references/release-and-submission.md). Tagging, publishing, uploading, and submitting require explicit authorization.

## Preserve Obsidian contracts

- Keep `onload()` to settings/state loading and capability registration. Put startup work that needs initialized workspace state in `workspace.onLayoutReady()`.
- Give every resource a lifecycle owner. Prefer `registerEvent`, `registerDomEvent`, `registerInterval`, and child `Component`s; clean up manual resources in the matching `onunload()`, `onClose()`, or child `onunload()`.
- Use `this.app`, not global `app`. Use public APIs and installed typings; do not depend on undocumented DOM structure, internal CSS classes, or private properties without an explicit, isolated compatibility decision.
- Use `Editor` for an active note, synchronous `Vault.process()` for background transforms, and `FileManager.processFrontMatter()` for properties. When async preparation precedes a write, compare the current content inside `Vault.process()` and refuse to overwrite an intervening edit.
- Normalize user-defined vault paths, resolve direct paths without scanning all files, and verify `TFile`, `TFolder`, and `FileSystemAdapter` values with `instanceof`.
- Load settings with complete defaults and explicit, retry-safe migrations. Store credentials through Secret Storage and persist only secret identifiers.
- Disclose network use and transmitted data. Prefer `requestUrl`; never add client-side telemetry, remote code loading, self-installation, or self-update behavior.
- Keep mobile-compatible code free of top-level Node/Electron imports. Use `Platform`; mark the plugin desktop-only when a core path cannot work without desktop APIs.
- Use stable command and view IDs. Do not include the plugin ID in command IDs, provide default hotkeys, keep persistent references to custom views, or detach leaves in `onunload()`.

Read [runtime-engineering.md](references/runtime-engineering.md) before changing lifecycle, persistence, secrets, networking, mobile behavior, or startup work. Read [ui-patterns.md](references/ui-patterns.md) before changing commands, settings UI, views, modals, menus, CSS, accessibility, or framework-mounted UI. Read [editor-integration.md](references/editor-integration.md) before changing active-editor operations, Reading view rendering, or Live Preview behavior.

## Verify in layers

1. Run the audit again and resolve errors; evaluate warnings against the declared target.
2. Inspect package scripts, then run the repository's production build, typecheck, lint, tests, and formatting checks as available.
3. For artifact-only work, at minimum run:

   ```bash
   node --check main.js
   git diff --check
   ```

4. Follow [testing-and-debugging.md](references/testing-and-debugging.md) in a disposable vault: install the built artifacts, restart after manifest changes, otherwise reload, inspect errors, exercise the behavior, and inspect the DOM or capture a screenshot when visual output matters.
5. Test enable, reload, disable, re-enable, and cleanup. Add empty, invalid, missing-file, renamed-file, concurrent-edit, and network-failure cases when relevant.
6. Test narrow layouts and actual mobile behavior for `isDesktopOnly: false`; mobile emulation is an early check, not a substitute for a device.
7. Report commands run, behavior observed, and environment-dependent paths that remain untested.

## Handle artifact-only repositories

- Recover readable module boundaries from bundle comments and symbols. Search for registrations, view types, class names, notices, and source-module comments instead of reading a large bundle sequentially.
- Keep patches local and preserve CommonJS loading. Avoid broad formatting or minification changes.
- Do not claim TypeScript, source-level, or reproducible-build verification when source and build configuration are absent.
- Recommend rebuilding from the original source when available, while still completing a safe focused artifact fix when the artifact is the only repository supplied.

## Use references progressively

- [project-setup-and-build.md](references/project-setup-and-build.md): repository layout, official template, toolchain, artifacts, compatibility.
- [runtime-engineering.md](references/runtime-engineering.md): lifecycle ownership, safe writes, migrations, secrets, networking, mobile, performance.
- [ui-patterns.md](references/ui-patterns.md): commands, settings UI, views, native controls, CSS, RTL, accessibility, framework UI.
- [editor-integration.md](references/editor-integration.md): Editor API, Markdown rendering, CodeMirror extensions.
- [testing-and-debugging.md](references/testing-and-debugging.md): build layers, Obsidian CLI loop, regression matrices.
- [release-and-submission.md](references/release-and-submission.md): manifest rules, policies, release assets, GitHub Actions, Community directory.
