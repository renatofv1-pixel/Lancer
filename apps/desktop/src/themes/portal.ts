import { EMOJI_FALLBACK, THAI_SANS_FALLBACK } from './font-stacks'
import type { DesktopTheme } from './types'

// Lancer brand palette (assets/brand/BRAND.md): navy and white, mist for the secondary light
// surface, steel for focus on light. Steel fails 4.5:1 on navy, so dark mode reads in steel-light.
export const portalTheme: DesktopTheme = {
  name: 'portal',
  label: 'Lancer',
  description: 'Lancer navy, white and steel',
  colors: {
    background: '#ffffff',
    foreground: '#0b1b3a',
    card: '#f8fafc',
    cardForeground: '#0b1b3a',
    muted: '#f2f5fa',
    mutedForeground: '#4a5a7a',
    popover: '#ffffff',
    popoverForeground: '#0b1b3a',
    primary: '#0b1b3a',
    primaryForeground: '#ffffff',
    secondary: '#e8edf6',
    secondaryForeground: '#182d57',
    accent: '#eaeff7',
    accentForeground: '#0b1b3a',
    border: '#d9e0ec',
    input: '#c2ccde',
    ring: '#3b5584',
    destructive: '#b3293d',
    destructiveForeground: '#ffffff',
    sidebarBackground: '#f2f5fa',
    sidebarBorder: '#d9e0ec',
    userBubble: '#f2f5fa',
    userBubbleBorder: '#d9e0ec'
  },
  darkColors: {
    background: '#0b1b3a',
    foreground: '#ffffff',
    card: '#182d57',
    cardForeground: '#ffffff',
    muted: '#13244a',
    mutedForeground: '#b4c2de',
    popover: '#182d57',
    popoverForeground: '#ffffff',
    primary: '#8fa8d6',
    primaryForeground: '#061024',
    secondary: '#1f365f',
    secondaryForeground: '#ffffff',
    accent: '#213a66',
    accentForeground: '#ffffff',
    border: '#263b66',
    input: '#3b5584',
    ring: '#8fa8d6',
    destructive: '#f0949e',
    destructiveForeground: '#061024',
    sidebarBackground: '#061024',
    sidebarBorder: '#182d57',
    userBubble: '#182d57',
    userBubbleBorder: '#182d57'
  },
  typography: {
    fontSans: `"Inter", ${THAI_SANS_FALLBACK}, system-ui, sans-serif, ${EMOJI_FALLBACK}`,
    fontUrl: '',
    lineHeight: '1.5',
    letterSpacing: '0'
  },
  // Palette surfaces only; brand marks and the flat-overlay look belong to the redesigned shell
  // (app/redesign/tokens/color.css), so they follow the shell rather than this skin.
  // `--portal-skin-window` is the redesigned shell's window canvas (rails and band): navy-deep in
  // dark, mist in light. The panels are derived from it and from the background above (the stage).
  // Nothing outside the redesign reads it.
  customCSS: `
    :root {
      --ui-bg-chrome: var(--theme-background-seed);
      --ui-bg-elevated: var(--theme-elevated-seed);
      --portal-skin-window: #f2f5fa;
    }
    :root.dark {
      --portal-skin-window: #061024;
    }
  `
}
