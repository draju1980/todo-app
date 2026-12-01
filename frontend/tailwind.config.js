/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './app/**/*.{js,ts,jsx,tsx}',
    './pages/**/*.{js,ts,jsx,tsx}',
    './components/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      spacing: {
        'touch': '44px',
        'touch-sm': '40px',
      },
      minHeight: {
        'touch': '44px',
        'touch-sm': '40px',
      },
      minWidth: {
        'touch': '44px',
        'touch-sm': '40px',
      },
      screens: {
        'xs': '320px',
        'sm': '640px',
        'md': '768px',
        'lg': '1024px',
        'xl': '1280px',
        '2xl': '1536px',
      },
      fontSize: {
        'responsive-xs': ['clamp(0.75rem, 2vw, 0.875rem)', '1.25rem'],
        'responsive-sm': ['clamp(0.875rem, 2vw, 1rem)', '1.5rem'],
        'responsive-base': ['clamp(1rem, 2.5vw, 1.125rem)', '1.75rem'],
        'responsive-lg': ['clamp(1.125rem, 3vw, 1.25rem)', '2rem'],
        'responsive-xl': ['clamp(1.25rem, 4vw, 1.5rem)', '2.25rem'],
      },
    },
  },
  plugins: [],
}
