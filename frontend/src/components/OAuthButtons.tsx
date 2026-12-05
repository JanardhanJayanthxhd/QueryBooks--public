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
            {providers.map(({ id, label, icon }) => (
                <a
                    key={id}
                    className={`${buttonOutline} w-full`}
                    href={`${backendUrl}/auth/${id}/login`}
                >
                    <img className="size-5 object-contain" src={icon} alt="" />
                    Continue with {label}
                </a>
            ))}
        </div>
    );
}
