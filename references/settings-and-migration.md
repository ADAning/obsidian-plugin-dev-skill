# Settings and migration

Use this guide before changing a settings tab, loading older data, or replacing a custom save path. Check the project's installed declarations and the user's oldest supported Obsidian version.

## Choose the rendering path

| Minimum app version and need | Implementation | Verify |
| --- | --- | --- |
| 1.13.0 or later | Prefer `getSettingDefinitions()`. Remove a redundant legacy `display()` once definitions return the complete UI. | Search for a setting by name, edit it and reload. |
| Below 1.13.0 with searchable settings on newer apps | Keep `display()` and provide definitions on the same tab. Share validation, defaults and persistence. | Open and edit settings on both sides of the version boundary. |
| Below 1.13.0 with an existing imperative UI | Keep `display()` until a migration is justified. | Clear the container before rebuilding and check repeated visits for duplicate handlers. |

A nonempty set of definitions takes over rendering on 1.13+. Older versions still need a working `display()` on **each** tab. A same-named method in a different class cannot supply the fallback. Check availability of individual controls and properties even when the base API exists.

## Trace a full round trip before changing controls

1. Find every `loadData()`, `saveData()`, custom store, external settings callback and settings writer. Compare the object on disk with the object exposed as `plugin.settings`.
2. Treat a fresh install separately from malformed data. Narrow unknown values, apply nested defaults deliberately and normalize ranges, paths and enums. Keep unknown fields that belong to newer versions. Avoid overwriting unreadable or unsupported state with defaults.
3. Migrate a copy. Validate it, save only intentional changes, and make retry safe. A failed save must leave recovery possible. Keep the schema version consistent with the data written. Serialize overlapping writes and handle external changes before writing stale state.
4. Move credentials through the [secret storage workflow](runtime-engineering.md#networking-secrets-and-privacy). Verify the secret is readable before dropping the last usable copy. Persist only a secret identifier.

## Preserve sibling data

A built-in `control` binds its key to `plugin.settings` by default and automatically persists changes. This works when the object matches the complete stored shape. A custom `render` callback owns its own writes.

Consider this **fictional old file**.

```json
{
  "schema": 2,
  "settings": { "enabled": true, "density": "compact" },
  "bookmarks": ["Draft.md"],
  "futureField": 7
}
```

**Risky change** — assign only the nested object to `plugin.settings` and allow a default control to save it. A write of just `{ enabled, density }` loses the other fields. Overriding a helper called `saveSettings()` alone does not redirect the automatic save.

**Safer change** — retain the original object and route every bound key through the plugin's existing persistence layer. The following 1.13+ example expects validated state. The existing writer should serialize changes, await the save, and report failures without exposing private data.

```ts
import { App, Plugin, PluginSettingTab, type SettingDefinitionItem } from "obsidian";

type ShelfData = {
  settings: { enabled: boolean } & Record<string, unknown>;
} & Record<string, unknown>;

export function withEnabled(data: ShelfData, enabled: boolean): ShelfData {
  return { ...data, settings: { ...data.settings, enabled } };
}

type ShelfPlugin = Plugin & {
  data: ShelfData;
  updateData(change: (latest: ShelfData) => ShelfData): Promise<void>;
};

export class ShelfTab extends PluginSettingTab {
  constructor(app: App, private readonly owner: ShelfPlugin) {
    super(app, owner);
  }

  getSettingDefinitions(): SettingDefinitionItem[] {
    return [{ name: "Show bookmarks", control: { type: "toggle", key: "enabled" } }];
  }

  getControlValue(key: string): unknown {
    if (key !== "enabled") throw new Error("Unknown setting");
    return this.owner.data.settings.enabled;
  }

  async setControlValue(key: string, value: unknown): Promise<void> {
    if (key !== "enabled" || typeof value !== "boolean") {
      throw new Error("Invalid bookmark setting");
    }
    await this.owner.updateData(latest => withEnabled(latest, value));
  }
}
```

Here `updateData` is a plugin-owned operation. It applies the transform to the latest state, saves the **whole** result via `saveData`, and updates in-memory state on success. Overriding `setControlValue` replaces automatic persistence. Returning the promise lets Obsidian wait for completion. For dual support, call the same operation from the legacy toggle handler. Add explicit mappings for additional keys.

## Keep updates small

| Change | Action |
| --- | --- |
| Default control changed | Obsidian re-evaluates `visible` and `disabled` automatically. |
| Custom control changed only predicates | Save explicitly, then call `refreshDomState()` on a supported tab. |
| Definitions were added, removed or reordered | Call `update()` to rebuild definitions and refresh search. Debounce repeated external updates. |
| Legacy UI needs rebuilding below 1.13 | Use its imperative rendering path. Guard calls to newer methods. |

Keep definitions deterministic and cheap for indexing. Give sibling pages unique names. Use current list indexes or stable row identities for actions after reordering. Validate loaded data separately from UI `validate` callbacks. Clean up resources created by `render` when the row disappears.

## Regression checks

- Load the old fixture, flip one switch, reload and compare the whole saved object. Only `settings.enabled` should change. Repeat the migration and confirm bookmarks were neither lost nor duplicated.
- Trigger two fast changes and an unrelated bookmark edit. Check final values, failed-save recovery and external changes. Use throwaway data.
- Exercise invalid input, missing fields, conditional visibility, keyboard focus, list reordering, settings search and back navigation. Verify the legacy tab separately when supported.

See [Settings](https://docs.obsidian.md/plugins/ui/settings), [Migrate to declarative settings](https://docs.obsidian.md/plugins/guides/migrate-declarative-settings) and the [ESLint checks](eslint-and-code-quality.md).
