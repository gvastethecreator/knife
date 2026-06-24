/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        knife: {
          bg: '#1f2024',
          top: '#242529',
          sidebar: '#232428',
          panel: '#2b2d33',
          line: 'rgba(255,255,255,0.10)',
          lineSoft: 'rgba(255,255,255,0.08)',
          lineStrong: 'rgba(255,255,255,0.15)',
          controlSubtle: 'rgba(255,255,255,0.025)',
          control: 'rgba(255,255,255,0.045)',
          controlHover: 'rgba(255,255,255,0.075)',
          controlStrong: 'rgba(255,255,255,0.065)',
          input: 'rgba(10,10,12,0.35)',
          media: 'rgba(255,255,255,0.10)',
        },
        sage: {
          200: '#d8f2c8',
          300: '#b7dd9d',
          400: '#8fbe6a',
          500: '#6ea04f',
        },
      },
      boxShadow: {
        glow: '0 0 0 1px rgba(255,255,255,0.06), 0 18px 60px rgba(0,0,0,0.32)',
      },
    },
  },
  plugins: [],
};
