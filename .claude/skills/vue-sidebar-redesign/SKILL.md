---
name: vue-sidebar-redesign
description: Redesigns a Vue 3 application's UI into a modern SaaS-style interface - replaces a top navigation bar with a vertical left sidebar, applies a consistent spacing/typography scale, and polishes visual details (borders, radii, shadows, states). Use this skill when asked to "redesign", "modernize", "restyle", or "polish" a Vue app's UI, or specifically to move navigation from a top bar into a left sidebar.
---

# Vue 3 → SaaS Sidebar Redesign

Converts a Vue 3 app's layout shell (top nav → left sidebar) and tightens up visual consistency across every view, **without touching business logic, API calls, routing targets, or data flow**. This is a presentation-layer redesign: component names, props, composables, and view content stay intact — only the surrounding layout and CSS change.

## When NOT to use this

If the app already has a left sidebar and the ask is just "make it look nicer," skip the sidebar-migration steps (Step 2–3) and go straight to Step 4 (design tokens) and Step 5 (polish pass).

## Step 0: Audit before touching anything

Find and read, in order:
1. **The root shell component** — usually `src/App.vue` (or equivalent). This holds the current top-nav markup and the app's global `<style>` block (or a global stylesheet it imports).
2. **The router config** — usually `src/main.js`/`src/router/index.js`. This is the authoritative list of routes; the sidebar's nav items must come from here, not be retyped by hand, so paths never drift out of sync.
3. **Every view under `src/views/`** (or wherever routed pages live) — specifically each view's top-level wrapper element and whatever page-header pattern it already uses (e.g. an `.page-header` class with `<h2>`/`<p>`).
4. **Any i18n/locale files** — if nav labels are translated (`t('nav.xxx')`), the sidebar must use the same translation keys, not hardcoded strings.
5. **Existing design tokens** — grep the global styles for the accent color, border color, background color, and font stack already in use. **Reuse these values** — don't invent a new palette unless the user explicitly asked for a rebrand. A redesign that keeps the existing brand color but fixes layout/spacing reads as "polish"; a redesign that also silently changes the brand color reads as "a different app."
6. **Any mandatory subagent-delegation or styling rules in `CLAUDE.md`** (root and per-directory) — e.g. "any `.vue` file creation/edit must go through the `vue-expert` subagent," or documented color/spacing conventions. Follow these; they override this skill's defaults where they conflict.

Do not skip this step. A sidebar bolted on without reusing the existing routes/labels/colors will drift from the rest of the app and need a second pass.

## Step 1: Define the design tokens

Add (or update) a small set of CSS custom properties at the top of the global stylesheet. Pull real values from Step 0 where they exist; these are sane defaults if nothing is already defined:

```css
:root {
  /* Spacing scale — use these everywhere instead of ad-hoc rem/px values */
  --space-1: 0.25rem;  /* 4px  */
  --space-2: 0.5rem;   /* 8px  */
  --space-3: 0.75rem;  /* 12px */
  --space-4: 1rem;     /* 16px */
  --space-5: 1.5rem;   /* 24px */
  --space-6: 2rem;     /* 32px */
  --space-8: 3rem;     /* 48px */

  /* Radii */
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 14px;

  /* Surface palette (replace with the app's existing values from Step 0) */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-border: #e2e8f0;
  --color-text: #0f172a;
  --color-text-muted: #64748b;
  --color-accent: #2563eb;
  --color-accent-bg: #eff6ff;

  /* Shadows — subtle, not heavy; SaaS UIs lean on borders more than shadows */
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.06);
}
```

Rule of thumb for "SaaS-style": **borders over shadows, generous whitespace, one accent color used sparingly** (active nav item, primary buttons, links — not decoration). Resist adding gradients, multiple accent colors, or heavy drop shadows — those read as "marketing site," not "application."

## Step 2: Build the sidebar shell

Replace the root shell's top-level layout. The target structure is a fixed-width sidebar + a flexible content column:

```vue
<template>
  <div class="app-shell">
    <aside class="sidebar" :class="{ collapsed: sidebarCollapsed }">
      <div class="sidebar-brand">
        <!-- logo/name, same content as the old .logo block -->
        <h1>{{ t('nav.companyName') }}</h1>
        <span class="sidebar-subtitle">{{ t('nav.subtitle') }}</span>
      </div>

      <nav class="sidebar-nav">
        <router-link
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          class="sidebar-nav-item"
          :class="{ active: $route.path === item.path }"
        >
          <component :is="item.icon" class="sidebar-nav-icon" />
          <span>{{ t(item.labelKey) }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <!-- profile menu / language switcher, moved here from the old top bar -->
      </div>
    </aside>

    <div class="app-main">
      <header class="app-topbar">
        <!-- what's left of the old top bar: page title/breadcrumb, search, filter bar, user menu -->
      </header>
      <main class="app-content">
        <router-view />
      </main>
    </div>
  </div>
</template>
```

Build `navItems` from the actual router config found in Step 0 — one object per route (`{ path, labelKey, icon }`), not retyped link-by-link. If a route currently has a hardcoded label (no i18n key), keep it hardcoded rather than inventing a translation key that doesn't exist elsewhere.

Shell CSS:

```css
.app-shell {
  display: flex;
  min-height: 100vh;
  background: var(--color-bg);
}

.sidebar {
  width: 260px;
  flex-shrink: 0;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  display: flex;
  flex-direction: column;
  padding: var(--space-5) var(--space-4);
  position: sticky;
  top: 0;
  height: 100vh;
  overflow-y: auto;
}

.sidebar-brand {
  padding: 0 var(--space-2) var(--space-5);
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  flex: 1;
}

.sidebar-nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-3) var(--space-3);
  border-radius: var(--radius-sm);
  color: var(--color-text-muted);
  text-decoration: none;
  font-weight: 500;
  font-size: 0.9375rem;
  transition: background 0.15s ease, color 0.15s ease;
}

.sidebar-nav-item:hover {
  background: var(--color-bg);
  color: var(--color-text);
}

.sidebar-nav-item.active {
  background: var(--color-accent-bg);
  color: var(--color-accent);
}

.sidebar-nav-icon {
  width: 18px;
  height: 18px;
  flex-shrink: 0;
}

.app-main {
  flex: 1;
  min-width: 0; /* prevents content from pushing the sidebar off-screen */
  display: flex;
  flex-direction: column;
}

.app-topbar {
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
  padding: var(--space-4) var(--space-6);
}

.app-content {
  padding: var(--space-6);
  flex: 1;
}
```

Icons: use simple inline SVGs (one per nav item) rather than pulling in an icon-font/library dependency the project doesn't already have — check `package.json` first; if an icon library is already installed, use it instead of hand-rolling SVGs.

## Step 3: Responsive collapse

Below a breakpoint (typically `768px`), the sidebar should collapse to icons-only or an off-canvas drawer toggled by a hamburger button in the top bar:

```css
@media (max-width: 768px) {
  .sidebar {
    position: fixed;
    left: 0;
    transform: translateX(-100%);
    transition: transform 0.2s ease;
    z-index: 200;
  }
  .sidebar.open {
    transform: translateX(0);
  }
}
```

Add a `sidebarOpen` ref toggled by a hamburger button in `.app-topbar`, only rendered under the breakpoint (`v-if` on a `window.matchMedia` check or a CSS-only `display` toggle — keep it simple, this is a demo-grade concern, not a design-system-grade one unless the project is production software).

## Step 4: Migrate, don't duplicate

- Move the profile menu / language switcher / any top-bar-only controls into `.sidebar-footer` or keep them in the now-slimmer `.app-topbar` — pick whichever the existing component's props/emits make easier, don't rewrite those components.
- If a global filter bar sits below the old top nav, it now belongs inside `.app-topbar` or as the first element of `.app-content` — move it, don't duplicate its markup.
- Delete the old `.top-nav`/`.nav-tabs`/`.nav-container` CSS once nothing references it — leftover dead CSS rules are a common artifact of this kind of migration.

## Step 5: Polish pass across views

For each view under `src/views/`, without changing its data logic:
- Page headers should use one consistent pattern (`.page-header` with `<h2>` + description `<p>`) — if views differ, pick the most common existing pattern and standardize the outliers.
- Card/section padding should use the spacing scale from Step 1 (`var(--space-5)` or `var(--space-6)`, not one-off values like `18px`/`22px` scattered across files).
- Table/list density should be consistent (row padding, header weight) across every view that has one.
- Buttons: one primary style (solid `var(--color-accent)`), one secondary style (outline/ghost) — audit existing buttons and consolidate accidental variants.
- No emojis, no decorative gradients, no more than one accent color.

## Step 6: Respect project constraints

- If the project's `CLAUDE.md` mandates delegating `.vue` file creation/edits to a specific subagent (check Step 0), **delegate every `.vue` touch to that subagent** rather than editing directly — this skill defines *what* to build, not *who* edits `.vue` files in a given project.
- Don't rename routes, change `to=` targets, or alter any composable/store/API call. If a view's internal markup must shift to fit the new spacing, move elements — don't rewrite its logic.
- If the project uses `<script>`/Options-style `setup()` exports rather than `<script setup>`, match that convention in any new component (e.g. the sidebar extracted into its own file) rather than introducing a second style into the codebase.

## Step 7: Verify

1. Start the dev server and load every route — confirm the sidebar highlights the correct active item on each one.
2. Resize the viewport below the mobile breakpoint and confirm the sidebar collapses/toggles correctly.
3. Check the browser console for warnings (especially `v-for` key warnings if the sidebar's nav list was built incorrectly).
4. Confirm no functionality regressed: filters, modals, forms, and data loading on each view still work exactly as before — this was a layout change, not a feature change.
5. Compare before/after screenshots of 2–3 representative views to confirm spacing/alignment actually improved rather than just moved around.

## Common pitfalls

- **Retyping nav links by hand** instead of deriving them from the router config → paths silently drift from actual routes over time.
- **Inventing a new brand color** instead of reusing the one already in the CSS → the redesign reads as a different product, not a polish pass.
- **Forgetting i18n keys** on sidebar labels when the rest of the app is translated → sidebar is the one place in the app stuck in English.
- **Leaving dead `.top-nav` CSS** in the stylesheet after migrating to a sidebar.
- **Skipping the mobile breakpoint** — a fixed 260px sidebar with no collapse behavior breaks small viewports entirely.
- **Touching business logic** while "just" doing a layout pass — if a diff touches a composable, store, or API call, that's scope creep; stop and reconsider.
