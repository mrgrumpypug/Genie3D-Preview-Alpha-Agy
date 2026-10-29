// Independent development copy. The product never imports this file.
export function createRenderer(canvas, getSettings, getTime) {
  const ctx = canvas.getContext('2d');
  if (!ctx) throw Error('This browser does not support a 2D canvas.');
  let width = 1, height = 1, frame = 0, mx = -1000, my = -1000, strength = 0;
  let lastTime = null;
  const mouse = { x: -1000, y: -1000, active: false };
  const move = event => {
    const rect = canvas.getBoundingClientRect();
    mouse.x = event.clientX - rect.left; mouse.y = event.clientY - rect.top; mouse.active = true;
  };
  const leave = () => { mouse.active = false; };
  canvas.addEventListener('pointermove', move);
  canvas.addEventListener('pointerleave', leave);
  function clear() {
    ctx.fillStyle = '#050508'; ctx.fillRect(0, 0, width, height);
    lastTime = null;
  }
  function paint(time, force = false) {
    const p = getSettings();
    if (time === lastTime && !force) return;
    lastTime = time;
    if (mouse.active) {
      mx += (mouse.x - mx) * .16; my += (mouse.y - my) * .16; strength += (1 - strength) * .12;
    } else strength += (0 - strength) * .06;
    const mouseStrength = strength * p.pointer;
    ctx.shadowBlur = 0;
    ctx.fillStyle = `rgba(5,5,8,${p.fade})`; ctx.fillRect(0, 0, width, height);
    if (mouseStrength > .01) {
      const gradient = ctx.createRadialGradient(mx, my, 0, mx, my, p.radius);
      gradient.addColorStop(0, `rgba(59,130,246,${.14 * mouseStrength})`);
      gradient.addColorStop(.45, `rgba(139,92,246,${.06 * mouseStrength})`);
      gradient.addColorStop(1, 'transparent'); ctx.fillStyle = gradient; ctx.fillRect(0, 0, width, height);
    }
    const spacing = Math.max(16, Math.sqrt(width * height / 3000)) * p.spacing;
    const t = time * p.speed, f = p.frequency;
    const orbitX = width * .5 + Math.sin(t * .6) * width * p.orbit;
    const orbitY = height * .5 + Math.cos(t * .5) * height * p.orbit;
    for (let y = spacing; y < height; y += spacing) {
      for (let x = spacing; x < width; x += spacing) {
        const w1 = Math.sin((x * .7 + y * .4) * .016 * f + t * 1.5);
        const w2 = Math.cos((x * .4 - y * .8) * .019 * f - t * 1.1);
        const w3 = Math.sin(Math.hypot(x - orbitX, y - orbitY) * .018 * f - t * 2);
        const breathe = .5 + .5 * Math.sin(t * .75 + x * .004 - y * .003);
        const noise = Math.sin(x * 12.9898 + y * 78.233) * .5 + .5;
        const wave = (w1 * p.waveA + w2 * p.waveB + w3 * p.waveC) * (1 - p.breathe + p.breathe * breathe);
        // Original weights keep waveFactor positive; experiments may exceed that range.
        const waveFactor = Math.max(0, (wave + 1) * .5);
        let spotlight = 0;
        if (mouseStrength > .01) {
          const distance = Math.hypot(x - mx, y - my);
          if (distance < p.radius) spotlight = (1 - distance / p.radius) ** 2 * mouseStrength;
        }
        const baseSize = spacing * (p.minSize + waveFactor ** p.sizeCurve * p.sizeRange + noise * p.noise);
        const size = Math.min(spacing * .92, baseSize + spotlight * spacing * p.pointerSize);
        const hue = (p.hue + wave * p.hueRange + Math.sin(t * .5) * p.hueDrift) * (1 - spotlight) + p.pointerHue * spotlight;
        const saturation = p.saturation + waveFactor * 25 + spotlight * 15;
        const light = p.lightness + waveFactor * 25 + spotlight * 25;
        const alpha = (.12 + waveFactor * .38 + spotlight * .45 + noise * .05) * p.opacity;
        ctx.fillStyle = `hsla(${hue.toFixed(1)},${saturation.toFixed(1)}%,${light.toFixed(1)}%,${alpha.toFixed(2)})`;
        ctx.shadowColor = ctx.fillStyle; ctx.shadowBlur = p.glow;
        if (size > 5) {
          ctx.beginPath(); ctx.roundRect(x - size / 2, y - size / 2, size, size, Math.min(2.5, size * p.roundness)); ctx.fill();
        } else ctx.fillRect(x - size / 2, y - size / 2, size, size);
        if (spotlight > .35) {
          ctx.fillStyle = `rgba(255,255,255,${(spotlight * .45).toFixed(2)})`;
          const core = Math.max(1.5, size * .26); ctx.fillRect(x - core / 2, y - core / 2, core, core);
        }
      }
    }
    ctx.shadowBlur = 0;
  }
  function resize() {
    const rect = canvas.getBoundingClientRect(); width = rect.width; height = rect.height;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * dpr); canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); clear(); paint(getTime(), true);
  }
  const observer = new ResizeObserver(resize); observer.observe(canvas);
  function tick() { if (!document.hidden) paint(getTime()); frame = requestAnimationFrame(tick); }
  resize(); tick();
  return { clear, repaint: () => paint(getTime(), true), dispose() {
    cancelAnimationFrame(frame); observer.disconnect(); canvas.removeEventListener('pointermove', move); canvas.removeEventListener('pointerleave', leave);
  } };
}
