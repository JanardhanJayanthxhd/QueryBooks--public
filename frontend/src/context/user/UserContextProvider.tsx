import { useState, type ReactNode } from 'react';
import type { AuthUser } from '../../types/constants';
import UserContext from './UserContext.ts';

const UserContextProvider = ({ children }: { children: ReactNode }) => {
    const [user, setUser] = useState<AuthUser | null>(null);
    return (
        <UserContext.Provider value={{ user, setUser }}>
            {children}
        </UserContext.Provider>
    );
};

export default UserContextProvider;
