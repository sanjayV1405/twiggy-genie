import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/context/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: "#C94B4B",
        "brand-deep": "#A93636",
        blush: "#F6E8E6",
        pearl: "#F8F7F5",
        line: "#EAE6E3",
        success: "#27865B",
        graphite: "#292929",
        "graphite-muted": "#777777",
        ink: "#292929",
        "ink-muted": "#777777",
        coral: "#C94B4B",
        mint: "#27865B",
      },
      fontFamily: {
        sans: [
          "-apple-system",
          "BlinkMacSystemFont",
          "SF Pro Display",
          "Segoe UI",
          "Roboto",
          "system-ui",
          "sans-serif",
        ],
      },
      borderRadius: {
        card: "18px",
      },
      boxShadow: {
        glass: "0 2px 10px -4px rgba(41, 41, 41, 0.06)",
        "glass-hover": "0 12px 26px -12px rgba(41, 41, 41, 0.14)",
        accent: "0 6px 16px -6px rgba(201, 75, 75, 0.42)",
        mint: "0 6px 16px -6px rgba(39, 134, 91, 0.34)",
      },
    },
  },
  plugins: [],
};

export default config;
