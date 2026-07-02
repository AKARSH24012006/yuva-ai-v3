import axios from "axios";

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1",
  headers: { "Content-Type": "application/json" },
});

// Attach the JWT on every request once the user is logged in.
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("yuva_access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// A 401 anywhere means the token is gone/expired — bounce to login rather
// than letting every page handle this individually.
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("yuva_access_token");
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);
