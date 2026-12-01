import type { JSX } from 'react';
import Header from './components/Header';
import Footer from './components/Footer';
import { Outlet } from 'react-router';
import UserContextProvider from './context/user/UserContextProvider';
import ThemeContextProvider from './context/theme/ThemeContextProvider';

function Layout(): JSX.Element {
    return (
        <UserContextProvider>
            <ThemeContextProvider>
                <Header />
                <div className="flex-1">
                    <Outlet />
                </div>
                <Footer />
            </ThemeContextProvider>
        </UserContextProvider>
    );
}

export default Layout;
