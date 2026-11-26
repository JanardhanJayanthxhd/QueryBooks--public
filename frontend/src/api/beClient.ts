import axios from 'axios';

const backendAPIInstance = axios.create({
    baseURL: import.meta.env.VITE_BACKEND_URL,
    timeout: 5000,
});

backendAPIInstance.interceptors.request.use((config) => {
    const token: string | null = localStorage.getItem('access_token');
    if (token) {
        config.headers.set('Authentication', `Bearer ${token}`);
    }
    return config;
});

export default backendAPIInstance;
