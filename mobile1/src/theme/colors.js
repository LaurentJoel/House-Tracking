// DGI Cameroon Brand Colors — derived from the DGi logo
// Primary: Deep green (government / trust)
// Accent: Gold/Yellow (Cameroon flag)
// Danger: Red (Cameroon flag)

export const COLORS = {
  // Primary palette
  primary: '#006B3F',        // Deep green — main brand color
  primaryDark: '#004D2C',    // Darker green — headers, status bar
  primaryLight: '#E8F5E9',   // Light green tint — backgrounds
  primaryMuted: '#81C784',   // Muted green — disabled states

  // Accent / Secondary
  accent: '#D4A017',         // Gold/yellow — highlights, badges
  accentLight: '#FFF8E1',    // Light gold — accent backgrounds
  accentDark: '#B8860B',     // Dark gold — pressed states

  // Danger / Alerts
  danger: '#C62828',         // Deep red — errors, delete
  dangerLight: '#FFEBEE',    // Light red — error backgrounds

  // Success
  success: '#2E7D32',        // Green — success messages
  successLight: '#E8F5E9',   // Light success bg

  // Neutrals
  white: '#FFFFFF',
  background: '#F5F7FA',     // Cool gray background
  surface: '#FFFFFF',        // Card surfaces
  border: '#E0E0E0',         // Borders
  divider: '#EEEEEE',       // Dividers

  // Text
  textPrimary: '#1A1A2E',   // Near-black — main text
  textSecondary: '#5F6368',  // Gray — secondary text
  textMuted: '#9E9E9E',     // Light gray — placeholders
  textOnPrimary: '#FFFFFF',  // White text on primary bg
  textOnAccent: '#1A1A2E',  // Dark text on accent bg

  // Status colors
  statusPending: '#FF9800',
  statusVerified: '#4CAF50',
  statusRejected: '#F44336',
  statusDraft: '#9E9E9E',

  // Shadows
  shadow: '#000000',
};

export const SHADOWS = {
  small: {
    shadowColor: COLORS.shadow,
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.1,
    shadowRadius: 2,
    elevation: 2,
  },
  medium: {
    shadowColor: COLORS.shadow,
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.15,
    shadowRadius: 4,
    elevation: 4,
  },
  large: {
    shadowColor: COLORS.shadow,
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.2,
    shadowRadius: 8,
    elevation: 8,
  },
};

export const SPACING = {
  xs: 4,
  sm: 8,
  md: 16,
  lg: 24,
  xl: 32,
  xxl: 48,
};

export const RADIUS = {
  xs: 4,
  sm: 6,
  md: 12,
  lg: 16,
  xl: 24,
  full: 999,
};
