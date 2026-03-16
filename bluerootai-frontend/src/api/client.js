// Enhanced API client for Flask backend with retry logic and better error handling
import axios from 'axios';

export const API_BASE_URL = import.meta.env.VITE_API_BASE || 'http://http://10.15.178.223:4747';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 10000,
});

// Add request interceptor for logging
api.interceptors.request.use(
  (config) => {
    console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`);
    return config;
  },
  (error) => {
    console.error('[API] Request error:', error);
    return Promise.reject(error);
  }
);

// Add response interceptor for error handling
api.interceptors.response.use(
  (response) => {
    console.log(`[API] ${response.status} ${response.config.url}`);
    return response;
  },
  (error) => {
    console.error(`[API] ${error.response?.status || 'Network'} error:`, error.message);
    return Promise.reject(error);
  }
);

// Retry logic for failed requests
async function retryRequest(requestFn, maxRetries = 3, delay = 1000) {
  for (let i = 0; i < maxRetries; i++) {
    try {
      return await requestFn();
    } catch (error) {
      if (i === maxRetries - 1) throw error;
      console.log(`[API] Retry ${i + 1}/${maxRetries} after ${delay}ms`);
      await new Promise(resolve => setTimeout(resolve, delay));
      delay *= 2; // Exponential backoff
    }
  }
}

export async function getSensors() {
  try {
    console.log('[API] Fetching sensors from:', API_BASE_URL + '/api/sensors');
    const response = await retryRequest(() => api.get('/api/sensors'));
    console.log('[API] Response:', response.data);
    return response.data;
  } catch (error) {
    console.error('[API] Error fetching sensor data:', error);
    console.error('[API] Error response:', error.response?.data);
    console.error('[API] Error status:', error.response?.status);
    return { 
      ph: null, 
      tds: null, 
      turb: null, 
      temp: null, 
      error: error.response?.data?.error || error.message 
    };
  }
}

// Individual sensor functions for granular control
export async function getTemperature() {
  try {
    const { data } = await retryRequest(() => api.get('/api/temperature'));
    return data;
  } catch (error) {
    console.error('[API] Error fetching temperature:', error);
    return { temperature: null, error: error.message };
  }
}

export async function getPH() {
  try {
    const { data } = await retryRequest(() => api.get('/api/ph'));
    return data;
  } catch (error) {
    console.error('[API] Error fetching pH:', error);
    return { ph: null, error: error.message };
  }
}

export async function getTDS() {
  try {
    const { data } = await retryRequest(() => api.get('/api/tds'));
    return data;
  } catch (error) {
    console.error('[API] Error fetching TDS:', error);
    return { tds: null, error: error.message };
  }
}

export async function getTurbidity() {
  try {
    const { data } = await retryRequest(() => api.get('/api/turbidity'));
    return data;
  } catch (error) {
    console.error('[API] Error fetching turbidity:', error);
    return { turbidity: null, error: error.message };
  }
}

export async function getControlState() {
  try {
    const { data } = await retryRequest(() => api.get('/api/control/state'));
    return data;
  } catch (error) {
    console.error('[API] Error fetching control state:', error);
    return { pump: false, valve: false, error: error.message };
  }
}

export async function setPump(on) {
  try {
    const { data } = await retryRequest(() => 
      api.post('/api/control/pump', { on: Boolean(on) })
    );
    return data;
  } catch (error) {
    console.error('[API] Error setting pump:', error);
    // Don't retry 429 (cooldown) errors
    if (error.response?.status === 429) {
      throw error;
    }
    throw error;
  }
}

export async function setValve(on) {
  try {
    const { data } = await retryRequest(() => 
      api.post('/api/control/valve', { on: Boolean(on) })
    );
    return data;
  } catch (error) {
    console.error('[API] Error setting valve:', error);
    throw error;
  }
}

// Health check function
export async function healthCheck() {
  try {
    const response = await api.get('/api/sensors');
    return response.status === 200;
  } catch (error) {
    console.error('[API] Health check failed:', error);
    return false;
  }
}