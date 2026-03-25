import i18next from 'i18next';

// Maps known backend error/message strings to i18n keys
const backendMessageMap = {
  'Incorrect email/username or password': 'apiMessages.invalidCredentials',
  'Incorrect username or password': 'apiMessages.invalidCredentials',
  'Username already registered': 'apiMessages.usernameExists',
  'Email already registered': 'apiMessages.emailExists',
  'User account is disabled': 'apiMessages.accountDisabled',
  'Invalid refresh token': 'apiMessages.invalidRefreshToken',
  'User not found or inactive': 'apiMessages.userNotFound',
  'Property not found': 'apiMessages.propertyNotFound',
  "You don't have permission to access this property": 'apiMessages.noPermission',
  'Polygon not found': 'apiMessages.polygonNotFound',
  'This polygon already has an associated property': 'apiMessages.polygonAlreadyUsed',
  "You don't have permission to update this property": 'apiMessages.noUpdatePermission',
  "You don't have permission to delete this property": 'apiMessages.noDeletePermission',
  "You don't have permission to upload photos for this property": 'apiMessages.noPhotoPermission',
};

// Partial match patterns for dynamic backend messages
const backendPatterns = [
  { pattern: /GPS location is \d+m from the property/i, key: 'apiMessages.photoTooFar' },
  { pattern: /missing GPS coordinates/i, key: 'apiMessages.photoNoGPS' },
  { pattern: /No matching polygon found/i, key: 'apiMessages.noPolygonFound' },
  { pattern: /deleted successfully/i, key: 'apiMessages.propertyDeleted' },
];

/**
 * Translates a backend API message to the current language.
 * Falls back to the original message if no mapping is found.
 */
export const translateBackendMessage = (message) => {
  if (!message) return i18next.t('apiMessages.unknownError');

  // Exact match
  const key = backendMessageMap[message];
  if (key) return i18next.t(key);

  // Partial/pattern match
  for (const { pattern, key: patternKey } of backendPatterns) {
    if (pattern.test(message)) return i18next.t(patternKey);
  }

  // No match — return original message
  return message;
};

/**
 * Translates a backend verification status to the current language.
 */
export const translateStatus = (status) => {
  if (!status) return i18next.t('status.pending');
  const key = `status.${status}`;
  const translated = i18next.t(key);
  // If i18next returns the key itself, it wasn't found — capitalize original
  return translated === key ? status.charAt(0).toUpperCase() + status.slice(1) : translated;
};

/**
 * Translates a backend building type to the current language.
 */
export const translateBuildingType = (type) => {
  if (!type) return '';
  const key = `buildingTypes.${type}`;
  const translated = i18next.t(key);
  return translated === key ? type : translated;
};
