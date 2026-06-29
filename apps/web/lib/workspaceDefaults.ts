export const countryDefaults = {
  'United States': {
    language: 'en',
    currency: 'USD',
    timezone: 'America/New_York',
    date_format: 'MM/DD/YYYY',
    measurement_units: 'imperial',
  },
  Canada: {
    language: 'en',
    currency: 'CAD',
    timezone: 'America/Chicago',
    date_format: 'YYYY-MM-DD',
    measurement_units: 'metric',
  },
  Australia: {
    language: 'en',
    currency: 'AUD',
    timezone: 'Australia/Sydney',
    date_format: 'DD/MM/YYYY',
    measurement_units: 'metric',
  },
  'United Kingdom': {
    language: 'en',
    currency: 'GBP',
    timezone: 'Europe/London',
    date_format: 'DD/MM/YYYY',
    measurement_units: 'metric',
  },
} as const;

export const supportedCountries = Object.keys(countryDefaults);

export const supportedLanguages = [
  { value: 'en', label: 'English' },
  { value: 'ko', label: '한국어' },
  { value: 'ja', label: '日本語' },
  { value: 'zh', label: '简体中文' },
  { value: 'es', label: 'Español' },
  { value: 'fr', label: 'Français' },
  { value: 'de', label: 'Deutsch' },
];

export const supportedCurrencies = ['USD', 'CAD', 'AUD', 'GBP'];

export const supportedTimezones = [
  'America/New_York',
  'America/Chicago',
  'America/Los_Angeles',
  'Australia/Sydney',
  'Europe/London',
];

export const supportedDateFormats = [
  'MM/DD/YYYY',
  'DD/MM/YYYY',
  'YYYY-MM-DD',
];

export const supportedMeasurementUnits = [
  { value: 'imperial', label: 'Imperial (ft, lbs, gal)' },
  { value: 'metric', label: 'Metric (m, kg, L)' },
];

export type SupportedCountry = keyof typeof countryDefaults;
