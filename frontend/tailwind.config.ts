import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          DEFAULT: "#1D4ED8",
          hover: "#1E40AF",
          soft: "#EFF6FF",
        },
        surface: "#F8FAFC",
        ink: {
          DEFAULT: "#0F172A",
          muted: "#64748B",
        },
        line: "#E2E8F0",
        rubric: {
          DEFAULT: "#D97706",
          bg: "#FFFBEB",
        },
        danger: {
          DEFAULT: "#DC2626",
          bg: "#FEF2F2",
        },
      },
      fontFamily: {
        khmer: ["var(--font-kantumruy)", "Noto Sans Khmer", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;