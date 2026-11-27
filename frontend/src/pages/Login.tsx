import { useState, type MouseEvent } from 'react';
import type { JSX } from 'react/jsx-runtime';
import useUser from '../hooks/User';
import { loginUser } from '../api/authRequests';
import { useNavigate } from 'react-router';

export default function Login(): JSX.Element {
    const [emailID, setEmailID] = useState<string>('');
    const [password, setPassword] = useState<string>('');
    const { setUser } = useUser();
    const navigate = useNavigate();

    async function loginWithUserInfo(e: MouseEvent<HTMLButtonElement>) {
        e.preventDefault();
        const result = await loginUser({ email: emailID, password });

        if (!result.success) {
            return;
        }

        setUser(result.user);
        navigate('/library', { replace: true });
    }

    return (
        <>
            <h1>Login</h1>
            <br />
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
            <button onClick={loginWithUserInfo}>submit</button>
        </>
    );
}
