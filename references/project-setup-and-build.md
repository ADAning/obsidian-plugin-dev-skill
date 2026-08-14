# Project setup and build

Use this reference when creating, restructuring, or auditing a source project. Treat the current official [obsidian-sample-plugin](https://github.com/obsidianmd/obsidian-sample-plugin) as a baseline, not as permission to overwrite an established repository's conventions.

## Contents

- [Classify the repository](#classify-the-repository)
- [Create from the official sample](#create-from-the-official-sample)
- [Organize source modules](#organize-source-modules)
- [Preserve the build contract](#preserve-the-build-contract)
- [Keep compatibility explicit](#keep-compatibility-explicit)
- [Configure an optional UI framework](#configure-an-optional-ui-framework)

## Classify the repository

Use evidence rather than filenames alone:

| Mode | Typical evidence | Editing rule |
| --- | --- | --- |
| Source | TypeScript/JavaScript modules, package scripts, bundler config | Edit source; build `main.js` |
| Artifact-only | Root `main.js`, `manifest.json`, optional `styles.css`, no reproducible source toolchain | Patch the bundle narrowly |
| Mixed | Source plus built output | Follow `.gitignore`, release workflow, and contributor docs |

Check whether `main.js` is tracked, ignored, or generated only for GitHub releases. The official sample ignores `main.js`, maps, `node_modules`, and development `data.json`, then creates release assets in CI. Do not impose that policy on an intentional artifact distribution repository.

## Create from the official sample

For a new plugin:

1. Fetch or use GitHub's template flow from the current official sample.
2. Rename placeholder classes, settings, commands, strings, and package metadata immediately.
3. Set `manifest.id` before installing into the development vault; make the plugin folder match it.
4. Remove every sample ribbon action, command, modal, status item, interval, and setting that the product does not need.
5. Keep the root release contract: `manifest.json`, `versions.json`, generated `main.js`, and optional `styles.css`.
6. Commit the selected package manager's lockfile.

Do not copy dependency versions from memory. Use the current sample and then respect the repository's package manager and compatibility requirements.

## Organize source modules

- Keep `main.ts` as a composition root. Move views, settings, storage, providers, parsing, and domain logic into focused modules.
- Keep pure parsing, formatting, date, migration, and validation logic free of Obsidian globals so it can be unit-tested.
- Inject `App`, repositories, clocks, and network providers rather than importing global state.
- Preserve an artifact-only repository's module comments and readable boundaries. Locate registrations and symbols with targeted search, then inspect only the surrounding module blocks.
- Do not introduce a parallel source tree that cannot reproduce an existing artifact bundle.

## Preserve the build contract

The official sample demonstrates these useful invariants:

- `src/main.ts` is the bundle entry point and default-exports the plugin class.
- Development watch and production builds share one bundler configuration.
- The production command type-checks before bundling.
- `main.js` is a CommonJS bundle at the repository root.
- `obsidian`, Electron, CodeMirror/Lezer packages, and Node built-ins remain external.
- Development builds include diagnostics or source maps; production builds disable maps and enable minification/tree shaking.
- TypeScript uses strict checking, a modern ECMAScript target, isolated modules, consistent casing, and additional fallthrough/return/index checks.
- Linting includes the Obsidian-specific ESLint plugin.
- The version script synchronizes `package.json`, `manifest.json`, and `versions.json` according to repository policy.

Inspect the actual scripts before running them. A common official-template sequence is:

```bash
npm install
npm run dev
npm run lint
npm run build
```

Use `npm ci` in CI when the lockfile and repository support it. Never assume a successful watch build is a release build; run the production command and inspect the emitted artifact.

When changing the bundler, verify all of the following:

- the entry point is correct;
- the output remains root `main.js` in CommonJS format;
- Obsidian-provided packages are not bundled;
- production maps and development-only endpoints are absent;
- `styles.css` remains optional and is included only when used;
- the built plugin loads without a Node resolution error inside Obsidian.

## Keep compatibility explicit

Treat these as one compatibility contract:

- `manifest.minAppVersion` declares the minimum app version for the current release;
- `versions.json` lets older app versions resolve a compatible historical release;
- installed `obsidian` declarations determine what compiles locally;
- runtime guards such as `requireApiVersion()` protect optional newer paths but do not automatically make an otherwise incompatible plugin safe.

Compile success against current `obsidian` types does not prove compatibility with an older `minAppVersion`. For every newer API, determine its introduction version and either bump the manifest, provide an older implementation, or guard a truly optional path.

Restart Obsidian after changing `manifest.json`. A plugin reload is sufficient for ordinary source changes but may not refresh manifest metadata.

## Configure an optional UI framework

Use vanilla DOM helpers and Obsidian components unless complex state or reusable components justify a framework dependency.

- Configure React JSX or the Svelte esbuild integration in the established toolchain.
- Include framework type checking in the normal build. For Svelte, include `svelte-check`.
- Verify framework dependencies are intentionally bundled and do not disturb Obsidian-provided externals.
- Follow the current official React or Svelte guide for exact dependency and compiler configuration instead of reproducing old snippets.
