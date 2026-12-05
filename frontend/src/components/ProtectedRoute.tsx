import { useEffect, useState } from 'react';
import type { JSX } from 'react/jsx-runtime';
import { Navigate, Outlet } from 'react-router';
import { getCurrentUser } from '../api/authRequests';
import useUser from '../hooks/User';

const ProtectedRoute = (): JSX.Element => {
    const isTokenAvailable = localStorage.getItem('access_token') !== null;
    const [isCheckingSession, setIsCheckingSession] = useState(
        !isTokenAvailable,
    );
    const [hasCookieSession, setHasCookieSession] = useState(false);
    const { setUser } = useUser();

    useEffect(() => {
        if (isTokenAvailable) return;

        let isCurrent = true;
        void getCurrentUser().then((result) => {
            if (!isCurrent) return;
            if (result.success) {
                setUser(result.user);
                setHasCookieSession(true);
            } else {
                setUser(null);
            }
            setIsCheckingSession(false);
        });

        return () => {
            isCurrent = false;
        };
    }, [isTokenAvailable, setUser]);

    if (isCheckingSession) {
        return (
            <main className="grid min-h-[50vh] place-items-center text-sm text-app-muted">
                Checking your session…
            </main>
        );
    }

    if (!isTokenAvailable && !hasCookieSession) {
        return <Navigate to="/auth/login" replace />;
    }

    return <Outlet />;
};

export default ProtectedRoute;
