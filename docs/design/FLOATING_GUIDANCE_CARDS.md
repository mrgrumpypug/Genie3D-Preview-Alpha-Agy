# Genie3D Floating Guidance, Tutorial & Banner Card System

## Purpose
Genie3D uses a unified, glassmorphic floating card system for first-run onboarding tutorials, feature-aligned contextual tips, centered announcement banners, and critical timed confirmations.

Every card lives in `genie3d-app/src/features/guidance/` and is rendered once at the app root via `GuidanceHost.tsx`.

---

## Design Language
Inspired by minimalist dark-glass hero cards:
- **Surface**: Dark frosted glass (`backdrop-filter: blur(24px) saturate(145%)`), subtle `1px solid rgba(255, 255, 255, 0.13)` specular border, `22px` rounded corners.
- **Soft Fading Hero Header**:
  - **Type 1 — `graphic` (default)**: Simple, super-minimalistic geometric SVG placeholder art over a fading gradient (`cobalt`, `lavender`, `ocean`, or `obsidian`).
  - **Type 2 — `video` (used sparingly)**: Looping muted `<video autoPlay loop muted playsInline>` hero slot for motion-assisted explanations (e.g. sculpting/blending), with an automatic animated SVG placeholder fallback when `videoSrc` is unset or `prefers-reduced-motion` is active.
- **Typography & CTAs**:
  - Crisp `Inter` title + concise 1–3 line description.
  - High-contrast white pill primary CTA (`#FFFFFF` / `#0B0F1A`) + optional quiet pill secondary button (`Skip tutorial`, `Keep editing`, `Reset hidden tips`).
  - Optional interactive **toggle rows** (icon/copy + pill switch) for Guided Use preferences.

---

## Sizes & Hero Aspect Ratios

### Card Width Presets (`size`)
| Token | Width | Typical Use |
|---|---|---|
| `mini` | `264px` | Compact anchored feature callouts (`Modes`, `Save & Export`, `Undo`) |
| `normal` | `324px` | Default tutorial cards, first-run welcome, toggle-row preferences |
| `large` | `392px` | Detailed feature announcements or multi-line notices |
| `maxi` | `468px` | Major release highlights or wide showcase banners |

### Hero Aspect Ratios (`ratio`)
| Token | Aspect Ratio | Max Height | Use |
|---|---|---|---|
| `compact` | `2.35 / 1` | `120px` | Anchored tips & serious confirmations |
| `standard` | `16 / 9` | `164px` | Default hero graphic or looping video slot |
| `square` | `1 / 1` | `220px` | Tall hero illustration |
| `wide` | `21 / 9` | `110px` | Slim horizontal banners in top/bottom whitespace |

---

## Placement Modes

1. **Feature-Anchored (`placement.kind === 'anchored'`)**:
   - Tracks `[data-guide-anchor="<anchorId>"]` via `getBoundingClientRect()` + `ResizeObserver`.
   - Automatically flips sides (`top` / `bottom` / `left` / `right`) and clamps within viewport bounds so cards stay near their target feature without clipping.
2. **Centered Banners (`placement.kind === 'banner'`)**:
   - Horizontally centered (`left: 50%; transform: translateX(-50%)`) in `top`, `center` (with optional frosted backdrop), or `bottom` whitespace.
   - First-page banners default to `bottom` whitespace so the central Omnibox stays unobstructed.

---

## Dismissal, Guided Use & Monochrome Countdown Timer

| Mode (`dismissMode`) | Behavior |
|---|---|
| `skippable` | First-run tutorial cards include `×` and `Skip tutorial`. Users can re-enable anytime from **Help → Guided Use (Tutorials)** or **Help → Restart Guided Tour**. |
| `dont_show_again` | Repeating feature tips include a **"Don't show this message again"** checkbox persisted to `localStorage` (`genie3d:guidance_v1`). Restorable via **Help → Reset Dismissed Tips**. |
| `timed_serious` | Critical confirmations (e.g. replacing an active scratch scene with unsaved nodes) display a **tiny (`22px`) monochrome white-and-dark circular countdown timer** locking the primary button for `timerSeconds` (default `4s`) so the user reads the message. |

---

## TBD Graphics & Looping Video Replacement Inventory

Replace placeholder graphics/videos by setting `videoSrc` or updating the SVG in `GuidanceGraphics.tsx`:

| Card ID | Surface | Size / Ratio | Type | Current Placeholder (`graphicId`) | Target Final Asset & Notes |
|---|---|---|---|---|---|
| `tour-welcome` | `drop` | `normal` / `standard` | `graphic` | `welcome_pill` | Hero welcome pill illustration (`648×364` PNG/SVG) |
| `tour-omnibox` | `drop` | `normal` / `compact` | `graphic` | `upload_trio` | 3-tile intake graphic (`648×276` PNG/SVG) |
| `tour-modes` | `drop` | `mini` / `compact` | `graphic` | `modes_switch` | Modes switcher mini graphic (`528×224` PNG/SVG) |
| `tour-scratch` | `drop` | `mini` / `compact` | `graphic` | `scratch_cube` | Scratch 3D cube mini graphic (`528×224` PNG/SVG) |
| `tip-first-page-banner` | `drop` | `normal` / `wide` | `graphic` | `upload_trio` | Batch intake wide banner graphic (`648×278` PNG/SVG) |
| `tip-viewport-rail` | `viewport` | `normal` / `standard` | `video` | `modeling_rail` (animated SVG fallback) | Short looping MP4/WebM (`648×364`, <= 4s, muted, sparse use) |
| `tip-viewport-context` | `viewport` | `mini` / `compact` | `graphic` | `context_undo` | Context bar & Undo graphic (`528×224` PNG/SVG) |
| `tip-viewport-export` | `viewport` | `mini` / `compact` | `graphic` | `export_formats` | Save & Export pill graphic (`528×224` PNG/SVG) |
| `tip-batch-review` | `batch-review` | `mini` / `compact` | `graphic` | `batch_grid` | Batch subject grid graphic (`528×224` PNG/SVG) |
| `serious-reset-scene` | `viewport` | `normal` / `compact` | `graphic` | `serious_shield` | Monochrome alert ring (`648×276` SVG) |
