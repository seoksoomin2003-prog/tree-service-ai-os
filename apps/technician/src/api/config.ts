import { Platform } from 'react-native';

// The API listens on port 4000 (see docker-compose.yml). A real device cannot reach
// "localhost", so set EXPO_PUBLIC_API_URL to the machine's LAN address or the deployed URL.
const DEFAULT_HOST = Platform.OS === 'android' ? '10.0.2.2' : 'localhost';

export const API_BASE_URL = (
  process.env.EXPO_PUBLIC_API_URL || `http://${DEFAULT_HOST}:4000/api/v1`
).replace(/\/+$/, '');
