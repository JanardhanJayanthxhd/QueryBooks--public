import { createContext } from 'react';
import type { ColorModes } from '../../types/constants';

export type ThemeContextType = {
    theme: ColorModes;
    toggleTheme: () => void;
};

const ThemeContext = createContext<ThemeContextType | null>(null);

export default ThemeContext;
