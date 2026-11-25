import { createContext, type Dispatch, type SetStateAction } from 'react';
import type { AuthUser } from '../../types/constants';

export type UserContextType = {
    user: AuthUser | null;
    setUser: Dispatch<SetStateAction<AuthUser | null>>;
};

const UserContext = createContext<UserContextType | null>(null);

export default UserContext;
