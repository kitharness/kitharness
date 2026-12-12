#!/usr/bin/env node
// Draws the site's Open Graph image (public/og.png, 1200x630) from text. Run after changing it.
import sharp from 'sharp';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const out = join(dirname(fileURLToPath(import.meta.url)), '..', 'public', 'og.png');
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <rect width="1200" height="630" fill="#0a0c10"/>
  <g stroke="#ffffff" stroke-opacity="0.04">${Array.from({ length: 25 }, (_, i) => `<path d="M${i * 50} 0V630"/>`).join('')}${Array.from({ length: 13 }, (_, i) => `<path d="M0 ${i * 50}H1200"/>`).join('')}</g>
  <rect x="80" y="80" width="96" height="96" rx="20" fill="#0d211f" stroke="#1d4d47" stroke-width="3"/>
  <path d="M107 101v54M107 128l27-27M117.5 117.5 143 155" stroke="#5eead4" stroke-width="9" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
  <text x="80" y="300" font-family="Helvetica, Arial, sans-serif" font-size="84" font-weight="700" fill="#ffffff">Kit Harness Protocol</text>
  <text x="80" y="380" font-family="Helvetica, Arial, sans-serif" font-size="38" fill="#a1aab8">How AI agents see, edit, run, check, and undo real files.</text>
  <text x="80" y="430" font-family="Helvetica, Arial, sans-serif" font-size="38" fill="#a1aab8">A kit is an MCP server that follows KHP's tool conventions.</text>
  <text x="80" y="550" font-family="Helvetica, Arial, sans-serif" font-size="32" fill="#5eead4">kitharness.org</text>
</svg>`;
await sharp(Buffer.from(svg)).png().toFile(out);
console.log(`wrote ${out}`);
