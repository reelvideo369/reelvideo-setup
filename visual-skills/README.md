# Cinematic Reel Studio Reusable Visual Skills

A reusable visual-design system for the Cinematic Reel Studio reel pipeline.

## Package contents
- `skills/SKILL.md` — reusable production and visual-direction rules.
- `reference/visual-tokens.css` — CSS design tokens and reusable visual classes for HTML/Puppeteer scenes.
- `remotion/visualTheme.ts` — matching theme tokens for Remotion.
- `remotion/motion.ts` — deterministic, frame-driven animation helpers for Remotion.
- `INTEGRATION_PROMPT.md` — prompt to give Claude/Codex to integrate the system safely.

## Brand and output defaults
- Brand: Cinematic Reel Studio.
- Visual identity: cinematic red and gold, premium Vedic/astrology aesthetic.
- Language: Hindi (Devanagari) by default.
- Daily reel target: 45 seconds, 6–8 scenes, visual-first.
- Up to 1 minute: 9:16, 1080×1920.
- Above 1 minute: 16:9, 1920×1080.
- Keep all important content inside a safe area.

## Important integration note
This package is intentionally framework-light. The CSS reference is for HTML/Puppeteer rendering. The TypeScript helpers are for Remotion. Use only the part matching the renderer already used by each pipeline stage. Do not replace the existing renderer or rewrite `pool6/s19.py` / `pool6/s33.py` without first inspecting their current source and preserving their inputs, outputs, routes, and job format.

## License
The original files in this package are released under the MIT License. Third-party libraries, fonts, images, audio, and other assets keep their own licenses. See `LICENSE`.
