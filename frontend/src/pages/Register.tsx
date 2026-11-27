import type { JSX } from 'react/jsx-runtime';
import { useEffect, useState, type MouseEvent } from 'react';
import useUser from '../hooks/User';
import { registerUser } from '../api/requests';
import { useNavigate } from 'react-router';

export default function Register(): JSX.Element {
    const [emailID, setEmailID] = useState<string>('');
    const [password, setPassword] = useState<string>('');
    const [username, setUsername] = useState<string>('');
    const { user, setUser } = useUser();
    const navigate = useNavigate();

    async function registerWithUserInfo(e: MouseEvent<HTMLButtonElement>) {
        e.preventDefault();
        const result = await registerUser({
            url: '/user/register',
            body: { email: emailID, password: password, name: username },
        });

        if (result === null) {
            setUser({ email: emailID, name: username });
            navigate(`/library/${encodeURIComponent(emailID)}`, {
                replace: true,
            });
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
                <label>username:</label>
            </p>
            <p>
                <input
                    type="email"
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
                    type="text"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="enter username"
                />
            </p>
            <button onClick={registerWithUserInfo}>submit</button>
        </>
    );
}
