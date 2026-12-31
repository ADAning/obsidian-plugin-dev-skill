---
name: obsidian-plugin-dev-skill
description: Build, debug, review, test, and release Obsidian community plugins. Use for plugin source or installed main.js bundles, Obsidian API compatibility, settings migrations, editor extensions, UI, build issues, and Community directory reviews. Ordinary note and vault management belongs to the relevant Obsidian tools.
---

# Obsidian plugin development

Work from the requested change, the repository's conventions and the oldest supported Obsidian version. Preserve existing installs and user data. For diagnosis or review, report evidence and suggested fixes without editing unless asked.

## Establish the baseline

1. Read applicable `AGENTS.md` files and inspect the initial working tree. Locate the plugin root, manifest, lockfile, scripts, source, workflows and shipped files. For an empty project, start with [project setup](references/project-setup-and-build.md) and audit once a manifest exists.
2. Confirm the layout. For source projects, edit source and rebuild. For mixed repositories, follow the project's policy on tracked output. For an installed bundle with no source toolchain, locate module comments, registrations and symbols, patch narrowly and preserve CommonJS. Avoid large formatting changes or adding a parallel build system.
3. Compare `manifest.minAppVersion`, `versions.json`, installed `obsidian` declarations and actual API use. Keep older paths usable. Explain the compatibility cost before changing a minimum version.
4. For a plugin change or audit, resolve the script relative to this skill and run it before and after the change. Choose one invocation for the task.

```bash
python3 "<skill-dir>/scripts/audit_plugin.py" "<plugin-root>" --json
python3 "<skill-dir>/scripts/audit_plugin.py" "<plugin-root>" --published-id "<id-from-existing-release>"
python3 "<skill-dir>/scripts/audit_plugin.py" "<plugin-root>" --submission
```

Use the default for routine work or unknown publication history. Supply an independently verified ID when maintaining a published plugin. Reserve `--submission` for a first Community listing. Preserve published IDs, command bindings and view types even when current naming guidance differs.

## Choose references by task

| Task | Read when relevant |
| --- | --- |
| Create a plugin, inspect a build or change tooling | [Project setup and build](references/project-setup-and-build.md) |
| Manage resources, write notes, handle secrets or support mobile | [Runtime engineering](references/runtime-engineering.md) |
| Change settings UI, storage or migration logic | [Settings and migration](references/settings-and-migration.md) |
| Add commands, views, modals, menus or framework UI | [UI patterns](references/ui-patterns.md) |
| Style a plugin or verify keyboard, pop-out and touch behavior | [CSS variables](references/css-variables.md) and [accessibility](references/accessibility.md) |
| Work on selections, paste, drop, Markdown rendering or CodeMirror | [Editor integration](references/editor-integration.md) |
| Configure lint, investigate a rule or audit source coverage | [ESLint and code quality](references/eslint-and-code-quality.md) |
| Reproduce a bug, reload a build or verify behavior | [Testing and debugging](references/testing-and-debugging.md) |
| Prepare a release or interpret review findings | [Release and submission](references/release-and-submission.md) and [Community scanner](references/community-scanner.md) |

## Preserve plugin behavior

- Use the supplied `App`, public APIs and lifecycle owners. Register resources with the shortest appropriate owner. Defer workspace-dependent startup to `onLayoutReady()` and invalidate in-flight work on unload.
- Use `Editor` for the active buffer, synchronous `Vault.process()` for background transforms and `FileManager.processFrontMatter()` for properties. After async preparation, compare current content inside the write and surface conflicts. Resolve normalized paths and narrow file types before use.
- Trace the complete persisted object before introducing automatic settings saves. Preserve unrelated data on upgrade and retry. Store only secret identifiers in settings.
- Disclose network use and transmitted fields. Prefer `requestUrl()`. Keep secrets and private notes out of logs. Follow Community policies on telemetry, remote execution and self-updates.
- Keep mobile entry points free of desktop-only imports. Check platform, fallback behavior, installed typings and minimum versions before choosing an API.

## Verify the change

- Compare audit results with the baseline. A text match is a review lead. Inspect the actual code before acting. Resolve new errors and explain existing issues or unverified checks.
- For source changes, inspect and run the relevant project scripts, including type checking, lint, tests, formatting checks and the production build. Check the emitted bundle and run `git diff --check` when applicable. For bundle-only work verify JSON and `node --check main.js` and state that source checks are unavailable.
- Exercise affected behavior with the actual artifacts in a disposable development vault. Test reload, disable, re-enable, cleanup and relevant failure paths. Restart after manifest changes. Check mobile-critical paths on a device when available.
- Report what ran, what changed and what remains untested. Tag, upload, publish or submit only when authorized.
