export type ColorModes = 'dark' | 'light';

export type AuthUser = {
    name: string;
    email: string;
};

export const UNKNOWN_ERROR_MESSAGE = 'An unknown error occurred';
export const POLL_INTERVAL_MS = 3000;

export type History = {
    role: 'user' | 'assistant';
    content: string;
};
