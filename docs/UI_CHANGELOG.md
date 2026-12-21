# OpsDesk Light Theme UI/UX Polish Changelog

**Branch:** `ui/light-theme-polish`  
**Date:** 2026-12-21  
**Scope:** Visual-only light-theme enterprise polish. Zero functional, API, routing, hook, or backend changes.

---

## 1. Design System & Tokens (`tailwind.config.js`, `src/index.css`)
- Defined CSS variables (`--ops-bg-app: #F6F7F9`, `--ops-bg-surface: #FFFFFF`, `--ops-bg-subtle: #F0F2F5`, `--ops-border: #E3E6EB`, `--ops-border-strong: #CBD2D9`).
- Defined primary, secondary, and muted text tokens (`#1F2933`, `#52606D`, `#7B8794`) and calm brand accent (`#1F5FBF`, hover `#1A4F9E`, tint `#EAF1FF`).
- Defined semantic tint tokens (`success`, `warning`, `danger`, `info`, `neutral`).
- Standardized radii (`control: 6px`, `panel: 8px`), spacing (`4/8/12/16/24/32`), `.tabular-nums`, `2px` `:focus-visible` accent outlines, and `prefers-reduced-motion` support.
- Added shared `@layer components` utilities: `.ops-card`, `.ops-btn-primary`, `.ops-btn-secondary`, `.ops-btn-ghost`, `.ops-input`, `.ops-tab`, `.ops-tab-active`.

## 2. Shell & Sign-In (`AppShell.tsx`, `App.tsx`)
- **Sidebar**: Converted from dark navy (`#111827`) to light `#FFFFFF` surface with `1px` right border, `#EAF1FF` active background, `#1F5FBF` active text, and `2px` left indicator.
- **Footer & Top Bar**: Replaced `"v0.1.0 (Prod)"` with `"Prototype build"`, added `"Demo environment · synthetic data"`, replaced `"Operational Online"` pill with a quiet dot + `"Demo environment"` label, and removed header drop shadow.
- **Sign-In & Home Card**: Removed `"Enterprise"` badge, near-black logo tile, `"SOC 2 Architecture"` copy, heavy `shadow-xl`, and `"Enterprise Phase 1–10 Complete"` dark banner; replaced with calm `#FFFFFF` panels and `36px` `#1F5FBF` primary actions.

## 3. Shared Pieces (`StatusBadge.tsx`, `sla/SlaBadge.tsx`, `EmptyState.tsx`, `ErrorBanner.tsx`, `LoadingSpinner.tsx`)
- **StatusBadge**: Standardized to dot + semantic text with `6px` radius.
- **SlaBadge**: Removed `animate-pulse`, `animate-bounce`, `shadow-sm`, and heavy filled red pills; replaced with calm icon + semantic text (`tabular-nums`).
- **Empty / Error / Loading**: Applied `8px` `.ops-card` / panel borders and standardized `36px` action buttons.

## 4. Screens (`QueuesView.tsx`, `TicketList.tsx`, `InsightsView.tsx`, `CaseMemoryCard.tsx`)
- **Queues & TicketList**: Applied `.ops-tab` / `.ops-tab-active` underline tabs with neutral tabular counts; two-line row layout with mono `ref` + `title`, truncated `description` + plain-text `intent`, max 3 chips per row, `"No region"` instead of `"unknown"`, and `"Unassigned"` in muted text.
- **InsightsView**: Removed `(OT16)` from subtitle and trailing colons from chart labels; styled thinner (`h-1.5`) theme bars with `bg-accent` and urgency mix with semantic colors.
- **CaseMemoryCard**: Removed `(OT28)` / `OT28:` from tab label and description.

## 5. Verification
- Network calls across all screens remain 100% identical to `docs/ui-before/NETWORK_BASELINE.md`.
- `tsc && vite build` (`npm run build`): Passed.
- `vitest run` (`npm test -- --run`): 9 test files passed, 28 tests passed.
