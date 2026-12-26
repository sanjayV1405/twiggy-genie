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
        ink: "#0F172A",
        "ink-muted": "#475569",
        "mist-blue": "#EEF2FF",
        lavender: "#F3E8FF",
      },
      fontFamily: {
        sans: [
          "-apple-system",
          "BlinkMacSystemFont",
          "SF Pro Display",
          "Segoe UI",
          "system-ui",
          "sans-serif",
        ],
      },
      borderRadius: {
        card: "24px",
      },
      boxShadow: {
        glass:
          "0 12px 36px rgba(99, 102, 241, 0.10), 0 2px 8px rgba(15, 23, 42, 0.04)",
        "glass-hover":
          "0 18px 44px rgba(99, 102, 241, 0.16), 0 4px 12px rgba(15, 23, 42, 0.06)",
        accent: "0 10px 24px rgba(99, 102, 241, 0.28)",
      },
    },
  },
  plugins: [],
};

export default config;
