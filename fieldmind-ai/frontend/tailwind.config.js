/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#0b1020", panel: "#131a2e", panel2: "#1b2440", line: "#273354",
        accent: "#4f8cff", accent2: "#7c5cff", good: "#28c98b", warn: "#ffb020", bad: "#ff5d6c",
        muted: "#9aa7c4",
      },
    },
  },
  plugins: [],
};
