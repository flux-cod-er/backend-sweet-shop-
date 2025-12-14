import axios from 'axios';
import { jwtDecode } from 'jwt-decode';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export const setAuthToken = (token) => {
  if (token) {
    localStorage.setItem('token', token);
    axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
  } else {
    localStorage.removeItem('token');
    delete axios.defaults.headers.common['Authorization'];
  }
};

export const getAuthToken = () => {
  return localStorage.getItem('token');
};

export const isTokenValid = (token) => {
  if (!token) return false;
  try {
    const decoded = jwtDecode(token);
    return decoded.exp * 1000 > Date.now();
  } catch (error) {
    return false;
  }
};

export const getCurrentUser = () => {
  const token = getAuthToken();
  if (token && isTokenValid(token)) {
    return jwtDecode(token);
  }
  return null;
};

export const login = async (email, password) => {
  const response = await axios.post(`${API}/auth/login`, null, {
    params: { email, password }
  });
  const token = response.data.access_token;
  setAuthToken(token);
  return token;
};

export const register = async (name, email, password) => {
  const response = await axios.post(`${API}/auth/register`, {
    name,
    email,
    password
  });
  return response.data;
};

export const logout = () => {
  setAuthToken(null);
  window.location.href = '/';
};

// Initialize axios with token on app load
const token = getAuthToken();
if (token && isTokenValid(token)) {
  axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
}
