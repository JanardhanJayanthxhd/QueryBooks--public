import { Link, useNavigate } from 'react-router';
import type { JSX } from 'react/jsx-runtime';
import useUser from '../hooks/User';

export default function Header(): JSX.Element {
    const { user, setUser } = useUser();
    const navigate = useNavigate();
    const isAuthenticated = user !== null;

    function logout() {
        localStorage.removeItem('access_token');
        setUser(null);
        navigate('/', { replace: true });
    }

    return (
        <>
            <nav>
                <ul>
                    <li>
                        <Link to="/">Home</Link>
                    </li>
                    {isAuthenticated ? (
                        <li>
                            <button type="button" onClick={logout}>
                                logout
                            </button>
                        </li>
                    ) : (
                        <>
                            <li>
                                <Link to="/auth/login">login</Link>
                            </li>
                            <li>
                                <Link to="/auth/register">register</Link>
                            </li>
                        </>
                    )}
                    {isAuthenticated && (
                        <>
                            <li>
                                <Link to="/chat">chat</Link>
                            </li>
                            <li>
                                <Link to="/library">lib</Link>
                            </li>
                        </>
                    )}
                </ul>
            </nav>
            <hr></hr>
        </>
    );
}
