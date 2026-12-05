import { useEffect, useState } from 'react';
import type { JSX } from 'react/jsx-runtime';
import { Link } from 'react-router';
import {
    getAuthMethods,
    startOAuthLink,
    type AuthMethods,
    type OAuthProvider,
} from '../api/authRequests';
import useNotifications from '../hooks/Notifications';
import useUser from '../hooks/User';
import { buttonOutline, buttonPrimary } from '../styles';
import googleIcon from '../../assets/icons/google.png';
import githubIcon from '../../assets/icons/github.png';

const providers: { id: OAuthProvider; label: string; icon: string }[] = [
    { id: 'google', label: 'Google', icon: googleIcon },
    { id: 'github', label: 'GitHub', icon: githubIcon },
];

export default function Account(): JSX.Element {
    const { user } = useUser();
    const { notify } = useNotifications();
    const [connectingProvider, setConnectingProvider] =
        useState<OAuthProvider | null>(null);
    const [authMethods, setAuthMethods] = useState<AuthMethods | null>(null);
    const [methodsError, setMethodsError] = useState<string | null>(null);

    useEffect(() => {
        let isCurrent = true;
        void getAuthMethods().then((result) => {
            if (!isCurrent) return;
            if (result.success) {
                setAuthMethods(result.methods);
            } else {
                setMethodsError(result.error);
            }
        });

        return () => {
            isCurrent = false;
        };
    }, []);

    async function connectProvider(provider: OAuthProvider) {
        setConnectingProvider(provider);
        const result = await startOAuthLink(provider);
        if (!result.success) {
            notify(result.error);
            setConnectingProvider(null);
            return;
        }

        window.location.assign(result.authorizationUrl);
    }

    return (
        <main className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-7 sm:py-14 lg:px-10">
            <header>
                <p className="mb-2 text-xs font-bold tracking-[0.12em] text-app-primary uppercase">
                    Account
                </p>
                <h1 className="m-0 font-heading text-3xl font-semibold tracking-[-0.05em] text-app-text sm:text-4xl">
                    Account settings
                </h1>
                <p className="mt-3 text-sm text-app-muted">
                    Signed in as {user?.name} ({user?.email})
                </p>
            </header>

            <section className="mt-8 rounded-2xl border border-app-border bg-app-surface p-5 sm:p-7">
                <h2 className="m-0 font-heading text-xl font-semibold text-app-text">
                    Sign-in methods
                </h2>
                <p className="mt-2 max-w-2xl text-sm leading-6 text-app-muted">
                    Manage the ways you can sign in to this QueryBooks account.
                </p>
                {methodsError ? (
                    <p className="mt-5 text-sm text-app-danger" role="alert">
                        Could not load sign-in methods: {methodsError}
                    </p>
                ) : authMethods ? (
                    <div className="mt-5 grid gap-3 sm:max-w-sm">
                        {providers.map(({ id, label, icon }) => {
                            const isConnected =
                                authMethods.linkedProviders.includes(id);

                            return (
                                <div
                                    key={id}
                                    className="flex items-center justify-between gap-4 rounded-xl border border-app-border p-3"
                                >
                                    <span className="inline-flex items-center gap-3 font-semibold text-app-text">
                                        <img
                                            className="size-5 object-contain"
                                            src={icon}
                                            alt=""
                                        />
                                        {label}
                                    </span>
                                    {isConnected ? (
                                        <span className="text-sm font-semibold text-app-success">
                                            Connected
                                        </span>
                                    ) : (
                                        <button
                                            type="button"
                                            className={buttonOutline}
                                            disabled={
                                                connectingProvider !== null
                                            }
                                            onClick={() =>
                                                void connectProvider(id)
                                            }
                                        >
                                            {connectingProvider === id
                                                ? 'Connecting…'
                                                : 'Connect'}
                                        </button>
                                    )}
                                </div>
                            );
                        })}
                    </div>
                ) : (
                    <p className="mt-5 text-sm text-app-muted" role="status">
                        Loading sign-in methods…
                    </p>
                )}
                {connectingProvider && (
                    <p className="mt-3 text-sm text-app-muted" role="status">
                        Complete authorization with the provider to finish
                        linking.
                    </p>
                )}
            </section>

            <p className="mt-5 text-sm text-app-muted">
                Linking will not merge accounts automatically. If this provider
                identity is already linked to another QueryBooks account, the
                request will be rejected.
            </p>
            <Link
                to="/library"
                className={`${buttonPrimary} mt-6`}
            >
                Return to library
            </Link>
        </main>
    );
}
