# Integration prompt for Claude / Codex

You are working in the existing Cinematic Reel Studio video workspace at `~/reel-video`.

Integrate the attached `cinematic-reel-visual-skills` package as a reusable visual system for the existing `pool6/s19.py` and `pool6/s33.py` pipeline. Do not assume what either file does: inspect the complete current source first.

## Required workflow
1. Inspect `pool6/s19.py`, `pool6/s33.py`, all modules they import, the current HTML/JS templates, and the actual render path.
2. Identify which stage uses HTML/Puppeteer, which uses Remotion (if any), and which code owns layout, animation, capture, encoding, and output.
3. Record existing CLI/API arguments, environment variables, job schema, folder paths, output names, and compatibility constraints.
4. Back up the original files before editing. Do not overwrite or remove existing user assets.
5. Add the skill/reference files in a dedicated folder such as `~/reel-video/skills/cinematic-reel-visual-system/`.
6. For HTML/Puppeteer scenes, import `reference/visual-tokens.css`. Ensure every animated property is set by the existing deterministic frame/time render function. Do not add CSS transitions or `@keyframes` to captured video frames.
7. For Remotion scenes, import `remotion/visualTheme.ts` and `remotion/motion.ts`. Use frame-driven Remotion APIs only.
8. Centralize design tokens. Remove duplicated hard-coded visual values only where doing so is safe and behavior-preserving.
9. Preserve the current render engine, voice generation, music, job queue, API routes, LAN behavior, file naming, output paths, and video encoding unless a change is explicitly required and justified.
10. Add a small style-reference/demo scene that demonstrates: red/gold cinematic background, Hindi headline, gold accent rule, one premium card, and a restrained entrance animation.
11. Run existing tests, then render a short sample. Inspect at least one frame from each scene and verify Hindi text and safe margins.
12. Verify output with `ffprobe`: resolution, aspect ratio, frame rate, duration, codec, and audio stream.
13. Report exactly which files changed, backup locations, tests run, render path, and any remaining issue.

## Visual requirements
- Cinematic Reel Studio cinematic red and gold; premium Vedic aesthetic.
- Hindi Devanagari text by default; use locally available Devanagari font.
- One clear focal point per scene; choose layout by content rather than forcing all scenes into cards.
- Use hero compositions, cards, phone/browser frames, numbered steps, comparison layouts, and centerpiece props only when appropriate.
- Restrained Neo-3D depth: foreground/midground/background, subtle rim light, believable shadows, controlled particles.
- Keep all important content inside safe margins.
- Avoid unreadable text, overused glow, random movement, and generic template repetition.
- For 45-second daily reels, target 6–8 scenes. Keep narration and scene duration synchronized.

## Hard constraints
- Do not rewrite the pipeline from scratch.
- Do not add a new runtime dependency unless the existing code proves it is necessary.
- Do not download fonts or assets from the internet; use the locally installed Devanagari font and existing assets.
- Do not change the output aspect-ratio policy: up to 1 minute = 1080×1920 (9:16); above 1 minute = 1920×1080 (16:9).
- Do not use wall-clock animation, random values, CSS animations, or CSS transitions in frame capture.
- Do not claim success without a completed render and inspection.
- If a requested integration point is not present, document that fact and make the smallest safe adaptation rather than inventing a module.

At the end, provide a concise change report and the exact command to render a test reel.
