import { createContext } from 'react';

export type NotificationKind = 'error' | 'success';
export type Notification = {
    id: number;
    message: string;
    kind: NotificationKind;
};
export type NotificationContextType = {
    notify: (message: string, kind?: NotificationKind) => void;
};

const NotificationContext = createContext<NotificationContextType | null>(null);
export default NotificationContext;
