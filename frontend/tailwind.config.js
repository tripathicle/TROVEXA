/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#141a1f",
        paper: "#f7f5f0",
        brand: {
          50: "#edfaf6",
          100: "#d3f3e9",
          200: "#a9e7d6",
          300: "#74d4bd",
          400: "#3db99f",
          500: "#1f9d85",
          600: "#157e6c",
          700: "#146557",
          800: "#145148",
          900: "#13433c",
        },
        ember: {
          400: "#e8a35c",
          500: "#d9853b",
          600: "#bd6727",
        },
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        display: ["Georgia", "Cambria", "serif"],
      },
      boxShadow: {
        card: "0 18px 40px -24px rgba(20, 26, 31, 0.35)",
      },
    },
  },
  plugins: [],
};
