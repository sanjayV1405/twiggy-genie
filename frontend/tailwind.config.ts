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
        pearl: "#FAF8F5",
        graphite: "#171717",
        "graphite-muted": "#646464",
        ink: "#171717",
        "ink-muted": "#646464",
        coral: "#F95738",
        citrus: "#F59E0B",
        mint: "#15803D",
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
        card: "20px",
      },
      boxShadow: {
        glass: "0 4px 18px -6px rgba(23, 23, 23, 0.07)",
        "glass-hover": "0 16px 34px -14px rgba(23, 23, 23, 0.16)",
        accent: "0 8px 20px -6px rgba(249, 87, 56, 0.42)",
        mint: "0 8px 18px -6px rgba(21, 128, 61, 0.34)",
      },
    },
  },
  plugins: [],
};

export default config;
