import backendAPIInstance from './beClient';

type LoginUserParams = {
    url: string;
    body: {
        email: string;
        password: string;
    };
};

export async function loginUser(
    loginParams: LoginUserParams,
): Promise<string | null> {
    try {
        const result = await backendAPIInstance.post(
            loginParams.url,
            loginParams.body,
        );
        localStorage.setItem('access_token', result.data.message.token);
        return null;
    } catch (error: unknown) {
        const errMsg =
            error instanceof Error
                ? error.message
                : 'An unknown error occurred';
        console.error(errMsg);
        return errMsg;
    }
}

type RegisterUserParams = {
    url: string;
    body: {
        name: string;
        email: string;
        password: string;
    };
};

export async function registerUser(
    registerUser: RegisterUserParams,
): Promise<string | null> {
    try {
        const result = await backendAPIInstance.post(
            registerUser.url,
            registerUser.body,
        );
        localStorage.setItem('access_token', result.data.message.token);
        return null;
    } catch (error: unknown) {
        const errMsg =
            error instanceof Error
                ? error.message
                : 'An unknown error occurred';
        console.error(errMsg);
        return errMsg;
    }
}
