# ESLint and code quality

Use this guide for source projects. The read-only Python audit checks repository structure, version mappings, visible risks and bundle syntax. It does not load an ESLint configuration or execute project scripts. A successful audit leaves type-aware checks, the production build and live verification outstanding.

## Establish what actually runs

1. Check the lockfile, package scripts, workspaces, config files and installed versions. Run commands from the directory containing the plugin manifest and the relevant config, accounting for workspace wrappers. Inspect project commands before executing them.
2. Respect the project's toolchain. With npm, a useful inventory is `npm ls --depth=0 eslint eslint-plugin-obsidianmd typescript typescript-eslint obsidian`. The examples below were checked with `eslint-plugin-obsidianmd` 0.6.0 on 2026-12-31. Consult the [0.6.0 configuration guide](https://github.com/obsidianmd/eslint-plugin/blob/a998a5992b7bf9b6f3e0fe1e61a3ad180546f4a5/docs/configuration.md) before upgrading an older setup.
3. Use the project's existing lint command. If it targets only `src`, check which root files are covered separately. For a trusted npm project with local binaries, run the following diagnostics as needed.

```bash
./node_modules/.bin/tsc --showConfig -p tsconfig.json
./node_modules/.bin/eslint --print-config src/main.ts
./node_modules/.bin/eslint --print-config manifest.json
./node_modules/.bin/eslint .
```

Substitute the real source entry and TS project. When a config extends another one, use the local `tsc --showConfig` output to verify effective compiler options and file coverage. For a solution with project references, run it for each relevant project. If the compiler is unavailable, report inherited settings as unverified.

Repeat `--print-config` for `LICENSE` and `package.json` as applicable. Confirm the expected rule is enabled and that the file is included in the actual lint run. An ignored file or undefined configuration leaves a gap. Avoid fetching a different tool version through a runner.

| File | Example enabled rule in the 0.6.0 preset |
| --- | --- |
| Plugin TypeScript source | `obsidianmd/no-unsupported-api` |
| `manifest.json` | `obsidianmd/validate-manifest` |
| `LICENSE` | `obsidianmd/validate-license` |
| `package.json` | `depend/ban-dependencies`. Check version alignment separately. |

## Minimal flat config for a compatible source project

For a new TypeScript setup using 0.6.0, use the official recommended preset and ensure TypeScript can resolve the files. Merge changes with the project's own config. A repository using 0.4.x needs its own compatibility review before adopting this example.

```js
import obsidianmd from "eslint-plugin-obsidianmd";

export default [
  { ignores: ["dist/**", "main.js", "esbuild.config.mjs", "version-bump.mjs"] },
  ...obsidianmd.configs.recommended,
  {
    languageOptions: {
      parserOptions: {
        projectService: { allowDefaultProject: ["eslint.config.*", "build.mjs"] },
        tsconfigRootDir: import.meta.dirname,
      },
    },
  },
];
```

Save as `eslint.config.mjs` on a supported Node release. Exclude root `main.js` only when generated. Keep hand-written JavaScript in scope. The example allows a small root tooling file, `build.mjs`, outside `tsconfig.json`. If it is already in the TypeScript project or absent, remove that entry. Use exact paths for other out-of-project tools. This preset includes TypeScript and security rules. Check for duplicated plugins before stacking other presets.

For a **first submission only**, append this entry to the config array to enable the extra ID checks.

```js
{
  files: ["manifest.json"],
  rules: { "obsidianmd/validate-manifest": ["warn", { checkId: true }] },
}
```

This checks forbidden ID words. Check allowed characters and uniqueness separately. Remove the first-submission override after publication and preserve the registered ID. See [Community scanner](community-scanner.md).

## Diagnose by rule

| Rule or symptom | Risky pattern | Correction and verification |
| --- | --- | --- |
| `no-await-chainable` | `await new Setting(el)` or an async callback returning a UI component | Construct the row synchronously. Its chainable `then` can stall promise resolution. Await the data operation separately and confirm the UI remains responsive. |
| `commands/check-callback-uses-checking` | Performing the action while Obsidian checks availability | Return availability without side effects in check mode. Verify opening the palette makes no changes. See [commands](ui-patterns.md#commands-and-entry-points). |
| `editor-drop-paste` | Handling already consumed input or inserting twice | [Handle only owned events](editor-integration.md#paste-and-drop). Check ordinary paste, custom paste and undo. |
| `settings-tab/require-display` | Only declaring definitions below the 1.13 minimum | Check each tab for a real legacy path. See [settings migration](settings-and-migration.md). |
| `no-unsupported-api` | Compiling with new types while claiming older support | Check the called overload and minimum version. Use a supported alternative or guard an optional feature. Test the oldest supported app. |
| `no-nodejs-modules` | A top-level Node import in a mobile plugin, including `node:fs/promises` | Use a portable API. Check optional desktop paths and [submission requirements](community-scanner.md) separately. |
| `no-plugin-as-component` | Passing a long-lived plugin or inline unowned component to Markdown rendering | Pass the owning view or a managed child. Close and reopen repeatedly and verify cleanup. |
| `validate-manifest` or `validate-license` | Checking only `src` or leaving template metadata | Lint the root and check author, name, description and license attribution. Preserve applicable third-party notices. |

## Resolve coverage gaps

- If type-aware rules cannot find a project, inspect effective `include`, `exclude`, `extends`, project references and the config root. Scope exceptions to specific tooling files. Keep type-aware rules on plugin source.
- [API compatibility checks](https://github.com/obsidianmd/eslint-plugin/blob/master/docs/rules/no-unsupported-api.md) depend on resolvable `obsidian.d.ts` and version annotations. A missing declaration file can silently disable the check. Confirm `minAppVersion` is read from the intended manifest. Type checking alone cannot establish runtime compatibility.
- Compare baseline and final findings by rule, path and line. Review fixes that could alter a public command ID, window ownership or mobile behavior. Document narrowly justified suppressions. Report skipped checks and residual warnings separately from [directory review outcomes](community-scanner.md).

See the [official ESLint plugin](https://github.com/obsidianmd/eslint-plugin) and [plugin guidelines](https://docs.obsidian.md/plugins/releasing/guidelines).
