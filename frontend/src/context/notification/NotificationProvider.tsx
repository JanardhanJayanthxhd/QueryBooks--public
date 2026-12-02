import {
    useCallback,
    useEffect,
    useRef,
    useState,
    type ReactNode,
} from 'react';
import type { JSX } from 'react/jsx-runtime';
import NotificationContext, {
    type Notification,
    type NotificationKind,
} from './NotificationContext';

function NotificationToast({
    notification,
    onDismiss,
}: {
    notification: Notification;
    onDismiss: (id: number) => void;
}): JSX.Element {
    const [isVisible, setIsVisible] = useState(true);

    useEffect(() => {
        const timeoutId = window.setTimeout(() => setIsVisible(false), 5000);
        return () => window.clearTimeout(timeoutId);
    }, []);

    useEffect(() => {
        if (isVisible) return;

        const timeoutId = window.setTimeout(
            () => onDismiss(notification.id),
            300,
        );
        return () => window.clearTimeout(timeoutId);
    }, [isVisible, notification.id, onDismiss]);

    const isError = notification.kind === 'error';

    return (
        <div
            className={`pointer-events-auto flex items-start gap-3 rounded-xl border border-app-border border-l-4 bg-app-surface p-4 text-app-text shadow-xl shadow-black/15 transition-all duration-300 ease-out motion-reduce:transition-none ${
                isError ? 'border-l-app-danger' : 'border-l-app-success'
            } ${
                isVisible
                    ? 'translate-y-0 opacity-100'
                    : '-translate-y-2 opacity-0'
            }`}
            role={isError ? 'alert' : 'status'}
            aria-live={isError ? 'assertive' : 'polite'}
        >
            <p className="m-0 min-w-0 flex-1 text-sm leading-5">
                {notification.message}
            </p>
            <button
                type="button"
                className="-mr-1 -mt-1 inline-flex size-8 shrink-0 items-center justify-center rounded-full text-xl leading-none text-app-muted transition hover:bg-app-background hover:text-app-text focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-app-primary"
                onClick={() => setIsVisible(false)}
                aria-label="Dismiss notification"
            >
                ×
            </button>
        </div>
    );
}

export default function NotificationProvider({
    children,
}: {
    children: ReactNode;
}): JSX.Element {
    const [notifications, setNotifications] = useState<Notification[]>([]);
    const nextNotificationID = useRef(0);

    const notify = useCallback(
        (message: string, kind: NotificationKind = 'error'): void => {
            setNotifications((current) => {
                if (
                    current.some(
                        (notification) =>
                            notification.message === message &&
                            notification.kind === kind,
                    )
                ) {
                    return current;
                }

                nextNotificationID.current += 1;
                return [
                    ...current,
                    {
                        id: nextNotificationID.current,
                        message,
                        kind,
                    },
                ].slice(-4);
            });
        },
        [],
    );

    const dismissNotification = useCallback((id: number) => {
        setNotifications((current) =>
            current.filter((notification) => notification.id !== id),
        );
    }, []);

    return (
        <NotificationContext.Provider value={{ notify }}>
            {children}
            {notifications.length > 0 && (
                <aside
                    className="pointer-events-none fixed inset-x-0 top-4 z-[60] mx-auto flex w-full max-w-2xl flex-col gap-3 px-4 sm:inset-x-auto sm:right-4 sm:mx-0 sm:w-[min(100%-2rem,28rem)] sm:px-0"
                    aria-label="Notifications"
                >
                    {notifications.map((notification) => (
                        <NotificationToast
                            key={notification.id}
                            notification={notification}
                            onDismiss={dismissNotification}
                        />
                    ))}
                </aside>
            )}
        </NotificationContext.Provider>
    );
}
