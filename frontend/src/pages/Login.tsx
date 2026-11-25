import { useEffect, useState, type MouseEvent } from 'react';
import type { JSX } from 'react/jsx-runtime';
import useUser from '../hooks/User';

export default function Login(): JSX.Element {
    const [username, setUsername] = useState<string>('');
    const { user, setUser } = useUser();

    function updateUserName(e: MouseEvent<HTMLButtonElement>) {
        e.preventDefault();
        setUser({ name: username });
    }

    useEffect(() => {
        console.log('loggend in successfully as: ', user?.name);
    }, [user]);

    return (
        <>
            <h1>Login</h1>
            <br />
            <label>username:</label>
            <br />
            <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="enter username"
            />
            <button onClick={updateUserName}>submit</button>
        </>
    );
}
