import type { JSX } from 'react/jsx-runtime';
import useTheme from '../hooks/Theme';

export default function ThemeToggle({
    variant = 'default',
}: {
    variant?: 'default' | 'inverted';
}): JSX.Element {
    const { theme, toggleTheme } = useTheme();
    const nextTheme = theme === 'light' ? 'dark' : 'light';
    const themeClasses =
        variant === 'inverted'
            ? 'border-white/30 bg-white/10 text-white hover:bg-white/20'
            : 'border-app-border bg-app-surface text-app-text hover:bg-app-secondary';

    return (
        <button
            type="button"
            className={`inline-grid size-10 shrink-0 place-items-center rounded-full border transition hover:-rotate-6 ${themeClasses}`}
            onClick={toggleTheme}
            aria-label={`Switch to ${nextTheme} mode`}
            title={`Switch to ${nextTheme} mode`}
        >
            {theme === 'light' ? (
                <svg className="size-[18px] fill-none stroke-current stroke-[1.7]" viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M20.1 15.1A8.3 8.3 0 0 1 8.9 3.9 8.5 8.5 0 1 0 20.1 15.1Z" />
                </svg>
            ) : (
                <svg className="size-[18px] fill-none stroke-current stroke-[1.7]" viewBox="0 0 24 24" aria-hidden="true">
                    <circle cx="12" cy="12" r="4" />
                    <path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42" />
                </svg>
            )}
        </button>
    );
}
