# UI patterns

Use this reference for commands, views, settings UI, modals, menus, DOM, styling, accessibility, and framework-mounted interfaces. Confirm APIs and CSS variables against installed declarations, the official reference, and `manifest.minAppVersion`.

## Choose the UI surface

| Need | Preferred surface |
| --- | --- |
| Conditionally expose an action | Command with `checkCallback` or `editorCheckCallback` |
| Show persistent plugin UI | `ItemView` with a stable view type |
| Collect a short interaction | `Modal`, `SuggestModal`, or `FuzzySuggestModal` |
| Add contextual file/editor actions | `Menu` through workspace menu events |
| Configure durable values | `PluginSettingTab` appropriate to the minimum app version |

Avoid a custom view when a command, modal, or menu is sufficient.

## Commands and entry points

- Keep command IDs stable across releases. Obsidian already prefixes them with the plugin ID, so do not repeat that ID.
- Use sentence case for names. Do not include the plugin name when Obsidian already supplies context.
- Avoid default hotkeys. Let users choose conflict-free bindings.
- In a `checkCallback`, perform no side effects while `checking` is true. Repeat the same validity check before executing when it is false.
- Prefer `editorCallback` for operations that require an active Markdown editor.
- Provide a discoverable alternative to a user-hideable ribbon icon.
- Status bar items are desktop-only UI even when the rest of the plugin supports mobile.

**Avoid** performing an action unconditionally in a check callback. Obsidian can call it repeatedly while building the command palette. For example, register this command once in the plugin's `onload()` and confirm that only invoking it shows the notice.

```ts
import { Notice, type Plugin } from "obsidian";

export function registerSelectionCount(plugin: Plugin): void {
  plugin.addCommand({
    id: "count-selection",
    name: "Count selected words",
    editorCheckCallback(checking, editor) {
      const selection = editor.getSelection().trim();
      if (!selection) return false;
      if (!checking) new Notice(`Words: ${selection.split(/\s+/).length}`);
      return true;
    },
  });
}
```

This example counts whitespace-separated words. For unconditional actions use `callback` or `editorCallback`.

## Views and workspace

- Register a stable view type and construct a fresh `ItemView` in the factory. Do not store the constructed view on the plugin.
- Use workspace queries such as `getLeavesOfType()` or documented active-view helpers when access is needed.
- Render in `contentEl` and clean owned UI in `onClose()`. Keep leaves attached during plugin `onunload()` so Obsidian can restore their placement.
- Treat `leaf.view` as potentially deferred on supported app versions. Check the actual view type after awaiting `revealLeaf()`. Reserve `loadIfDeferred()` for version-guarded background work.
- Use `onLayoutReady()` for restored-layout work and startup UI that depends on initialized workspace state.
- For pop-out windows, derive the owning `window` and `document` from the element (`element.win` / `element.doc`) and handle window migration for long-lived views.
- Use `activeWindow` or `activeDocument` only when the intended target is whichever window currently has focus.

When a DOM type check is necessary, use Obsidian's `Node.instanceOf` or `UIEvent.instanceOf` on supported older versions. Once the plugin requires 1.16.0, native `instanceof` works across windows for node and event classes. Other classes such as `File` and `DOMRect` still need care. See the [API changelog](https://github.com/obsidianmd/obsidian-api/blob/master/CHANGELOG.md).

For a long-lived event handler, registering on the currently active document and then removing it from whichever document has focus later can leave a listener behind. Bind to a concrete owner and let its lifecycle handle removal.

```ts
import type { ItemView } from "obsidian";

export function trackFocus(view: ItemView, changed: (el: Element | null) => void): void {
  view.registerDomEvent(view.contentEl, "focusin", () => {
    changed(view.contentEl.ownerDocument.activeElement);
  });
}
```

Bind once per owner. A view-local target travels with its element. For a document-wide effect, cover existing and newly opened windows, release the original document's resources on close or migration, and undo added body classes in every window. Use the same window for setting and clearing timer IDs.

## Settings

Use [settings and migration](settings-and-migration.md) for version selection, complete-state saves and search. Use sentence case and one primary control per row. Omit a redundant top-level heading. Use `Setting#setHeading()` for real sections. Keep descriptions short and avoid repeating the plugin name, “settings” or “options” in headings.

Build `Setting` and `BaseComponent` chains synchronously. Avoid both `await new Setting(el)` and returning the chain from an async function. Their `then` method is for UI chaining and can stall promise resolution.

## Modals, menus, HTML, and icons

- Use `Modal` with `Setting` for small structured interactions and `SuggestModal` or `FuzzySuggestModal` for searchable choices.
- Use `ConfirmationModal` for simple confirmations on 1.13+. Choose a safe initial focus with `setInitialFocus()` and label the destructive action clearly. For files use the [native deletion flow](runtime-engineering.md#vault-data-integrity).
- Build context menus with `Menu` and registered workspace events.
- Construct DOM nodes with `createEl`, `createDiv`, `createSpan` and related helpers. Keep user and vault content out of `innerHTML`, `outerHTML` and `insertAdjacentHTML`. Clear with `empty()`.
- Use `setIcon()` and bundled Lucide icons. Give icon buttons accessible names. Use `Notice` for brief feedback without secrets or private content.

## Styling and frameworks

Prefer native Obsidian controls and semantic HTML. Use documented [CSS variables](css-variables.md) in `styles.css` under the plugin's own classes. Avoid reliance on internal DOM structure, hardcoded appearance from JavaScript and global theme overrides. Test the [accessibility and responsive behavior](accessibility.md) of custom surfaces.

Mount React or Svelte into an element owned by the view or plugin. Pass `App` and services as dependencies. Unmount roots or components when the corresponding owner closes. Do not leave multiple roots after reopening.

See [Views](https://docs.obsidian.md/plugins/ui/views), [HTML elements](https://docs.obsidian.md/plugins/ui/html-elements), [React](https://docs.obsidian.md/plugins/react), [Svelte](https://docs.obsidian.md/plugins/svelte) and [right-to-left text](https://docs.obsidian.md/plugins/ui/rtl).
