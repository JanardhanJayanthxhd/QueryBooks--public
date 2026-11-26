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
        console.log(result);
        return null;
    } catch (error: unknown) {
        const errMsg =
            error instanceof Error ? error.message : 'An unknown error occurred';
        console.error(errMsg);
        return errMsg;
    }
}
