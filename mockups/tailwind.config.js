/** Tailwind config for the static mockup only (not the app). */
module.exports = {
  content: ['./index.html'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        bg: '#08080a',
        panel: '#0f0f12',
        panel2: '#141418',
        line: '#222228',
        ink: '#ececf1',
        muted: '#8a8a96',
        accent: '#7c5cff',
        accent2: '#a78bfa',
        idea: '#71717a',
        recorded: '#3b82f6',
        editing: '#f59e0b',
        ready: '#10b981',
        published: '#8b5cf6',
      },
      borderRadius: { xl2: '14px' },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
