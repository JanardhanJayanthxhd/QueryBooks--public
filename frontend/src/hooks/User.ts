import { useContext } from 'react';
import UserContext from '../context/user/UserContext';

export default function useUser() {
    const ctx = useContext(UserContext);
    if (!ctx)
        throw new Error('useUser must be used within UserContextProvider');
    return ctx;
}
