import axios from 'axios';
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

type CurrentUserResponse = {
    message: AuthUser;
};

export type AuthResult =
    | { success: true; user: AuthUser }
    | { success: false; error: string };

export type OAuthProvider = 'google' | 'github';

export type AuthMethods = {
    linkedProviders: OAuthProvider[];
};

export type AuthMethodsResult =
    | { success: true; methods: AuthMethods }
    | { success: false; error: string };

export async function getAuthMethods(): Promise<AuthMethodsResult> {
    try {
        const { data } = await backendAPIInstance.get<{
            linked_providers: unknown;
        }>('/auth/identities');
        const providers = data.linked_providers;
        if (
            !Array.isArray(providers) ||
            !providers.every(
                (provider): provider is OAuthProvider =>
                    provider === 'google' || provider === 'github',
            )
        ) {
            return {
                success: false,
                error: 'The server returned invalid account sign-in methods.',
            };
        }

        return {
            success: true,
            methods: {
                linkedProviders: providers,
            },
        };
    } catch (error: unknown) {
        const responseDetail = axios.isAxiosError<{ detail?: string }>(error)
            ? error.response?.data?.detail
            : undefined;
        const message =
            error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
        return { success: false, error: responseDetail ?? message };
    }
}

export async function getCurrentUser(): Promise<AuthResult> {
    try {
        const { data } =
            await backendAPIInstance.get<CurrentUserResponse>('/user/me');
        if (
            typeof data.message?.name !== 'string' ||
            typeof data.message?.email !== 'string'
        ) {
            return {
                success: false,
                error: 'The server returned invalid user details.',
            };
        }
        return { success: true, user: data.message };
    } catch (error: unknown) {
        const responseDetail = axios.isAxiosError<{ detail?: string }>(error)
            ? error.response?.data?.detail
            : undefined;
        const message =
            error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
        return { success: false, error: responseDetail ?? message };
    }
}

export async function logoutUser(): Promise<{
    success: boolean;
    error?: string;
}> {
    try {
        await backendAPIInstance.post('/auth/logout');
        return { success: true };
    } catch (error: unknown) {
        const responseDetail = axios.isAxiosError<{ detail?: string }>(error)
            ? error.response?.data?.detail
            : undefined;
        const message =
            error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
        return { success: false, error: responseDetail ?? message };
    }
}

export async function deleteAccount(): Promise<{
    success: boolean;
    error?: string;
}> {
    try {
        await backendAPIInstance.delete('/auth/account');
        return { success: true };
    } catch (error: unknown) {
        const responseDetail = axios.isAxiosError<{ detail?: string }>(error)
            ? error.response?.data?.detail
            : undefined;
        const message =
            error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
        return { success: false, error: responseDetail ?? message };
    }
}

export type OAuthLinkResult =
    | { success: true; authorizationUrl: string }
    | { success: false; error: string };

export async function startOAuthLink(
    provider: OAuthProvider,
): Promise<OAuthLinkResult> {
    try {
        const { data } = await backendAPIInstance.post<{
            authorization_url: string;
        }>(`/auth/${provider}/link`);
        if (
            typeof data.authorization_url !== 'string' ||
            data.authorization_url.length === 0
        ) {
            return {
                success: false,
                error: 'The server did not return an OAuth authorization URL.',
            };
        }
        return { success: true, authorizationUrl: data.authorization_url };
    } catch (error: unknown) {
        const responseDetail = axios.isAxiosError<{ detail?: string }>(error)
            ? error.response?.data?.detail
            : undefined;
        const message =
            error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
        console.error(responseDetail ?? message);
        return { success: false, error: responseDetail ?? message };
    }
}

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
