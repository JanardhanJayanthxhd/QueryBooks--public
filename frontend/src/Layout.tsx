import type { JSX } from 'react';
import Header from './components/Header';
import Footer from './components/Footer';
import { Outlet } from 'react-router';
import UserContextProvider from './context/user/UserContextProvider';

function Layout(): JSX.Element {
    return (
        <>
            <UserContextProvider>
                <Header />
                <Outlet />
            </UserContextProvider>
            <Footer />
        </>
    );
}

export default Layout;
