export const crsTheme = {
  colors: {
    red950: "#25070d",
    red900: "#3b0912",
    red800: "#650d1d",
    red700: "#8f1428",
    red600: "#b51f35",
    gold700: "#9b6818",
    gold600: "#bd8424",
    gold500: "#d6a33c",
    gold300: "#f0d28a",
    ivory: "#fff4dc",
    muted: "#d9c7b4",
    ink: "#10090b",
  },
  fonts: {
    display: '"Noto Sans Devanagari", "Nirmala UI", sans-serif',
    body: '"Noto Sans Devanagari", "Nirmala UI", sans-serif',
  },
  radius: { sm: 14, md: 24, lg: 34 },
  spacing: { 1: 8, 2: 16, 3: 24, 4: 36, 5: 52 },
  safeArea: { left: "12%", right: "12%", top: "12%", bottom: "14%" },
} as const;

export const crsBackground = {
  background:
    `radial-gradient(ellipse at 50% 34%, rgba(143,20,40,.72), transparent 55%), ` +
    `linear-gradient(145deg, ${crsTheme.colors.red950}, ${crsTheme.colors.ink} 78%)`,
} as const;
