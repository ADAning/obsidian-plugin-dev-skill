# Accessible plugin interfaces

Use this when an interaction changes, especially custom controls, modal dialogs, toolbars and keyboard shortcuts. Preserve Obsidian’s native semantics and test with the target theme and device.

## Controls that work without a mouse

A clickable `div` with only a hover tooltip has no built-in key handling, role or accessible name. Use a native button for actions. Use a link for navigation. For an icon-only button, give it a localized action name independent of the icon and tooltip.

```ts
import { setIcon, setTooltip } from "obsidian";

export function addRefreshButton(parent: HTMLElement, label: string, refresh: () => void) {
  const button = parent.createEl("button", {
    cls: "marker-shelf-refresh",
    attr: { type: "button", "aria-label": label },
  });
  setIcon(button, "refresh-cw");
  setTooltip(button, label);
  button.addEventListener("click", refresh);
  return button;
}
```

Here the listener lives on the new button and disappears with it when all references are released. Avoid duplicate registration on re-render. Use the [owning component](ui-patterns.md#views-and-workspace) for a long-lived document or window listener. Avoid a second key handler that duplicates native Enter or Space activation.

- Make the accessible name match visible text when present. Pair labels, descriptions and error text with their actual inputs. Keep toggle states synchronized with `aria-pressed` on toggle buttons or the native checkbox value.
- Keep DOM order aligned with reading order. Avoid positive `tabindex`. Use native disabled states and preserve the ability to discover why an action is unavailable.
- Keep focus visible through theme changes. Never remove an outline without an equivalent focus indicator. For example, place the button above inside a plugin-owned `.marker-shelf` container.

```css
.marker-shelf .marker-shelf-refresh:focus-visible {
  outline: 2px solid var(--interactive-accent);
  outline-offset: 2px;
}
```

## Modals and changing content

- Preserve the launcher before opening. Give the dialog a clear title and move focus inside. For destructive choices, put initial focus on the safe action. Check that Tab and Shift+Tab stay inside and Escape cancels without writing.
- On close, verify focus returns to the original launcher in the correct window. If it was removed, move to a sensible surviving control. Avoid adding a second focus trap on top of native behavior.
- Prefer in-place updates when a field changes. After removing a list row, focus the next row, previous row or add button. Confirm filtering and reordering keep the selected item understandable.
- Place a persistent `role="status"` node before updating it with a meaningful result. Avoid announcing every keystroke or transient percentage. Pair visible errors with the relevant field and give a recovery action.

## Acceptance checks

| Exercise | Expected result |
| --- | --- |
| Use only the keyboard from launch through close | Every action is reachable, visibly focused and fires once. No focus trap outside a modal. |
| Inspect names, roles, values and state with a screen reader | Icon actions make sense without sight. Status and errors are announced once. |
| Open a pop-out, move focus, then unload the plugin | Original window listeners and classes disappear. No actions fire after unload. |
| Test narrow panes, large text, zoom, long labels, RTL and mixed-direction content | Actions remain visible. Logical spacing and directional icons match reading direction. |
| Switch light, dark and community themes, then enable reduced motion | Text and focus are distinguishable. Color or movement alone never conveys state. |
| Try touch and an on-screen keyboard on a device | Targets are well separated and the focused control remains visible. Aim for generous hit areas such as 44 × 44 CSS pixels where practical. |

Use [semantic CSS variables](css-variables.md) and follow the [WAI-ARIA modal dialog pattern](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/). Record any device or assistive technology checks that could not be performed.
