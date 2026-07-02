/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eeeeff",
          100: "#d5d4ff",
          200: "#b3b0ff",
          400: "#8b85ff",
          500: "#6c63ff",
          600: "#5a50e0",
          700: "#4840b8",
          900: "#1a1650",
        },
        pink: { 500: "#ff63b8", 400: "#ff85ca" },
        teal: { 400: "#63ffda", 300: "#8ffff0" },
        surface: {
          DEFAULT: "#0a0a0f",
          1: "#0f0f1a",
          2: "#141425",
          3: "#1a1a33",
        },
      },
      backgroundImage: {
        "gradient-radial": "radial-gradient(var(--tw-gradient-stops))",
        "gradient-brand": "linear-gradient(135deg, #6c63ff 0%, #ff63b8 50%, #63ffda 100%)",
        "gradient-card": "linear-gradient(135deg, rgba(108,99,255,0.1) 0%, rgba(255,99,184,0.05) 100%)",
        "grid-pattern": "linear-gradient(rgba(108,99,255,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(108,99,255,0.03) 1px, transparent 1px)",
      },
      boxShadow: {
        glass: "0 8px 32px rgba(0,0,0,0.4)",
        glow: "0 0 40px rgba(108,99,255,0.2), 0 0 80px rgba(108,99,255,0.08)",
        "glow-sm": "0 0 20px rgba(108,99,255,0.25)",
        "glow-pink": "0 0 30px rgba(255,99,184,0.2)",
      },
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "sans-serif"],
      },
      animation: {
        blob: "blob 8s ease-in-out infinite",
        "spin-slow": "spin 8s linear infinite",
        "pulse-slow": "pulse 4s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};
