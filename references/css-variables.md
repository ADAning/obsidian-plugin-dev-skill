# CSS variables for Obsidian plugins

Use this index for styling a plugin surface. Confirm availability for the supported app versions. Keep custom selectors under a plugin-owned root and use semantic variables before generic palette colors. Allow user themes to provide the values.

| Need | Official reference |
| --- | --- |
| Appearance | [Typography](https://docs.obsidian.md/css/typography) · [Spacing](https://docs.obsidian.md/css/spacing) · [Colors](https://docs.obsidian.md/css/colors) · [Radiuses](https://docs.obsidian.md/css/radiuses) · [Icons](https://docs.obsidian.md/css/icons) · [Borders](https://docs.obsidian.md/css/borders) · [Layers](https://docs.obsidian.md/css/layers) |
| Controls and navigation | [Text input](https://docs.obsidian.md/css/text-input) · [Button](https://docs.obsidian.md/css/button) · [Toggle](https://docs.obsidian.md/css/toggle) · [Checkbox](https://docs.obsidian.md/css/checkbox) · [Modal](https://docs.obsidian.md/css/modal) · [Navigation](https://docs.obsidian.md/css/navigation) |
| Tables and split panes | [Table](https://docs.obsidian.md/css/table) · [Divider](https://docs.obsidian.md/css/divider) |

## Scoped style example

A global rule such as `button { color: #111; }` leaks into other plugins and can make controls unreadable in dark themes. Keep native button styles and scope the surrounding layout.

```css
.marker-shelf .marker-shelf-row {
  display: flex;
  align-items: center;
  gap: var(--size-4-2);
  padding-block: var(--size-4-1);
  padding-inline: var(--size-4-2);
  color: var(--text-normal);
  border-block-end: var(--border-width) solid var(--background-modifier-border);
}

.marker-shelf .marker-shelf-hint {
  margin-inline-start: auto;
  color: var(--text-muted);
  overflow-wrap: anywhere;
}
```

Check narrow panes, zoom, both text directions, community themes and [focus visibility](accessibility.md). Use a specific token from the groups below in `var()`.

## Surface

```text
--background-primary
--background-primary-alt
--background-secondary
--background-secondary-alt
--background-modifier-hover
--background-modifier-active-hover
--background-modifier-border
--background-modifier-border-hover
--background-modifier-border-focus
--background-modifier-form-field
--background-modifier-error
--background-modifier-error-hover
--background-modifier-success
--background-modifier-message
```

## Text

```text
--text-normal
--text-muted
--text-faint
--text-accent
--text-accent-hover
--text-on-accent
--text-on-accent-inverted
--text-success
--text-warning
--text-error
--text-selection
--text-highlight-bg
--caret-color
```

## Interaction

```text
--interactive-normal
--interactive-hover
--interactive-accent
--interactive-accent-hover
```

The official reference marks `--interactive-accent-hsl` as deprecated. Prefer the non-HSL token and modern color functions when a derived color is required.

## Semantic colors

```text
--color-red
--color-orange
--color-yellow
--color-green
--color-cyan
--color-blue
--color-purple
--color-pink
```

## Accent controls

```text
--accent-h
--accent-s
--accent-l
--color-accent
--color-accent-1
--color-accent-2
```

Leave these accent values under the theme's control. Prefer the semantic accent variables over manually combining HSL channels. Do not hardcode light/dark accent values or redefine the user's accent.

## Typography

```text
--font-interface-theme
--font-text-theme
--font-monospace-theme
--font-text-size
--font-ui-smaller
--font-ui-small
--font-ui-medium
--font-ui-large
--line-height-normal
--line-height-tight
--font-weight
--font-smallest
--font-smaller
--font-small
--font-normal
--font-medium
--font-semibold
--font-bold
--font-extrabold
--heading-spacing
--p-spacing
```

Use fixed `--font-ui-*` tokens for plugin chrome and relative `--font-*` tokens for editor-like content. Use the documented weight helpers instead of inventing numeric font variables. Avoid setting a plugin-wide font family or size that defeats the user's Appearance settings.

## Geometry and spacing

```text
--border-width
--radius-s
--radius-m
--radius-l
--radius-xl
--size-4-1
--size-4-2
--size-4-3
--size-4-4
--size-4-5
--size-4-6
--size-4-8
--size-4-9
--size-4-12
--size-4-16
--size-4-18
```

Use the 4-pixel grid for normal layout. The documented `--size-2-1`, `--size-2-2`, and `--size-2-3` tokens are available for fine adjustments, but should be used sparingly.

## Stacking and overlays

```text
--layer-cover
--layer-sidedock
--layer-status-bar
--layer-popover
--layer-slides
--layer-modal
--layer-notice
--layer-menu
--layer-tooltip
--layer-dragged-item
```

Match the layer to its semantic role. Keep the global stacking order intact.

## Icons

```text
--icon-size
--icon-stroke
--icon-color
--icon-color-hover
--icon-color-active
--icon-color-focused
--icon-opacity
--icon-opacity-hover
--icon-opacity-active
--clickable-icon-radius
--icon-xs
--icon-s
--icon-m
--icon-l
--icon-xl
```

Prefer `setIcon()` and Lucide icons. Use these tokens when a plugin-owned icon wrapper needs to align with Obsidian's icon sizing, stroke, or interaction states.

## Native component tokens

Use component tokens only for the matching native surface. Use semantic colors and spacing for general styling.

```text
--button-radius
--input-height
--input-radius
--input-font-weight
--input-border-width
--toggle-border-width
--toggle-width
--toggle-radius
--modal-background
--modal-border-width
--modal-border-color
--modal-radius
--nav-item-size
--nav-item-color
--nav-item-color-hover
--nav-item-color-selected
--nav-item-background-hover
--nav-item-background-selected
--nav-item-padding
```

The component pages define additional specialized tokens. Add one here only when a plugin repeatedly styles that native component and the token is documented for the target `minAppVersion`.

## Tables and editor-rendered content

Use these when a plugin renders a table or intentionally matches Obsidian's editor table surface. Dataview's public stylesheet, for example, uses `--table-row-background-hover` together with Obsidian's background, text-selection, and navigation tokens.

```text
--table-background
--table-border-width
--table-border-color
--table-header-background
--table-header-background-hover
--table-header-border-width
--table-header-border-color
--table-header-color
--table-line-height
--table-text-size
--table-text-color
--table-row-background-hover
--table-row-alt-background
--table-row-alt-background-hover
--table-selection
--table-selection-border-color
--table-selection-border-width
--table-selection-border-radius
```

Scope these tokens to a plugin-owned table root or a matching editor-rendered surface.

## Checkboxes and task surfaces

These tokens are useful for task views, checklist renderers, and controls that intentionally match Obsidian's native checkbox appearance.

```text
--checkbox-size
--checkbox-radius
--checkbox-marker-color
--checkbox-color
--checkbox-color-hover
--checkbox-border-color
--checkbox-border-color-hover
--checklist-done-decoration
--checklist-done-color
```

## Dividers

```text
--divider-color
--divider-color-hover
--divider-width
--divider-width-hover
--divider-vertical-height
```

Use divider tokens for separators and resize affordances. Retain hover state and orientation.
