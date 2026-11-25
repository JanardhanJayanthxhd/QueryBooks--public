import { createRoot } from 'react-dom/client';
import './index.css';
import Layout from './Layout.tsx';
import Home from './pages/Home/Home.tsx';
import Chat from './pages/Chat/Chat.tsx';
import Library from './pages/Library/Library.tsx';
import Login from './pages/Login/Login.tsx';
import Register from './pages/Register/Register.tsx';
import {
    createBrowserRouter,
    createRoutesFromElements,
    Route,
    RouterProvider,
} from 'react-router';
import Unauthorized from './pages/Unauthorized/Unauthorized.tsx';

const router = createBrowserRouter(
    createRoutesFromElements(
        <Route path="/" element={<Layout />}>
            <Route path="" element={<Home />} />
            <Route path="auth/login" element={<Login />} />
            <Route path="auth/register" element={<Register />} />
            <Route path="library/:user_id" element={<Library />} />
            <Route path="chat/:user_id" element={<Chat />} />

            <Route path="*" element={<Unauthorized />} />
        </Route>,
    ),
);

createRoot(document.getElementById('root')!).render(
    <RouterProvider router={router}></RouterProvider>,
);
