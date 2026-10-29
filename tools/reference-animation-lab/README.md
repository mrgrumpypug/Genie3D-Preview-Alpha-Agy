# Reference Animation Lab

A local, independent playground for the waving squares shown while Genie3D generates a reference image. No model, backend, npm install, or app launch is needed. Requires the existing Node.js runtime.

From the repository root in PowerShell:

```powershell
node tools/reference-animation-lab/server.mjs
```

Open <http://127.0.0.1:1432>. Keep that terminal running; Ctrl+C stops only this lab. If the port is busy, set `$env:ANIMATION_LAB_PORT = '1433'` first. Keep the same port/browser to recover browser-local drafts.

- Change sliders or enter precise numbers. Original, Slow current, Electric and Quiet grid are starting points.
- Pause, step, restart or scrub time; compare original settings beside your draft on the same clock and at equal preview sizes. Hover each canvas to test its own pointer spotlight.
- Preview square, landscape or portrait dimensions; optionally overlay sample loading text.
- Save named versions in this browser. Export JSON for durable copies and import it to restore/share a look. Reset affects the draft, not saved versions. Import updates the draft; save it under a name to retain it as a preset.
- Save PNG exports the current canvas frame at up to 2× device pixel density, excluding the text overlay. This is not an animated video export.
- Reduced-motion preference starts the lab paused. Play explicitly starts it. Hidden tabs suspend drawing and time advancement.

## Isolation and later adoption

The renderer is a frozen development copy of `genie3d-app/src/components/ReferenceGenerationVisualizer.tsx` on 2026-10-29; source SHA256 is recorded in `settings.mjs`. Original settings preserve its equations and colour/spacing constants; experimental wave combinations clamp negative wave factors to keep fractional size powers finite. Trails accumulate by rendered frame, matching the product's frame-dependent behaviour. Scrubbing clears trails, so a scrubbed still differs from a continuously played frame. Playback speed scales the wave clock. Reset/restart return the appearance/time independently.

Only files in this directory are served by the independent loopback server. The product does not import this directory, the tool cannot call the backend, and presets are stored under a lab-specific localStorage key. Production source, package files and build routing remain untouched. The original comparison is a snapshot, not a live import of future app changes. No Rive/Lottie dependency is needed for this existing Canvas 2D effect.

When a look is approved, export its JSON and request a separate product integration. Importing a preset here never applies it to the product.

Browser verification (existing workspace Playwright runtime):

```powershell
node tools/reference-animation-lab/verify.mjs
```
