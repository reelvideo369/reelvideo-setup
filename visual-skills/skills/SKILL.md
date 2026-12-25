---
name: cinematic-reel-visual-system
description: Apply a consistent cinematic red-and-gold visual language, reusable layouts, typography, motion, and quality checks to Cinematic Reel Studio videos and reels.
license: MIT
---

# Cinematic Reel Studio Visual System

## 1. Mission
Create visually consistent, premium, cinematic Cinematic Reel Studio videos. Treat this file and the accompanying reference files as the visual source of truth. Do not improvise a new design system for every video.

## 2. Brand identity
- Primary palette: deep crimson, ruby red, antique gold, warm ivory, near-black.
- Suggested CSS tokens are defined in `reference/visual-tokens.css`; matching TypeScript tokens are in `remotion/visualTheme.ts`.
- Use gold for emphasis, dividers, numerals, sacred geometry accents, and key highlights—not for every text element.
- Use red/near-black for depth and cinematic contrast.
- Avoid random palette changes between scenes.
- Use premium lighting: controlled gold rim light, soft bloom, subtle particles, and layered depth. Do not overuse glow, flares, or particles.

## 3. Typography
- Use a locally installed Devanagari font, preferably Noto Sans Devanagari or another verified Devanagari font.
- Use one display style for headlines and one readable style for body copy.
- Render text as real text in the renderer; do not bake critical Hindi text into generated images.
- Keep headlines short. Break long Hindi phrases into balanced lines.
- Never stretch text to fit. Measure or wrap it and reduce font size only within the defined scale.
- Check matras, conjuncts, punctuation, and clipping in rendered frames.

## 4. Layout selection rules
Choose a layout based on the content, not by habit:
- Hook / bold claim: cinematic hero composition with one focal subject and a short headline.
- 2–4 facts: structured cards with consistent spacing and clear hierarchy.
- A process / sequence: numbered steps or a progress-led timeline.
- Mobile app / website demonstration: phone or browser frame; keep UI readable and do not invent interface details.
- One central concept, deity, planet, object, or symbol: centerpiece prop with restrained supporting labels.
- Comparison: split-screen or before/after composition with equal visual weight.
- Listicle: numbered cards; keep the same number treatment throughout.
- Closing / CTA: brand lockup, concise CTA, and optional website address.
Do not force every scene into a card. Vary composition while preserving the same brand system.

## 5. Scene rhythm
For a 45-second reel, target 6–8 scenes:
1. Hook: establish the question or promise immediately.
2. Context: explain why the subject matters.
3–6. Main points: one key idea per scene.
7. Practical takeaway or summary.
8. CTA / brand close (if the script needs it).
Scene durations must be driven by narration and remain readable. Avoid arbitrary rapid cuts that make Hindi text difficult to read.

## 6. Motion language
- Use smooth, intentional motion: gentle scale-in, short directional reveal, parallax, masked text reveal, restrained orbit, and soft light sweep.
- Use spring motion for entrances only when it supports the subject; prefer low-bounce, premium movement.
- Stagger related elements consistently.
- Use a single dominant motion per scene; secondary motion should be subtle.
- Avoid constant floating, excessive zoom, random shaking, and decorative movement behind dense text.
- For Remotion, every animation must be driven by frame number (`useCurrentFrame`, `interpolate`, `spring`). Do not use CSS transitions, CSS keyframes, timers, `requestAnimationFrame`, `Date.now`, or `Math.random` for rendered motion.
- For HTML/Puppeteer, expose a deterministic `render(t)` function and set every animated property from `t`. Do not depend on browser wall-clock time or CSS animations.

## 7. Depth and Neo-3D treatment
Use layered depth rather than applying a generic “3D” filter:
- Foreground: one hero object, title, or focal graphic.
- Midground: cards, symbols, secondary props, or labels.
- Background: gradient, subtle texture, perspective grid, or low-contrast geometry.
- Add believable shadow direction and restrained rim lighting.
- Use perspective only when it clarifies the composition.
- Keep text flat, sharp, and legible; do not tilt long Hindi paragraphs in 3D.
- Avoid competing focal objects and excessive bevels.

## 8. Safe area and crop protection
- For 9:16, reserve approximately 12% left/right and 12–15% top/bottom as the baseline safe margin; allow extra room for platform UI and captions where needed.
- Keep logos, faces, headlines, key objects, and CTA within the safe area.
- Backgrounds may extend to the edges; important content must not.
- Inspect all four edges and corners in preview frames.
- For 16:9, keep titles and critical objects away from the outer 5–8% and respect any platform overlays.

## 9. Content and factual integrity
- Do not invent astrological facts, quotations, dates, statistics, testimonials, or claims.
- Preserve user-supplied wording, names, URLs, and figures exactly unless asked to edit them.
- Separate traditional belief / interpretation from scientifically established fact.
- Do not add text to an image unless the scene brief explicitly requires it.
- No fake logos, UI, citations, or website addresses.

## 10. Audio
- Keep narration intelligible and dominant.
- Background music should sit below speech; duck it during narration.
- Fade music in and out smoothly.
- Avoid abrupt audio cuts and clipping.
- Use only audio assets with a verified license or assets created for the project.

## 11. Reusable quality checklist
Before final render:
- Brand palette and typography are consistent across all scenes.
- Each scene has one clear focal point.
- Layout choice matches the content.
- Hindi text is accurate, joined correctly, and fully visible.
- No important content touches the frame edge.
- Motion is deterministic and frame-driven.
- Scene timings add up to the exact video duration.
- Narration is audible and synchronized.
- No black/transparent frames or missing assets.
- Render a still from every scene and inspect it before the full export.
- Verify resolution, frame rate, duration, codec, and audio stream with ffprobe.

## 12. Renderer-specific rules
### HTML / Puppeteer
- Use `reference/visual-tokens.css`.
- Render at the exact output dimensions.
- Implement `window.render(t)` (or the existing pipeline's equivalent) so all scene states are deterministic at time `t`.
- Do not introduce CSS animations or transitions in captured frames.
- Keep existing asset loading, frame naming, capture order, and FFmpeg encoding behavior intact.

### Remotion
- Use `remotion/visualTheme.ts` and `remotion/motion.ts`.
- Use `useCurrentFrame()` and Remotion's `interpolate` / `spring`.
- Use local assets via `staticFile`.
- Use `<Img>` rather than plain `<img>`.
- Run `npx tsc --noEmit`, render scene stills, then full render.

## 13. Integration safety
Before editing any existing pipeline:
1. Read the complete current source and identify its actual renderer and function boundaries.
2. Record the current CLI/API inputs, outputs, folder paths, job schema, and environment variables.
3. Make a backup or a Git commit.
4. Add the design system as a separate import/reference layer.
5. Preserve backward compatibility and existing output behavior.
6. Run existing tests before and after the change.
7. Do not claim integration is complete until a real render has been inspected.
