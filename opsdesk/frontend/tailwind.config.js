/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['IBM Plex Mono', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'Monaco', 'Consolas', 'monospace'],
      },
      colors: {
        app: {
          bg: 'var(--ops-bg-app)',
          surface: 'var(--ops-bg-surface)',
          subtle: 'var(--ops-bg-subtle)',
          border: 'var(--ops-border)',
          'border-strong': 'var(--ops-border-strong)',
        },
        ink: {
          primary: 'var(--ops-text-primary)',
          secondary: 'var(--ops-text-secondary)',
          muted: 'var(--ops-text-muted)',
        },
        accent: {
          DEFAULT: 'var(--ops-accent)',
          hover: 'var(--ops-accent-hover)',
          tint: 'var(--ops-accent-tint)',
        },
        semantic: {
          'success-text': 'var(--ops-success-text)',
          'success-bg': 'var(--ops-success-bg)',
          'warning-text': 'var(--ops-warning-text)',
          'warning-bg': 'var(--ops-warning-bg)',
          'danger-text': 'var(--ops-danger-text)',
          'danger-bg': 'var(--ops-danger-bg)',
          'info-text': 'var(--ops-info-text)',
          'info-bg': 'var(--ops-info-bg)',
          'neutral-text': 'var(--ops-neutral-text)',
          'neutral-bg': 'var(--ops-neutral-bg)',
        },
        brand: {
          50: '#EAF1FF',
          100: '#D6E4FF',
          500: '#1F5FBF',
          600: '#1F5FBF',
          700: '#1A4F9E',
          900: '#1F2933',
        },
      },
      borderRadius: {
        control: '6px',
        panel: '8px',
      },
      spacing: {
        '1': '4px',
        '2': '8px',
        '3': '12px',
        '4': '16px',
        '6': '24px',
        '8': '32px',
      },
    },
  },
  plugins: [],
};
