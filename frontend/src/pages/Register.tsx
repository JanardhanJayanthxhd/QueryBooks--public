import { useState, type SubmitEvent } from 'react';
import type { JSX } from 'react/jsx-runtime';
import { Link, useNavigate } from 'react-router';
import useUser from '../hooks/User';
import { registerUser } from '../api/authRequests';
import GradientBackground from '../components/GradientBackground';
import ThemeToggle from '../components/ThemeToggle';
import bookIcon from '../../assets/icons/book_main.png';
import { buttonPrimary, textInput } from '../styles';

export default function Register(): JSX.Element {
    const [emailID, setEmailID] = useState('');
    const [password, setPassword] = useState('');
    const [username, setUsername] = useState('');
    const [error, setError] = useState<string | null>(null);
    const [isSubmitting, setIsSubmitting] = useState(false);
    const { setUser } = useUser();
    const navigate = useNavigate();

    async function registerWithUserInfo(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        setError(null);
        setIsSubmitting(true);

        try {
            const result = await registerUser({
                email: emailID,
                password,
                name: username,
            });
            if (!result.success) {
                setError(result.error);
                return;
            }

            setUser(result.user);
            navigate('/library', { replace: true });
        } finally {
            setIsSubmitting(false);
        }
    }

    return (
        <main className="grid min-h-screen grid-cols-1 bg-app-surface md:grid-cols-2">
            <section className="relative isolate flex min-h-[300px] flex-col justify-between overflow-hidden bg-[#071724] px-6 py-6 text-white sm:px-10 sm:py-8 md:min-h-screen md:px-12 md:py-12 lg:px-[5vw]">
                <GradientBackground />
                <div className="relative z-10 flex items-center justify-between">
                    <Link
                        to="/"
                        className="flex items-center gap-2.5 font-heading text-base font-semibold"
                        aria-label="QueryBooks home"
                    >
                        <img className="size-9 object-contain" src={bookIcon} alt="" />
                        <span>QueryBooks</span>
                    </Link>
                    <ThemeToggle variant="inverted" />
                </div>
                <div className="relative z-10 my-8 max-w-[520px] py-5 md:my-auto md:py-16">
                    <p className="mb-4 font-heading text-xs font-bold tracking-[0.12em] text-[#e8c7a7] uppercase">
                        Make room for curiosity
                    </p>
                    <h1 className="mb-5 text-[clamp(2.5rem,6vw,5.3rem)] leading-[0.99] font-semibold tracking-[-0.07em]">
                        Your library, one question away.
                    </h1>
                    <p className="m-0 max-w-[390px] text-sm leading-7 text-white/75 sm:text-base">
                        Upload a book, start a conversation, and make each
                        reading moment your own.
                    </p>
                </div>
                <span className="relative z-10 hidden text-xs tracking-[0.08em] text-white/60 md:block">
                    Read. Wonder. Ask.
                </span>
            </section>
            <section className="grid place-items-center bg-app-surface px-6 py-12 sm:px-10 md:px-12 lg:px-[7vw]">
                <div className="w-full max-w-[420px]">
                    <p className="mb-3 font-heading text-xs font-bold tracking-[0.12em] text-app-primary uppercase">
                        Welcome to QueryBooks
                    </p>
                    <h2 className="m-0 font-heading text-3xl leading-tight font-semibold tracking-[-0.065em] sm:text-4xl">
                        Make it your library.
                    </h2>
                    <p className="mt-3 mb-8 text-sm leading-6 text-app-muted">
                        Create an account and bring your books along.
                    </p>
                    <form className="grid gap-2.5" onSubmit={registerWithUserInfo}>
                        <label className="mt-2 text-sm font-semibold" htmlFor="register-name">
                            Name
                        </label>
                        <input
                            className={textInput}
                            id="register-name"
                            type="text"
                            autoComplete="name"
                            value={username}
                            onChange={(event) => setUsername(event.target.value)}
                            placeholder="Your name"
                            required
                        />
                        <label className="mt-2 text-sm font-semibold" htmlFor="register-email">
                            Email
                        </label>
                        <input
                            className={textInput}
                            id="register-email"
                            type="email"
                            autoComplete="email"
                            value={emailID}
                            onChange={(event) => setEmailID(event.target.value)}
                            placeholder="you@example.com"
                            required
                        />
                        <label className="mt-2 text-sm font-semibold" htmlFor="register-password">
                            Password
                        </label>
                        <input
                            className={textInput}
                            id="register-password"
                            type="password"
                            autoComplete="new-password"
                            value={password}
                            onChange={(event) => setPassword(event.target.value)}
                            placeholder="Create a password"
                            required
                        />
                        {error && (
                            <p className="text-sm leading-6 text-app-danger" role="alert">
                                {error}
                            </p>
                        )}
                        <button
                            type="submit"
                            className={`${buttonPrimary} mt-3 min-h-12 w-full`}
                            disabled={isSubmitting}
                        >
                            {isSubmitting ? 'Creating account…' : 'Create account'}
                        </button>
                    </form>
                    <p className="mt-6 text-center text-sm text-app-muted">
                        Already have an account?{' '}
                        <Link className="font-semibold text-app-primary" to="/auth/login">
                            Log in
                        </Link>
                    </p>
                </div>
            </section>
        </main>
    );
}
