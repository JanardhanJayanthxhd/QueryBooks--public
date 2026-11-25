import { Link } from 'react-router';
import type { JSX } from 'react/jsx-runtime';
import useUser from '../hooks/User';

export default function Header(): JSX.Element {
    const { user } = useUser();

    return (
        <>
            <nav>
                <ul>
                    <li>
                        <Link to="/">Home</Link>
                    </li>
                    {user?.name ? (
                        <>
                            <li>
                                <Link to="/">logout</Link>
                            </li>
                        </>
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
                    {user?.name && (
                        <>
                            <li>
                                <Link to="/chat/213234">chat</Link>
                            </li>
                            <li>
                                <Link to="/library/134">lib</Link>
                            </li>
                        </>
                    )}
                </ul>
            </nav>
            <hr></hr>
        </>
    );
}
