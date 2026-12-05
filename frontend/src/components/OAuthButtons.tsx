import type { JSX } from 'react/jsx-runtime';
import googleIcon from '../../assets/icons/google.png';
import githubIcon from '../../assets/icons/github.png';
import { buttonOutline } from '../styles';

const backendUrl = import.meta.env.VITE_BACKEND_URL.replace(/\/$/, '');

const providers = [
    { id: 'google', label: 'Google', icon: googleIcon },
    { id: 'github', label: 'GitHub', icon: githubIcon },
];

export default function OAuthButtons(): JSX.Element {
    return (
        <div className="mt-6 grid gap-3">
            <div className="flex items-center gap-3 text-xs text-app-muted">
                <span className="h-px flex-1 bg-app-border" />
                or continue with
                <span className="h-px flex-1 bg-app-border" />
            </div>
            <div className="grid grid-cols-2 gap-3">
                {providers.map(({ id, label, icon }) => (
                    <a
                        key={id}
                        className={`${buttonOutline} group relative w-full focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-app-primary`}
                        href={`${backendUrl}/auth/${id}/login`}
                        aria-label={`Continue with ${label}`}
                    >
                        <img
                            className="size-6 object-contain"
                            src={icon}
                            alt=""
                        />
                        <span
                            role="tooltip"
                            className="pointer-events-none absolute bottom-full left-1/2 z-30 mb-2 -translate-x-1/2 rounded-md bg-app-text px-2.5 py-1.5 text-xs whitespace-nowrap text-app-background opacity-0 shadow-lg transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100"
                        >
                            Continue with {label}
                        </span>
                    </a>
                ))}
            </div>
        </div>
    );
}
