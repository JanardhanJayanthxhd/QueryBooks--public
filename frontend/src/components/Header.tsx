import { Link, useLocation, useNavigate } from 'react-router';
import type { JSX } from 'react/jsx-runtime';
import { useEffect, useState } from 'react';
import useUser from '../hooks/User';
import ThemeToggle from './ThemeToggle';
import bookIcon from '../../assets/icons/book_main.png';
import { buttonOutline, buttonPrimary } from '../styles';

export default function Header(): JSX.Element {
    const { user, setUser } = useUser();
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

    function logout() {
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
                className={`flex w-full items-center justify-between px-4 transition-all duration-200 sm:px-7 lg:px-[5vw] ${isScrolled ? 'min-h-[62px] lg:px-[4vw]' : 'min-h-[68px] sm:min-h-[84px]'}`}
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
                    <Link to="/" className="text-sm text-app-text transition hover:text-app-primary max-sm:text-xs">
                        Home
                    </Link>
                    {isAuthenticated ? (
                        <>
                            <Link to="/library" className="text-sm text-app-text transition hover:text-app-primary max-sm:text-xs">
                                Library
                            </Link>
                            <span className="hidden max-w-40 truncate text-sm text-app-muted sm:inline">
                                {user.name}
                            </span>
                            <button
                                type="button"
                                className={`${buttonOutline} min-h-9 px-3 text-xs sm:min-h-10 sm:px-4 sm:text-sm`}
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
