/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#f3eee6",
        ink: "#1c1917",
        muted: "#5e564e",
        line: "#e3d8c9",
        teal: {
          DEFAULT: "#0f5f5c",
          dark: "#0c3f3d",
          soft: "#e4f3f1",
        },
        coral: {
          DEFAULT: "#a33c24",
          dark: "#862f1c",
        },
      },
      fontFamily: {
        sans: ["Outfit", "Segoe UI", "sans-serif"],
        display: ["Fraunces", "Georgia", "serif"],
      },
      boxShadow: {
        card: "0 16px 40px rgba(48, 32, 18, 0.08)",
      },
    },
  },
  plugins: [],
};
