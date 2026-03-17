/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      boxShadow: {
        glow: '0 0 0 1px rgba(34,197,94,0.2), 0 18px 60px rgba(0,0,0,0.45)',
      },
    },
  },
  plugins: [],
};
