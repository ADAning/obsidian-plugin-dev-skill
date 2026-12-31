# Project setup and build

Use this reference when creating, restructuring, or auditing a source project. Start with the [official sample](https://github.com/obsidianmd/obsidian-sample-plugin) for new work and preserve the conventions of existing projects.

## Contents

- [Classify the repository](#classify-the-repository)
- [Create from the official sample](#create-from-the-official-sample)
- [Organize source modules](#organize-source-modules)
- [Preserve the build contract](#preserve-the-build-contract)
- [Keep compatibility explicit](#keep-compatibility-explicit)
- [Configure an optional UI framework](#configure-an-optional-ui-framework)

## Classify the repository

Distinguish source from generated output by inspecting the files and build scripts.

| Mode | Typical evidence | Editing rule |
| --- | --- | --- |
| Source | TypeScript/JavaScript modules, package scripts, bundler config | Edit source and build `main.js` |
| Artifact-only | Root `main.js`, `manifest.json`, optional `styles.css`, no reproducible source toolchain | Patch the bundle narrowly |
| Mixed | Source plus built output | Follow `.gitignore`, release workflow, and contributor docs |

Check whether `main.js` is tracked, ignored, or generated only for GitHub releases. The official sample ignores `main.js`, maps, `node_modules`, and development `data.json`, then creates release assets in CI. Do not impose that policy on an intentional artifact distribution repository.

## Create from the official sample

Start a new plugin in an empty directory or preview proposed changes first. Preserve existing files, including `.gitignore`.

1. Fetch or use GitHub's template flow from the current official sample.
2. Rename placeholder classes, settings, commands, strings, and package metadata immediately.
3. Set `manifest.id` before installing into the development vault. Make the plugin folder match it.
4. Remove every sample ribbon action, command, modal, status item, interval, and setting that the product does not need.
5. Prepare root `manifest.json`, any required historical `versions.json` mapping, generated `main.js` and optional `styles.css`. Check the [release assets](release-and-submission.md#build-and-verify-release-assets) separately.
6. Keep the package manager's lockfile with the source.

Check the current template for toolchain changes before copying configuration.

## Organize source modules

- Keep `main.ts` as a composition root. Move views, settings, storage, providers, parsing, and domain logic into focused modules.
- Keep pure parsing, formatting, date, migration, and validation logic free of Obsidian globals so it can be unit-tested.
- Inject `App`, repositories, clocks, and network providers rather than importing global state.
- Preserve an artifact-only repository's module comments and readable boundaries. Locate registrations and symbols with targeted search, then inspect only the surrounding module blocks.
- Do not introduce a parallel source tree that cannot reproduce an existing artifact bundle.

## Preserve the build contract

Check the following properties of a sample-based project.

- `src/main.ts` is the bundle entry point and default-exports the plugin class.
- Development watch and production builds share one bundler configuration.
- The production command type-checks before bundling.
- `main.js` is a CommonJS bundle at the repository root.
- `obsidian`, Electron, CodeMirror/Lezer packages, and Node built-ins remain external.
- Development builds include diagnostics or source maps. Production builds disable maps and enable minification/tree shaking.
- TypeScript uses strict checking, a modern ECMAScript target, isolated modules, consistent casing, and additional fallthrough/return/index checks.
- Audit [ESLint scope](eslint-and-code-quality.md) against the installed plugin version. The sample's configuration can differ from a newer preset.
- The version script synchronizes `package.json`, `manifest.json`, and `versions.json` according to repository policy.

Inspect the actual scripts before running them. The official npm template supports this sequence.

```bash
npm install
npm run lint
npm run build
```

Run `npm run dev` separately for watch mode. Use `npm ci` in CI when the lockfile and repository support it. Run the production command and inspect the emitted artifact even when the watch build succeeds.

After a bundler change, check each property in the production output.

- The entry point is correct.
- The output remains root `main.js` in CommonJS format.
- Obsidian-provided packages are not bundled.
- Production maps and development-only endpoints are absent.
- `styles.css` remains optional and is included only when used.
- The built plugin loads without a Node resolution error inside Obsidian.

## Keep compatibility explicit

Check compatibility across four sources of evidence.

- `manifest.minAppVersion` declares the minimum app version for the current release.
- `versions.json` lets older app versions resolve a compatible historical release.
- Installed `obsidian` declarations determine what compiles locally.
- Runtime guards such as `requireApiVersion()` protect optional newer paths but do not automatically make an otherwise incompatible plugin safe.

Compile success against current `obsidian` types does not prove compatibility with an older `minAppVersion`. For every newer API, determine its introduction version and prefer an older implementation or a guard for a truly optional feature. Explain the impact on existing users before raising the minimum.

Restart Obsidian after changing `manifest.json`. A plugin reload is sufficient for ordinary source changes but may not refresh manifest metadata.

## Configure an optional UI framework

Use vanilla DOM helpers and Obsidian components unless complex state or reusable components justify a framework dependency.

- Configure React JSX or the Svelte esbuild integration in the established toolchain.
- Include framework type checking in the normal build. For Svelte, include `svelte-check`.
- Verify framework dependencies are intentionally bundled and do not disturb Obsidian-provided externals.
- Follow the current official React or Svelte guide for exact dependency and compiler configuration instead of reproducing old snippets.
