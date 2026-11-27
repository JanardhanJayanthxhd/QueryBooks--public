import type { JSX } from 'react/jsx-runtime';
import { Navigate, Outlet } from 'react-router';

const ProtectedRoute = (): JSX.Element => {
    const isTokenAvailable = localStorage.getItem('access_token') !== null;

    if (!isTokenAvailable) {
        return <Navigate to="/auth/login" replace />;
    }

    return <Outlet />;
};

export default ProtectedRoute;
