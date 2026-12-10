# Design System, Themes and Icons

## Contents
1. Brand direction from the domain
2. Token architecture
3. CSS variables (light and dark)
4. Tailwind mapping
5. Typography
6. Spacing, radius, shadow, motion, z-index
7. Theme switching without flash
8. Icon system
9. Chart theming
10. Forbidden patterns

## 1. Brand direction from the domain

Choose deliberately; write the choice in `project-analysis.md` §Design direction. The table gives starting points, not defaults — two projects in the same domain should still not look identical. Derive the final palette and type from the client's own material (logo, department colours, signage, documents). If `frontend-design` is installed, run its design-plan + anti-template review here. Avoid the generic generated looks: warm cream + terracotta, near-black + one acid accent, identical rounded SaaS cards everywhere.

| Domain | Direction | Primary hue family | Type pairing |
|---|---|---|---|
| Healthcare | calm, trustworthy, clinical clarity | teal / blue-green | Inter / Source Serif for headings optional |
| Government / citizen services | authoritative, accessible, plain | deep blue or the department's official colour | Noto Sans (+ Noto Sans Devanagari/Gujarati if bilingual) |
| Finance / approvals | precise, dense, sober | navy / slate with emerald for positive | IBM Plex Sans + Plex Mono for amounts |
| Training / education | energetic but orderly | indigo / violet | Plus Jakarta Sans |
| Logistics / operations | utilitarian, high-contrast | amber accent on slate | Manrope |
| HR / people | warm, approachable | rose / coral accent on neutral | DM Sans |

Use at most one primary, one accent, and semantic colours. If the client has a logo or brand guide, derive from it instead.

## 2. Token architecture

Three layers:

1. **Primitive tokens** — raw scales (`blue-50…950`, `neutral-0…950`). Live only in `tokens/colors.ts` and theme CSS.
2. **Semantic tokens** — purpose (`--color-bg`, `--color-surface`, `--color-text-muted`, `--color-primary`, `--color-danger`). Components use only these.
3. **Component tokens** (sparingly) — `--sidebar-width`, `--sidebar-width-collapsed`, `--header-height`, `--table-row-height`.

Changing the primary colour = edit `--color-primary*` in two theme files. Nothing else.

## 3. CSS variables (light and dark)

Store channels (space-separated RGB) so Tailwind opacity modifiers work.

```css
/* design-system/themes/light.css */
:root {
  --color-bg: 248 250 252;          /* page background, not pure white */
  --color-surface: 255 255 255;     /* cards, tables, modals */
  --color-surface-2: 241 245 249;   /* subtle fills, table header */
  --color-border: 226 232 240;
  --color-text: 15 23 42;
  --color-text-muted: 71 85 105;    /* ≥ 4.5:1 on surface */
  --color-primary: 13 148 136;
  --color-primary-hover: 15 118 110;
  --color-primary-fg: 255 255 255;
  --color-ring: 13 148 136;
  --color-success: 22 163 74;
  --color-warning: 202 138 4;
  --color-danger: 220 38 38;
  --color-info: 37 99 235;
  --shadow-sm: 0 1px 2px rgb(15 23 42 / 0.06);
  --shadow-md: 0 4px 12px rgb(15 23 42 / 0.08);
  color-scheme: light;
}
/* design-system/themes/dark.css */
[data-theme='dark'] {
  --color-bg: 11 15 20;             /* near-black, never #000 */
  --color-surface: 17 24 32;
  --color-surface-2: 24 32 42;
  --color-border: 38 48 61;
  --color-text: 229 234 240;
  --color-text-muted: 148 160 176;
  --color-primary: 45 212 191;      /* lighter tint for dark contrast */
  --color-primary-hover: 94 234 212;
  --color-primary-fg: 4 47 46;
  --color-ring: 45 212 191;
  --color-success: 74 222 128;
  --color-warning: 250 204 21;
  --color-danger: 248 113 113;
  --color-info: 96 165 250;
  --shadow-sm: 0 1px 2px rgb(0 0 0 / 0.4);
  --shadow-md: 0 6px 16px rgb(0 0 0 / 0.45);
  color-scheme: dark;
}
```

Verify every text/background pair ≥ 4.5:1 (normal text) and ≥ 3:1 (large text, icons, focus ring) in both themes. Semantic "status" badges use a 12–15% tint background with the full-strength colour text, checked for contrast.

## 4. Tailwind mapping

```ts
// tailwind.config.ts
const v = (name: string) => `rgb(var(--color-${name}) / <alpha-value>)`;
export default {
  darkMode: ['selector', '[data-theme="dark"]'],
  theme: {
    extend: {
      colors: {
        bg: v('bg'), surface: v('surface'), 'surface-2': v('surface-2'), border: v('border'),
        fg: v('text'), muted: v('text-muted'),
        primary: { DEFAULT: v('primary'), hover: v('primary-hover'), fg: v('primary-fg') },
        success: v('success'), warning: v('warning'), danger: v('danger'), info: v('info'),
      },
      boxShadow: { sm: 'var(--shadow-sm)', md: 'var(--shadow-md)' },
      borderRadius: { sm: 'var(--radius-sm)', md: 'var(--radius-md)', lg: 'var(--radius-lg)' },
      transitionDuration: { fast: 'var(--motion-fast)', base: 'var(--motion-base)' },
      zIndex: { dropdown: 'var(--z-dropdown)', sticky: 'var(--z-sticky)', modal: 'var(--z-modal)', toast: 'var(--z-toast)', tooltip: 'var(--z-tooltip)' },
    },
  },
};
```

For Tailwind v4, declare the same mapping in CSS with `@theme inline { --color-primary: rgb(var(--color-primary)); ... }`.

## 5. Typography

```ts
export const typography = {
  fontSans: 'var(--font-sans)',        // set via next/font
  fontMono: 'var(--font-mono)',        // IDs, amounts, codes
  scale: { xs: '0.75rem', sm: '0.8125rem', base: '0.875rem', md: '1rem', lg: '1.125rem', xl: '1.375rem', '2xl': '1.75rem', display: 'clamp(2.25rem, 4vw, 3.75rem)' },
  weight: { regular: 400, medium: 500, semibold: 600, bold: 700 },
  leading: { tight: 1.2, snug: 1.35, normal: 1.5 },
} as const;
```

App body text 14px (`base`) for data density; landing body 16–18px. Numbers in tables use `font-variant-numeric: tabular-nums` and right alignment.

## 6. Spacing, radius, shadow, motion, z-index

- Spacing: 4px base grid. Card padding 16–20px; page gutter 16px (mobile) / 24px (desktop); form field gap 16px.
- Radius: `--radius-sm: 6px` (inputs, badges), `--radius-md: 10px` (cards, buttons), `--radius-lg: 16px` (modals, landing panels).
- Motion: `--motion-fast: 120ms`, `--motion-base: 200ms`, `--motion-slow: 320ms`, easing `cubic-bezier(0.2, 0, 0, 1)`.
- Z-index: `--z-dropdown: 30; --z-sticky: 40; --z-sidebar: 45; --z-modal: 60; --z-toast: 70; --z-tooltip: 80`.

## 7. Theme switching without flash

Set the theme attribute before first paint with an inline script in the root layout `<head>`:

```tsx
const themeScript = `(function(){try{var k='${APP_CONFIG.storageNamespace}:theme';var t=localStorage.getItem(k);if(!t){t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'}document.documentElement.dataset.theme=t}catch(e){document.documentElement.dataset.theme='light'}})();`;
// <html suppressHydrationWarning><head><script dangerouslySetInnerHTML={{ __html: themeScript }} /></head>
```

Toggle: update `data-theme`, persist, and briefly add a `theme-transition` class that transitions `background-color, color, border-color` for 200ms (skip under `prefers-reduced-motion`). `next-themes` is an acceptable alternative if already installed.

## 8. Icon system

```tsx
// design-system/icons/Icon.tsx
import type { LucideIcon } from 'lucide-react';
import { iconRegistry, type IconName } from './icon-registry';
const SIZES = { xs: 14, sm: 16, md: 18, lg: 20, xl: 24 } as const;
export function Icon({ name, size = 'md', className, label }: { name: IconName; size?: keyof typeof SIZES; className?: string; label?: string }) {
  const Cmp: LucideIcon = iconRegistry[name];
  return <Cmp size={SIZES[size]} strokeWidth={1.75} className={className} aria-hidden={label ? undefined : true} aria-label={label} role={label ? 'img' : undefined} />;
}
```

`icon-registry.ts` imports only the icons used and maps semantic names (`'approve' → CheckCircle2`, `'reject' → XCircle`, `'forward' → Send`, `'escalate' → TrendingUp`, `'issue' → PackageCheck` — handing over a tracked item, e.g. asset/equipment checkout). Route config references icon names, not components. Same stroke width everywhere (1.75). Never use emoji, `★`, `✓`, `→` text glyphs as UI icons.

## 9. Chart theming

Charts read colours from CSS variables at render time:

```ts
export const chartPalette = () => {
  const s = getComputedStyle(document.documentElement);
  const c = (n: string) => `rgb(${s.getPropertyValue(`--color-${n}`).trim()})`;
  return { primary: c('primary'), success: c('success'), warning: c('warning'), danger: c('danger'), info: c('info'), grid: c('border'), text: c('text-muted') };
};
```

Re-read on theme change (subscribe to the UI store). Status → colour mapping is defined once (`config/status-colors.ts`) and used by badges, charts and the workflow diagram alike.

## 10. Forbidden patterns

- `#hex`, `rgb()`, `hsl()` literals in `components/`, `app/` (only allowed in `design-system/`).
- Tailwind palette classes like `bg-blue-600` in components — use `bg-primary`.
- Inline `style={{ color: ... }}` with literal colours.
- Pure `#000` dark background; pure `#fff` text on dark.
- Mixed icon libraries.
`scripts/validate-project.py` flags the first, second and fifth.
