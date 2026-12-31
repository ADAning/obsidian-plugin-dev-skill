# Runtime engineering

Use this reference for lifecycle, persistence, networking, platform, and performance decisions. Confirm APIs against the installed `obsidian` declarations and `manifest.minAppVersion`.

## Contents

- [Lifecycle and cleanup](#lifecycle-and-cleanup)
- [Vault data integrity](#vault-data-integrity)
- [Settings persistence and migrations](#settings-persistence-and-migrations)
- [Networking, secrets, and privacy](#networking-secrets-and-privacy)
- [Mobile and platform compatibility](#mobile-and-platform-compatibility)
- [Startup and runtime performance](#startup-and-runtime-performance)
- [Official references](#official-references)

## Lifecycle and cleanup

`Plugin`, `ItemView`, and many other Obsidian abstractions participate in the `Component` lifecycle. Decide who owns each resource and how long it should live. When a resource has a shorter lifetime than the plugin, put it in a child `Component` and attach it with `addChild()`. Removing the child or unloading its parent then runs the child's cleanup.

Choose registration and cleanup methods by owner.

| Resource | Preferred registration or cleanup |
| --- | --- |
| Vault/workspace/metadata event | `this.registerEvent(...)` |
| DOM listener owned by plugin/component | `this.registerDomEvent(...)` |
| Repeating timer | `this.registerInterval(...)` |
| View content | `ItemView.onClose()` and cleanup inside `contentEl` |
| Shorter-lived feature/controller | Child `Component` with `onload()` / `onunload()` |
| Rendered Markdown | Pass the owning view/component to `MarkdownRenderer.render()` |
| Manual window/document listener | Store the exact handler/options and remove it |
| Timeout, observer, cache, in-flight task | Cancel, disconnect, clear, or invalidate explicitly |

Keep constructors cheap. Keep `onload()` to loading durable state and registering capabilities. Defer vault scans, restored-view normalization, migrations that require a ready workspace, and create-event listeners with `workspace.onLayoutReady()`.

Make callbacks safe after unload. Invalidate in-flight work and avoid updating detached elements or stale views after an `await`. Attach each child to a real lifecycle owner even when an API simply asks for a `Component`.

## Vault data integrity

Treat every note as user-owned, concurrently editable data.

- Normalize configured paths with `normalizePath()` and reject empty/root destinations when the operation expects a folder.
- Resolve paths with `getAbstractFileByPath()` and verify `instanceof TFile` or `TFolder` before use. On 1.14.4+, `TExternalFile` also passes a `TFile` check. Verify vault membership before vault-only work.
- Use `cachedRead()` for display and cache-consistent inspection. Prefer `Vault.process()` over a read/modify/write pair for transformations.
- Use `Editor` for the active editing buffer. Use `Vault.process()` for background transformations so Obsidian can serialize the write. Its processor callback must be synchronous.
- Use `FileManager.processFrontMatter()` instead of manually rewriting YAML properties.
- Use `FileManager.promptForDeletion(file)` for the native confirmation and deletion flow. This already performs deletion. Avoid a second trash call. For an already authorized trash operation use `FileManager.trashFile(file)` on 1.6.6+. Check the result and verify removal before discarding associated data. Test cancellation and failure with disposable files.
- Use Vault APIs instead of adapter or filesystem APIs unless the feature truly requires a desktop filesystem.

When asynchronous preparation is unavoidable, read the original, perform the asynchronous work, then enter `Vault.process()`. Inside its synchronous callback, compare the current content with the original and return unchanged content or surface a conflict if they differ. Never silently overwrite an intervening edit. Re-resolve files by path when long-running work may outlive a rename or deletion.

Make repeated operations idempotent where practical. Guard duplicate saves and report generation with an in-flight flag or key. Validate parsed output before committing it.

## Settings persistence and migrations

Use [settings and migration](settings-and-migration.md) for nested defaults, custom storage, old schemas and the 1.13 rendering boundary. Keep large user documents in the vault when appropriate. Reserve `data.json` for configuration and small resumable state. Test updates against a copy of earlier data and confirm unrelated fields survive.

## Networking, secrets, and privacy

- Check the target version before using `SecretComponent` (1.11.1+) and `App.secretStorage` (1.11.4+). Store only the selected identifier in settings. On older targets guard or disable the dependent feature instead of falling back to plaintext.
- Resolve the secret at request time with `this.app.secretStorage.getSecret()` or an injected `App`. Handle missing values without logging them.
- Prefer `requestUrl()` over browser `fetch()` for plugin network calls.
- Apply explicit timeouts or cancellation, validate status and response shape, and present actionable errors without echoing credentials or private note content.
- Disclose providers, transmitted fields, account requirements, telemetry, and external storage behavior in user-facing documentation.
- Do not add client-side telemetry. If server-side telemetry exists, follow current disclosure and privacy-policy requirements.
- Never commit real keys, vault data, screenshots containing private notes, or debug logs containing request bodies.

## Mobile and platform compatibility

For plugins that declare mobile support, check the following paths.

- Avoid top-level imports of `fs`, `path`, `electron`, or other Node-only modules.
- Use `Platform` instead of `process.platform`.
- Dynamically load desktop-only dependencies inside a guarded branch.
- Check `FileSystemAdapter` with `instanceof`. Expect a different adapter on mobile.
- For iOS below 16.4, avoid regex lookbehind, including literals parsed before platform guards. See [mobile development](https://docs.obsidian.md/plugins/mobile).
- Test touch targets, software-keyboard overlap, narrow layouts, file picking, and network errors under mobile emulation and on an actual device for release-critical flows.

Set `isDesktopOnly` to `true` when a core feature depends on desktop APIs. Before submitting a plugin with any Node or Electron usage, check the stricter [directory policy](release-and-submission.md#apply-community-policies).

## Startup and runtime performance

- Avoid network calls, full-vault scans, and expensive parsing in `onload()` and view constructors.
- Wait for layout readiness before startup work and before listeners that would otherwise replay initialization events.
- Reuse metadata cache data, index incrementally, invalidate by path, debounce user-driven searches, and bound caches.
- Build a minified production bundle for release and measure startup time for changes that affect initialization.

## Official references

- [Plugin developer documentation](https://docs.obsidian.md/)
- [Plugin self-critique checklist](https://docs.obsidian.md/oo/plugin)
- [Manage plugin lifecycle](https://docs.obsidian.md/plugins/guides/lifecycle-management)
- [Vault](https://docs.obsidian.md/plugins/vault)
- [Optimize plugin load time](https://docs.obsidian.md/plugins/guides/load-time)
- [Store secrets](https://docs.obsidian.md/plugins/guides/secret-storage)
- [TypeScript API reference](https://github.com/obsidianmd/obsidian-api/blob/master/obsidian.d.ts)
