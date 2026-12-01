import { useEffect, useState, type ReactNode } from 'react';
import type { ColorModes } from '../../types/constants';
import ThemeContext from './ThemeContext';

const THEME_STORAGE_KEY = 'querybooks-theme';

function getInitialTheme(): ColorModes {
    return localStorage.getItem(THEME_STORAGE_KEY) === 'dark' ? 'dark' : 'light';
}

export default function ThemeContextProvider({
    children,
}: {
    children: ReactNode;
}) {
    const [theme, setTheme] = useState<ColorModes>(getInitialTheme);

    useEffect(() => {
        document.documentElement.dataset.theme = theme;
        localStorage.setItem(THEME_STORAGE_KEY, theme);
    }, [theme]);

    function toggleTheme() {
        setTheme((currentTheme) => (currentTheme === 'light' ? 'dark' : 'light'));
    }

    return (
        <ThemeContext.Provider value={{ theme, toggleTheme }}>
            {children}
        </ThemeContext.Provider>
    );
}
