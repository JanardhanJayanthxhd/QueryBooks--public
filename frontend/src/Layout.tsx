import type { JSX } from 'react';
import Header from './components/Header';
import Footer from './components/Footer';
import { Outlet } from 'react-router';
import UserContextProvider from './context/user/UserContextProvider';
import ThemeContextProvider from './context/theme/ThemeContextProvider';
import NotificationProvider from './context/notification/NotificationProvider';

function Layout(): JSX.Element {
    return (
        <UserContextProvider>
            <ThemeContextProvider>
                <NotificationProvider>
                    <Header />
                    <div className="flex-1">
                        <Outlet />
                    </div>
                    <Footer />
                </NotificationProvider>
            </ThemeContextProvider>
        </UserContextProvider>
    );
}

export default Layout;
