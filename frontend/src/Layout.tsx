import type { JSX } from 'react';
import Header from './components/Header';
import Footer from './components/Footer';
import { Outlet } from 'react-router';

function Layout(): JSX.Element {
    return (
        <>
            <Header />
            <Outlet />
            <Footer />
        </>
    );
}

export default Layout;
