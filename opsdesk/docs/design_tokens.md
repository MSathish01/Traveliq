# OpsDesk: Design Tokens & Visual Hierarchy

This document specifies the design tokens, color scales, typography, status rules, and layout patterns across OpsDesk.

## 1. Color Palette (Tailwind CSS Base)

### Primary / Brand
- **Brand Deep**: `#0f172a` (Slate 900 - Sidebar, Dark Headers)
- **Brand Accent / Ops Blue**: `#2563eb` (Blue 600 - Primary actions, active navigation)
- **Brand Hover**: `#1d4ed8` (Blue 700)
- **Surface**: `#f8fafc` (Slate 50 - App background)
- **Card Surface**: `#ffffff` (White - Content surfaces, panels)
- **Border Default**: `#e2e8f0` (Slate 200)

### Status & Severity Badges
Every status badge must display **both an icon and human-readable text** in addition to its color code for accessibility.

| Status | Badge Background | Badge Text / Border | Icon (Lucide) |
|---|---|---|---|
| **New** | `#eff6ff` (Blue 50) | `#1d4ed8` (Blue 700) | `Sparkles` |
| **Open** | `#f0fdf4` (Green 50) | `#15803d` (Green 700) | `CircleDot` |
| **Pending** | `#fffbeb` (Amber 50) | `#b45309` (Amber 700) | `Clock` |
| **Escalated** | `#fef2f2` (Red 50) | `#b91c1c` (Red 700) | `AlertTriangle` |
| **Resolved** | `#f5f3ff` (Purple 50) | `#6d28d9` (Purple 700) | `CheckCircle2` |
| **Closed** | `#f1f5f9` (Slate 100) | `#475569` (Slate 600) | `Archive` |

### SLA Indicators
| SLA State | Background | Text | Icon | Description |
|---|---|---|---|---|
| **On Track** | `#ecfdf5` (Emerald 50) | `#047857` (Emerald 700) | `ShieldCheck` | < 75% elapsed |
| **At Risk** | `#fffbeb` (Amber 50) | `#b45309` (Amber 700) | `AlertCircle` | 75% - 99% elapsed |
| **Breached** | `#fef2f2` (Rose 50) | `#be123c` (Rose 700) | `Flame` | >= 100% elapsed |

### Priority Levels
- **Urgent**: `#991b1b` (Red 800 badge, flame indicator)
- **High**: `#c2410c` (Orange 700 badge)
- **Normal**: `#0369a1` (Sky 700 badge)
- **Low**: `#475569` (Slate 600 badge)

---

## 2. Typography & Hierarchy
- **Font Family**: Inter, system-ui, -apple-system, sans-serif
- **Page Titles**: `text-2xl font-bold tracking-tight text-slate-900`
- **Section Headers**: `text-lg font-semibold text-slate-800`
- **Body Text**: `text-sm text-slate-700 leading-normal`
- **Caption / Meta**: `text-xs text-slate-500`
- **Code / Reference**: `font-mono text-xs font-medium`

---

## 3. UI State Patterns (Required on All Screens)

1. **Loading State**:
   - Compact: `LoadingSpinner` (spinning SVG with text "Loading queue...", size options `sm`, `md`, `lg`).
   - Skeletons: Gray pulsating placeholders (`animate-pulse bg-slate-200 rounded`) matching table rows or cards.
2. **Empty State**:
   - Central icon container (`bg-slate-100 rounded-full p-3`), informative title, helper description, and primary call-to-action button (e.g. "Create your first ticket").
3. **Error State**:
   - `ErrorBanner` component displaying title, actionable error message, correlation ID, and a "Retry" button.
