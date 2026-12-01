import type { JSX } from 'react/jsx-runtime';
import { useLocation } from 'react-router';

export default function Footer(): JSX.Element {
    const location = useLocation();
    if (location.pathname.startsWith('/auth/')) {
        return <></>;
    }

    function getCurrentYear(): number {
        return new Date().getFullYear();
    }

    return (
        <footer className="min-h-9 border-t border-app-border px-6 py-2 text-center text-xs text-app-muted/70">
            QueryBooks © {getCurrentYear()}
        </footer>
    );
}
