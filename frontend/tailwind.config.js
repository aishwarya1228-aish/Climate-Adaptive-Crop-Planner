/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        forest: "#173F35",
        botanical: "#244F43",
        sage: "#A5B9A1",
        olive: "#777F52",
        ivory: "#F7F6F0",
        stone: "#E9E8DF",
        charcoal: "#252C29",
        gold: "#B69A61",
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
