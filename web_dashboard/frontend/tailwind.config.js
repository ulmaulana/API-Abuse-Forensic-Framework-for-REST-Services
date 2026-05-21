/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#17202A",
        muted: "#65717E",
        line: "#D9E1E8",
        canvas: "#F6F8FA",
        panel: "#FFFFFF",
        teal: "#0F766E",
        coral: "#C2410C",
        amber: "#B7791F",
        blue: "#2563EB",
        violet: "#6D28D9",
      },
      boxShadow: {
        panel: "0 16px 40px rgba(23, 32, 42, 0.08)",
      },
    },
  },
  plugins: [],
};

