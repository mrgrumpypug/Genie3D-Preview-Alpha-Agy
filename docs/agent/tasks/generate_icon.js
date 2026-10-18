const fs = require('fs');
const path = require('path');

const srcSvgPath = 'C:/Users/filip/Downloads/Genie3D_lamp_editable.svg';
const targetIconPath = 'C:/Genie3D_TREE3_TEST/genie3d-app/src-tauri/link-web/icon.svg';

const src = fs.readFileSync(srcSvgPath, 'utf8');

// Extract defs content
const defsStart = src.indexOf('<defs>');
const defsEnd = src.indexOf('</defs>');
const originalDefs = src.slice(defsStart + '<defs>'.length, defsEnd);

// Extract all content after </defs> up to </svg>
const bodyStart = defsEnd + '</defs>'.length;
const bodyEnd = src.lastIndexOf('</svg>');
const lampBody = src.slice(bodyStart, bodyEnd).trim();

// Now assemble the iconic Journal-style classic dark icon with liquid glass shades
const iconSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <defs>
    <!-- Background Vignette & Ambient Gradients -->
    <radialGradient id="journal-bg" cx="50%" cy="40%" r="65%" fx="50%" fy="30%">
      <stop offset="0%" stop-color="#1b1f32" />
      <stop offset="55%" stop-color="#121524" />
      <stop offset="100%" stop-color="#090b13" />
    </radialGradient>

    <!-- Translucent Liquid Glass Plate Gradient -->
    <linearGradient id="liquid-glass-plate" x1="0.1" y1="0" x2="0.9" y2="1">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.11" />
      <stop offset="35%" stop-color="#364976" stop-opacity="0.22" />
      <stop offset="70%" stop-color="#1c233c" stop-opacity="0.38" />
      <stop offset="100%" stop-color="#0f1424" stop-opacity="0.55" />
    </linearGradient>

    <!-- Specular Highlight Rim for Android Squircle -->
    <linearGradient id="squircle-rim" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.38" />
      <stop offset="25%" stop-color="#73a7ff" stop-opacity="0.28" />
      <stop offset="60%" stop-color="#a77bf7" stop-opacity="0.18" />
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0.06" />
    </linearGradient>

    <!-- Glass Specular Reflection Gradient -->
    <linearGradient id="glass-specular-arc" x1="0.5" y1="0" x2="0.5" y2="1">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.22" />
      <stop offset="40%" stop-color="#ffffff" stop-opacity="0.05" />
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0.0" />
    </linearGradient>

    <!-- Ambient Glow Behind Lamp (Cyan & Electric Violet inspired by Journal butterfly glow) -->
    <radialGradient id="lamp-cyan-glow" cx="36%" cy="50%" r="45%">
      <stop offset="0%" stop-color="#00d2ff" stop-opacity="0.32" />
      <stop offset="50%" stop-color="#0077ff" stop-opacity="0.14" />
      <stop offset="100%" stop-color="#0033aa" stop-opacity="0" />
    </radialGradient>

    <radialGradient id="lamp-violet-glow" cx="64%" cy="50%" r="45%">
      <stop offset="0%" stop-color="#a238ff" stop-opacity="0.28" />
      <stop offset="50%" stop-color="#e0129a" stop-opacity="0.12" />
      <stop offset="100%" stop-color="#7000aa" stop-opacity="0" />
    </radialGradient>

    <radialGradient id="lamp-contact-shadow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#000000" stop-opacity="0.7" />
      <stop offset="60%" stop-color="#04060c" stop-opacity="0.3" />
      <stop offset="100%" stop-color="#000000" stop-opacity="0" />
    </radialGradient>

    <!-- Soft Blur Filter for Shadows and Highlights -->
    <filter id="glass-blur" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="8" />
    </filter>

    <filter id="ambient-diffusion" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="24" />
    </filter>

    <filter id="shadow-soft" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="10" />
    </filter>

    <!-- Original Lamp Defs (core-gradient, editable-silhouette-clip, soft-vector-finish) -->
    ${originalDefs}
  </defs>

  <!-- 1. Full-bleed Canvas Dark Base (Ensures Android adaptive circle/squircle masks look seamless) -->
  <rect width="512" height="512" fill="url(#journal-bg)" />

  <!-- 2. Subtle Dark Texture Vignette -->
  <circle cx="256" cy="220" r="230" fill="url(#journal-bg)" opacity="0.8" />

  <!-- 3. Ambient Colorful Back-Glow (Journal-inspired diffuse illumination) -->
  <circle cx="195" cy="250" r="140" fill="url(#lamp-cyan-glow)" filter="url(#ambient-diffusion)" />
  <circle cx="315" cy="250" r="140" fill="url(#lamp-violet-glow)" filter="url(#ambient-diffusion)" />

  <!-- 4. Android Adaptive Squircle / Liquid Glass Shape in Center (within Safe Zone) -->
  <g id="squircle-plate">
    <!-- Liquid Glass Base Shape -->
    <rect x="36" y="36" width="440" height="440" rx="108" ry="108"
          fill="url(#liquid-glass-plate)" />

    <!-- Frosted Glass Rim / Stroke -->
    <rect x="36" y="36" width="440" height="440" rx="108" ry="108"
          fill="none" stroke="url(#squircle-rim)" stroke-width="2.5" />

    <!-- Inner Specular Border Highlight -->
    <rect x="38.5" y="38.5" width="435" height="435" rx="106" ry="106"
          fill="none" stroke="#ffffff" stroke-opacity="0.08" stroke-width="1.5" />

    <!-- Liquid Glass Diagonal Sheen / Curved Reflection Arc -->
    <path d="M 38 144 C 38 86 86 38 144 38 L 368 38 C 426 38 474 86 474 144 C 474 210 395 240 256 240 C 117 240 38 210 38 144 Z"
          fill="url(#glass-specular-arc)" />

    <!-- Subtle Edge Glaze / Rim Shading -->
    <rect x="37" y="37" width="438" height="438" rx="107" ry="107"
          fill="none" stroke="url(#lamp-violet-glow)" stroke-width="1" opacity="0.3" />
  </g>

  <!-- 5. Lamp Contact Shadow & Soft Depth Underlayer -->
  <ellipse cx="256" cy="338" rx="136" ry="24" fill="url(#lamp-contact-shadow)" filter="url(#shadow-soft)" />
  <ellipse cx="256" cy="326" rx="110" ry="15" fill="#000000" opacity="0.5" filter="url(#glass-blur)" />

  <!-- 6. Genie3D Lamp SVG (Centered and Scaled within Android Safe Zone: 66% circle) -->
  <g id="genie3d-lamp-artwork" transform="translate(256, 256) scale(0.232) translate(-768, -512)">
    ${lampBody}
  </g>

  <!-- 7. Foreground Micro Specular Sparkle / Glass Finishing Glint -->
  <circle cx="160" cy="110" r="1.5" fill="#ffffff" opacity="0.75" />
  <circle cx="360" cy="98" r="1" fill="#ffffff" opacity="0.5" />
</svg>`;

fs.writeFileSync(targetIconPath, iconSvg, 'utf8');
console.log('Successfully generated icon.svg at:', targetIconPath);
console.log('File size:', fs.statSync(targetIconPath).size, 'bytes');
