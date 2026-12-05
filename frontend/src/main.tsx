import { createRoot } from 'react-dom/client';
import './index.css';
import Layout from './Layout.tsx';
import Home from './pages/Home.tsx';
import Chat from './pages/Chat.tsx';
import Library from './pages/Library.tsx';
import Login from './pages/Login.tsx';
import Register from './pages/Register.tsx';
import {
    createBrowserRouter,
    createRoutesFromElements,
    Route,
    RouterProvider,
} from 'react-router';
import Unauthorized from './pages/Unauthorized.tsx';
import ProtectedRoute from './components/ProtectedRoute.tsx';
import Account from './pages/Account.tsx';

const router = createBrowserRouter(
    createRoutesFromElements(
        <Route path="/" element={<Layout />}>
            <Route path="" element={<Home />} />
            <Route path="auth/login" element={<Login />} />
            <Route path="auth/register" element={<Register />} />
            <Route element={<ProtectedRoute />}>
                <Route path="library" element={<Library />} />
                <Route path="account" element={<Account />} />
                <Route path="chat/:bookID" element={<Chat />} />
            </Route>

            <Route path="*" element={<Unauthorized />} />
        </Route>,
    ),
);

createRoot(document.getElementById('root')!).render(
    <RouterProvider router={router}></RouterProvider>,
);
