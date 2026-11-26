import { useEffect, useState, type MouseEvent } from 'react';
import type { JSX } from 'react/jsx-runtime';
import useUser from '../hooks/User';
import { loginUser } from '../api/requests';
import { Navigate } from 'react-router';

export default function Login(): JSX.Element {
    const [emailID, setEmailID] = useState<string>('');
    const [password, setPassword] = useState<string>('');
    const { user, setUser } = useUser();

    async function updateUserInfo(e: MouseEvent<HTMLButtonElement>) {
        e.preventDefault();
        setUser({ email: emailID });
        const result = await loginUser({
            url: '/user/login',
            body: { email: emailID, password: password },
        });

        if (!result) {
            return <Navigate to={`library/${emailID}`} replace />;
        }
    }

    useEffect(() => {
        console.log('loggend in successfully as: ', user?.name);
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
            <button onClick={updateUserInfo}>submit</button>
        </>
    );
}
