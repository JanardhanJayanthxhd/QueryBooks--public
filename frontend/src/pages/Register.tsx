import type { JSX } from 'react/jsx-runtime';
import { useState, type MouseEvent } from 'react';
import useUser from '../hooks/User';
import { registerUser } from '../api/authRequests';
import { useNavigate } from 'react-router';

export default function Register(): JSX.Element {
    const [emailID, setEmailID] = useState<string>('');
    const [password, setPassword] = useState<string>('');
    const [username, setUsername] = useState<string>('');
    const { setUser } = useUser();
    const navigate = useNavigate();

    async function registerWithUserInfo(e: MouseEvent<HTMLButtonElement>) {
        e.preventDefault();
        const result = await registerUser({
            email: emailID,
            password,
            name: username,
        });

        if (!result.success) {
            return;
        }

        setUser(result.user);
        navigate('/library', { replace: true });
    }

    return (
        <>
            <h1>Register</h1>
            <br />
            <p>
                <label>username:</label>
            </p>
            <p>
                <input
                    type="text"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="enter username"
                />
            </p>
            <p>
                <label>email:</label>
            </p>
            <p>
                <input
                    type="email"
                    value={emailID}
                    onChange={(e) => setEmailID(e.target.value)}
                    placeholder="enter username"
                />
            </p>
            <p>
                <label>Passsword:</label>
            </p>
            <p>
                <input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="enter password"
                />
            </p>
            <button onClick={registerWithUserInfo}>submit</button>
        </>
    );
}
