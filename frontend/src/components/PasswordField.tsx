import { useState } from 'react';
import type { JSX } from 'react/jsx-runtime';
import { textInput } from '../styles';

type PasswordFieldProps = {
    id: string;
    value: string;
    onChange: (value: string) => void;
    autoComplete: string;
    placeholder: string;
};

export default function PasswordField({
    id,
    value,
    onChange,
    autoComplete,
    placeholder,
}: PasswordFieldProps): JSX.Element {
    const [isVisible, setIsVisible] = useState(false);

    return (
        <div className="relative">
            <input
                className={`${textInput} pr-12`}
                id={id}
                type={isVisible ? 'text' : 'password'}
                autoComplete={autoComplete}
                value={value}
                onChange={(event) => onChange(event.target.value)}
                placeholder={placeholder}
                required
            />
            <button
                type="button"
                className="absolute inset-y-0 right-0 inline-flex w-12 items-center justify-center rounded-r-xl text-app-muted transition hover:text-app-text"
                onClick={() => setIsVisible((visible) => !visible)}
                aria-label={isVisible ? 'Hide password' : 'Show password'}
                aria-pressed={isVisible}
                aria-controls={id}
            >
                {isVisible ? (
                    <svg
                        className="size-5 fill-none stroke-current stroke-2"
                        viewBox="0 0 24 24"
                        aria-hidden="true"
                    >
                        <path d="m3 3 18 18M10.6 10.6a2 2 0 0 0 2.8 2.8M9.9 5.1A10.7 10.7 0 0 1 12 4.9c6.5 0 9.8 7.1 9.8 7.1a16 16 0 0 1-3.1 4.1M6.2 6.2C3.6 8 2.2 12 2.2 12s3.3 7.1 9.8 7.1c1.3 0 2.4-.3 3.4-.8" />
                    </svg>
                ) : (
                    <svg
                        className="size-5 fill-none stroke-current stroke-2"
                        viewBox="0 0 24 24"
                        aria-hidden="true"
                    >
                        <path d="M2.2 12s3.3-7.1 9.8-7.1 9.8 7.1 9.8 7.1-3.3 7.1-9.8 7.1S2.2 12 2.2 12Z" />
                        <circle cx="12" cy="12" r="3" />
                    </svg>
                )}
            </button>
        </div>
    );
}
