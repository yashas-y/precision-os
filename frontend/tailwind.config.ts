import type { Config } from "tailwindcss";

/**
 * PrecisionOS design tokens — dark-first clinical UI.
 * Chart/status colors are CVD-validated against the card surface (#14161c).
 */
const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#0d0e12",        // page plane
        surface: "#14161c",   // cards / chart surface
        raised: "#1a1d25",    // hover / inputs
        edge: "rgba(255,255,255,0.08)",
        ink: { DEFAULT: "#f2f4f8", secondary: "#a7aebc", muted: "#7c8494" },
        accent: { DEFAULT: "#3987e5", soft: "rgba(57,135,229,0.14)" },
        good: "#0ca30c",
        warn: "#fab219",
        serious: "#ec835a",
        critical: "#d03b3b",
        series: { 1: "#3987e5", 2: "#199e70", 3: "#c98500", 4: "#9085e9", 5: "#e66767" },
      },
      fontFamily: {
        sans: ['"Inter"', "system-ui", "-apple-system", '"Segoe UI"', "sans-serif"],
      },
      borderRadius: { xl: "0.875rem", "2xl": "1.125rem" },
    },
  },
  plugins: [],
};
export default config;
