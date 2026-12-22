/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        forest: "#0B6B4F",
        botanical: "#0B8457",
        sage: "#A7F3C5",
        olive: "#65A30D",
        ivory: "#F4FFF7",
        stone: "#D9F2E3",
        charcoal: "#1F2A24",
        gold: "#E8A317",
      },
      fontFamily: {
        heading: ["'Plus Jakarta Sans'", "sans-serif"],
        body: ["Inter", "sans-serif"],
        tamil: ["'Noto Sans Tamil'", "sans-serif"],
        mono: ["'JetBrains Mono'", "monospace"],
      },
    },
  },
  plugins: [],
};
