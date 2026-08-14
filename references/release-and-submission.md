# Release and submission

Perform tagging, uploading, publishing, or Community directory actions only with explicit authorization. Complete local and live production-build validation first.

## Contents

- [Validate metadata](#validate-metadata)
- [Apply Community policies](#apply-community-policies)
- [Synchronize versions](#synchronize-versions)
- [Build release artifacts](#build-release-artifacts)
- [Automate a draft release](#automate-a-draft-release)
- [Complete directory checks](#complete-directory-checks)
- [Submit or update](#submit-or-update)

## Validate metadata

Require these `manifest.json` fields with correct types:

- `id`: unique, lowercase letters and hyphens only; do not contain `obsidian` or end with `plugin`.
- `name`: short, human-facing, and compliant with the current naming rules; avoid Obsidian trademarks, core-feature names, emoji, and unsupported punctuation.
- `version`: exact `x.y.z` semantic version.
- `minAppVersion`: the lowest app version actually supported by every required API and behavior.
- `description`: at most 250 characters, simple action-oriented copy, correct product capitalization, no emoji, and a final period.
- `author` and `isDesktopOnly`.

Use `fundingUrl` only for financial-support links and omit it otherwise. Make the local development folder match `id`; mismatches can also prevent callbacks such as external settings change from working. Restart Obsidian after changing the manifest.

Remove sample classes, commands, UI, settings, timers, and placeholder text before submission. Do not repeat the plugin ID in command IDs.

## Apply Community policies

Community plugins must not:

- obfuscate code to conceal behavior;
- load dynamic advertising, place static ads outside their own UI, or include client-side telemetry;
- install or update themselves or their dependencies;
- load and execute remote code.

Disclose account or payment requirements, network use and purpose, access outside the vault, in-plugin static ads, server-side telemetry with its privacy policy, and closed-source portions. Include a license and honor dependency licenses and attribution requirements.

Set `isDesktopOnly: true` if a required path uses Node.js or Electron. A gated optional desktop enhancement may coexist with mobile support only when the core feature remains usable on mobile.

Read the current official Developer policies and Submission requirements at release time; these are live directory rules, not static project preferences.

## Synchronize versions

Treat `manifest.json` as the current release metadata. Use `versions.json` to preserve a compatible historical release for older app versions when `minAppVersion` changes; it need not map every release. If the current version appears, its value must equal the manifest minimum.

Use the repository's version command when present. The official sample's version lifecycle updates `manifest.json` and `versions.json` from the package version and stages them. Inspect that script rather than manually duplicating its work.

Match the Git tag exactly to `manifest.version`, without a `v` prefix. Do not rewrite or replace an already published tag; increment the version and create a new release.

## Build release artifacts

Produce a minified production CommonJS bundle from source. Keep `obsidian` and other app-provided packages external. Confirm that production output contains no source maps, development endpoints, fixtures, logs, secrets, or private vault data.

Attach exactly the runtime assets users need:

- `main.js`
- `manifest.json`
- `styles.css` only when the plugin uses it

Follow the repository policy on tracking `main.js`. The official sample and self-critique checklist keep it out of source control and publish it only as a release asset, but an artifact-only distribution repository may intentionally track it.

## Automate a draft release

The current official sample release workflow provides a sound pattern:

1. Trigger on an exact pushed version tag.
2. Grant only the permissions needed to write release contents and create attestations.
3. Install from the lockfile and run the production build.
4. Detect optional `styles.css` instead of failing when it is absent.
5. create build-provenance attestation for generated assets;
6. create a **draft** GitHub release named from the exact tag with the required binary attachments;
7. require a human to add notes and publish the draft.

Use current pinned major versions of official GitHub Actions when creating or refreshing a workflow. Do not blindly copy action versions from this reference. Ensure the repository's Actions workflow permissions allow release creation.

## Complete directory checks

- Confirm the production-build and live-verification workflow completed before creating the release.
- Confirm README usage and every required policy disclosure. Include repository-root `README.md`, `LICENSE`, and `manifest.json` for initial submission.
- Ensure the first available scanner script in the order `build`, `build:plugin`, `compile` performs a production build.
- Review the official plugin self-critique checklist. Use the directory's **Review branch** feature when available to preview automated checks before publishing a release.

## Submit or update

For an initial submission:

1. Put the public release repository on GitHub and make source available for review. If source is private, configure it through the directory's supported private-source flow and disclose closed-source portions as required.
2. Commit an accurate manifest to the default branch.
3. Create and publish the matching release with `main.js`, `manifest.json`, and optional `styles.css` as binary attachments.
4. Sign in to the Obsidian Community directory, link the owning GitHub account, and add the plugin through the current directory flow.
5. Address automated review feedback with an incremented version and a new release.

Only the initial release needs directory submission. For an already listed plugin, users receive the GitHub release whose tag matches the manifest version.

Never claim publication until the remote tag, published release, asset list, and directory state are verified. For pre-directory beta testing, use the currently recommended BRAT workflow and label it as unofficial beta distribution.

## Official references

- [Manifest](https://docs.obsidian.md/Reference/Manifest)
- [versions.json](https://docs.obsidian.md/Reference/Versions)
- [Developer policies](https://docs.obsidian.md/Developer+policies)
- [Submission requirements](https://docs.obsidian.md/Community+directory/Submission+requirements+for+plugins)
- [Submit your plugin](https://docs.obsidian.md/Plugins/Releasing/Submit+your+plugin)
- [Release with GitHub Actions](https://docs.obsidian.md/Plugins/Releasing/Release+your+plugin+with+GitHub+Actions)
- [Plugin guidelines](https://docs.obsidian.md/Plugins/Releasing/Plugin+guidelines)
- [Plugin self-critique checklist](https://docs.obsidian.md/oo/plugin)
