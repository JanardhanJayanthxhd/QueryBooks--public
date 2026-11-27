import backendAPIInstance from './beClient';
import {
    UNKNOWN_ERROR_MESSAGE,
    type AuthUser,
} from '../types/constants';

type LoginCredentials = {
    email: string;
    password: string;
};

type RegisterCredentials = LoginCredentials & {
    name: string;
};

type AuthCredentials = LoginCredentials | RegisterCredentials;
type AuthEndpoint = '/user/login' | '/user/register';

type AuthResponse = {
    response: 'success';
    message: {
        token: string;
        'user details': AuthUser;
    };
};

export type AuthResult =
    | { success: true; user: AuthUser }
    | { success: false; error: string };

async function submitAuthRequest(
    endpoint: AuthEndpoint,
    credentials: AuthCredentials,
): Promise<AuthResult> {
    try {
        const { data } = await backendAPIInstance.post<AuthResponse>(
            endpoint,
            credentials,
        );

        localStorage.setItem('access_token', data.message.token);
        return { success: true, user: data.message['user details'] };
    } catch (error: unknown) {
        const message =
            error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
        console.error(message);
        return { success: false, error: message };
    }
}

export function loginUser(credentials: LoginCredentials): Promise<AuthResult> {
    return submitAuthRequest('/user/login', credentials);
}

export function registerUser(
    credentials: RegisterCredentials,
): Promise<AuthResult> {
    return submitAuthRequest('/user/register', credentials);
}
