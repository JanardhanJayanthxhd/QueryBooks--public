import { useEffect, useState, type MouseEvent } from 'react';
import type { JSX } from 'react/jsx-runtime';
import useUser from '../hooks/User';
import { loginUser } from '../api/requests';
import { useNavigate } from 'react-router';

export default function Login(): JSX.Element {
    const [emailID, setEmailID] = useState<string>('');
    const [password, setPassword] = useState<string>('');
    const { user, setUser } = useUser();
    const navigate = useNavigate();

    async function loginWithUserInfo(e: MouseEvent<HTMLButtonElement>) {
        e.preventDefault();
        const result = await loginUser({
            url: '/user/login',
            body: { email: emailID, password: password },
        });

        if (result === null) {
            setUser({ email: emailID });
            navigate(`/library/${encodeURIComponent(emailID)}`, {
                replace: true,
            });
        }
    }

    useEffect(() => {
        console.log('loggend in successfully as: ', user?.email);
    }, [user]);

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
                    type="text"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="enter username"
                />
            </p>
            <button onClick={loginWithUserInfo}>submit</button>
        </>
    );
}
