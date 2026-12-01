import { useEffect, useState, type ReactNode } from 'react';
import type { AuthUser } from '../../types/constants';
import UserContext from './UserContext.ts';

const USER_STORAGE_KEY = 'querybooks-user';

function getInitialUser(): AuthUser | null {
    const storedUser = localStorage.getItem(USER_STORAGE_KEY);
    if (!storedUser) return null;

    try {
        const parsedUser: unknown = JSON.parse(storedUser);
        if (
            typeof parsedUser === 'object' &&
            parsedUser !== null &&
            'name' in parsedUser &&
            typeof parsedUser.name === 'string' &&
            'email' in parsedUser &&
            typeof parsedUser.email === 'string'
        ) {
            return { name: parsedUser.name, email: parsedUser.email };
        }
        throw new Error('Stored user details have an invalid format.');
    } catch (error: unknown) {
        console.error('Could not restore QueryBooks user details.', error);
        localStorage.removeItem(USER_STORAGE_KEY);
        return null;
    }
}

const UserContextProvider = ({ children }: { children: ReactNode }) => {
    const [user, setUser] = useState<AuthUser | null>(getInitialUser);

    useEffect(() => {
        if (user) {
            localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
        } else {
            localStorage.removeItem(USER_STORAGE_KEY);
        }
    }, [user]);

    return (
        <UserContext.Provider value={{ user, setUser }}>
            {children}
        </UserContext.Provider>
    );
};

export default UserContextProvider;
