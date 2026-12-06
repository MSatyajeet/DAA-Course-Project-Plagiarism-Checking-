/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#F0FDF4',
          100: '#DCFCE7',
          200: '#BBF7D0',
          300: '#86EFAC',
          400: '#4ADE80',
          500: '#10B981',
          600: '#059669',
          700: '#027E6F', // Grammarly-inspired forest emerald
          800: '#065F54',
          900: '#033B34',
          950: '#012420',
        },
        ink: {
          DEFAULT: '#191E24',
          muted: '#626D7A',
          subtle: '#9AA5B1',
          light: '#F8FAFB',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      boxShadow: {
        'subtle': '0 1px 3px rgba(0,0,0,0.04), 0 1px 2px rgba(0,0,0,0.03)',
        'card': '0 4px 20px -2px rgba(2, 126, 111, 0.05), 0 2px 6px -1px rgba(0, 0, 0, 0.04)',
        'card-hover': '0 10px 30px -4px rgba(2, 126, 111, 0.12), 0 4px 10px -2px rgba(0, 0, 0, 0.04)',
        'editor': '0 10px 40px -10px rgba(0, 30, 25, 0.08)',
      }
    },
  },
  plugins: [],
}
