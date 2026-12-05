import { useState } from 'react';
import type { JSX } from 'react/jsx-runtime';
import { Link } from 'react-router';
import { startOAuthLink, type OAuthProvider } from '../api/authRequests';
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
            <Link
                to="/library"
                className="text-sm font-semibold text-app-primary hover:underline"
            >
                Back to library
            </Link>
            <header className="mt-6">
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
                    Connected accounts
                </h2>
                <p className="mt-2 max-w-2xl text-sm leading-6 text-app-muted">
                    Connect Google or GitHub to this QueryBooks account. You
                    will be redirected to the provider to authorize the
                    connection.
                </p>
                <div className="mt-5 grid gap-3 sm:max-w-sm">
                    {providers.map(({ id, label, icon }) => (
                        <button
                            key={id}
                            type="button"
                            className={`${buttonOutline} w-full`}
                            disabled={connectingProvider !== null}
                            onClick={() => void connectProvider(id)}
                        >
                            <img
                                className="size-5 object-contain"
                                src={icon}
                                alt=""
                            />
                            {connectingProvider === id
                                ? `Connecting ${label}…`
                                : `Connect ${label}`}
                        </button>
                    ))}
                </div>
                {connectingProvider && (
                    <p className="mt-3 text-sm text-app-muted" role="status">
                        Continue in the provider window to finish linking.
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
