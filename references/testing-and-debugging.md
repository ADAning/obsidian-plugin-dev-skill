# Testing and debugging

Verify in a separate development vault. Never use a primary vault as the first test surface for code that creates, modifies, renames, or deletes notes.

## Contents

- [Select commands from the repository](#select-commands-from-the-repository)
- [Prepare a development vault](#prepare-a-development-vault)
- [Use the Obsidian CLI](#use-the-obsidian-cli)
- [Fall back when live automation is unavailable](#fall-back-when-live-automation-is-unavailable)
- [Build a focused regression matrix](#build-a-focused-regression-matrix)
- [Report evidence](#report-evidence)

## Select commands from the repository

Inspect `package.json` and the lockfile before running commands. Use the established package manager and scripts.

For a trusted source project, verify the affected layers.

1. Install dependencies with the lockfile-compatible command.
2. Run type checking and the production build.
3. Check [lint scope and type information](eslint-and-code-quality.md), run formatting checks and test pure logic.
4. Re-run the same audit mode as the baseline. Run `git diff --check` when working in Git.
5. Inspect `main.js` with `node --check`. Confirm release builds contain no source maps or development endpoints.
6. Install the production artifacts and perform live plugin verification.

The current official sample exposes `dev`, `lint`, and `build`, with `build` type-checking before an esbuild production bundle. Treat those names as a baseline only. Follow the inspected repository scripts and lockfile.

For an artifact-only repository, run `node --check main.js`, JSON parsing, the static audit, and `git diff --check`. State that TypeScript and source-level tests were unavailable.

## Prepare a development vault

Use the development vault's plugin directory.

```text
<dev-vault>/<config-dir>/plugins/<manifest.id>/
```

Copy or link `main.js`, `manifest.json`, and optional `styles.css`. Use the vault's configured directory in instructions and `Vault.configDir` in plugin code.

Use development watch mode for iteration. Before release, run the production build, install those exact artifacts in a clean disposable vault, and repeat the affected checks. Include a fresh install and an upgrade from the previous release when settings or stored data changed.

## Use the Obsidian CLI

Run `obsidian help` first. Use the CLI shipped with the installed Obsidian app and confirm the app is open with CLI support enabled. Substitute the intended test vault and plugin ID on **every** command. A sandbox or a disabled CLI can prevent connection.

For ordinary code changes, attach capture before reloading so initialization errors are visible. Check prior debugger state and avoid disrupting another debugging session. After a manifest change restart Obsidian instead, reconnect and verify the loaded metadata.

```bash
obsidian vault="Development Vault" dev:debug on
obsidian vault="Development Vault" plugin:reload id=marker-shelf
obsidian vault="Development Vault" dev:errors
```

Exercise the changed behavior, then check errors again. For visual changes, scope DOM inspection to a plugin-owned selector and keep screenshots in a private temporary location.

```bash
obsidian vault="Development Vault" dev:errors
obsidian vault="Development Vault" dev:console level=error
obsidian vault="Development Vault" dev:dom selector=".marker-shelf" text
obsidian vault="Development Vault" dev:screenshot
```

For mobile-compatible flows repeat with `obsidian vault="Development Vault" dev:mobile on`. Restore prior state with `dev:mobile off` and `dev:debug off` in that same vault only if you enabled them. Finish release-critical mobile flows on a device. Emulation cannot verify the mobile adapter, OS APIs or software keyboard.

Avoid exposing secrets or private notes through logs, DOM output, screenshots or `eval`. Prefer dedicated CLI commands. Limit any necessary evaluation to scoped inspection of the test vault.

## Fall back when live automation is unavailable

Restart or reload Obsidian, enable the installed plugin, and exercise the same checks manually.

Distinguish manual results from automated ones. If the app is unavailable, report live behavior as untested.

## Build a focused regression matrix

Select rows that intersect the change.

| Area | Minimum checks |
| --- | --- |
| Lifecycle | Enable, reload, disable, re-enable, restart. Verify no duplicate UI, listeners, or timers |
| Commands/ribbon | Command palette, ribbon, repeated invocation, unavailable-state behavior |
| Custom view | First open, restored workspace, close/reopen, split leaf, pop-out if supported |
| Deferred view | Query while deferred, reveal, restored layout, optional background load on supported versions |
| Settings | Fresh defaults, [whole-object migration](settings-and-migration.md#regression-checks), failed save, invalid values, global search |
| Dual settings support | Declarative UI on 1.13+, imperative UI below 1.13, synchronized controls and persistence |
| Vault writes | New file, existing file, renamed/deleted target, concurrent edit, invalid path |
| Editor/Markdown | Selection, cursor, undo, [paste/drop ownership](editor-integration.md#paste-and-drop), Live Preview, Reading view, large viewport |
| Search/index | Empty vault, cache invalidation after change/delete/rename, large result set |
| Network | Missing secret, bad URL, authentication error, timeout, malformed response, retry |
| CSS/UI | [Accessible interactions](accessibility.md#acceptance-checks), themes, zoom, reduced motion, long text, RTL |
| Mobile | Touch, software keyboard, rotation/narrow view, platform-gated paths |
| Privacy | No secrets in `data.json` or logs. No unintended note content in requests |

For destructive paths, create disposable fixture notes, confirm trash behavior, and verify that unrelated files remain unchanged.

## Report evidence

List exact commands and outcomes. Distinguish static validation, automated live checks, and manual checks. Mention warnings accepted with rationale and any path that could not be tested.

See [Obsidian CLI](https://obsidian.md/help/cli) and the [official CLI skill](https://github.com/obsidianmd/obsidian-skills/blob/main/plugins/obsidian/skills/obsidian-cli/SKILL.md).
