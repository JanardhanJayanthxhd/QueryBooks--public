import { Link, useLocation, useNavigate } from 'react-router';
import type { JSX } from 'react/jsx-runtime';
import { useEffect, useState } from 'react';
import useUser from '../hooks/User';
import useNotifications from '../hooks/Notifications';
import { logoutUser } from '../api/authRequests';
import ThemeToggle from './ThemeToggle';
import bookIcon from '../../assets/icons/book_main.png';
import { buttonPrimary } from '../styles';

export default function Header(): JSX.Element {
    const { user, setUser } = useUser();
    const { notify } = useNotifications();
    const navigate = useNavigate();
    const location = useLocation();
    const [isScrolled, setIsScrolled] = useState(false);
    const isAuthenticated = user !== null;
    const showGetStarted = location.pathname !== '/';

    useEffect(() => {
        const updateScrollState = () => setIsScrolled(window.scrollY > 24);
        updateScrollState();
        window.addEventListener('scroll', updateScrollState, { passive: true });
        return () => window.removeEventListener('scroll', updateScrollState);
    }, []);

    async function logout() {
        const result = await logoutUser();
        if (!result.success) {
            notify(result.error ?? 'Could not log out. Please try again.');
            return;
        }
        localStorage.removeItem('access_token');
        setUser(null);
        navigate('/', { replace: true });
    }

    if (location.pathname.startsWith('/auth/')) {
        return <></>;
    }

    return (
        <header className="sticky top-0 z-20 w-full border-b border-app-border bg-app-background/95 backdrop-blur-xl">
            <nav
                className={`mx-auto flex w-full max-w-[1440px] items-center justify-between px-4 transition-all duration-200 sm:px-7 ${isScrolled ? 'min-h-[62px] lg:px-10' : 'min-h-[68px] sm:min-h-[84px] lg:px-12'}`}
                aria-label="Main navigation"
            >
                <Link
                    to="/"
                    className="inline-flex size-10 items-center justify-center sm:size-[46px]"
                    aria-label="QueryBooks home"
                >
                    <img className="size-10 object-contain sm:size-11" src={bookIcon} alt="" />
                </Link>
                <div className="flex items-center gap-3 sm:gap-5 lg:gap-7">
                    {isAuthenticated ? (
                        <>
                            <span className="hidden max-w-40 truncate text-sm text-app-muted sm:inline">
                                {user.name}
                            </span>
                            <Link to="/library" className="text-sm text-app-text transition hover:text-app-primary max-sm:text-xs">
                                Library
                            </Link>
                            <Link to="/account" className="text-sm text-app-text transition hover:text-app-primary max-sm:text-xs">
                                Account
                            </Link>
                            <button
                                type="button"
                                className="cursor-pointer border-0 bg-transparent p-0 text-sm text-app-text transition hover:text-app-primary max-sm:text-xs"
                                onClick={logout}
                            >
                                Log out
                            </button>
                        </>
                    ) : (
                        <>
                            <Link to="/auth/login" className="text-sm text-app-text transition hover:text-app-primary max-sm:text-xs">
                                Log in
                            </Link>
                            {showGetStarted && (
                                <Link
                                    to="/auth/register"
                                    className={`${buttonPrimary} min-h-9 px-3 text-xs sm:min-h-10 sm:px-4 sm:text-sm`}
                                >
                                    Get started
                                </Link>
                            )}
                        </>
                    )}
                    <ThemeToggle />
                </div>
            </nav>
        </header>
    );
}
