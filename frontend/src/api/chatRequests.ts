import type { History } from '../types/constants';
import backendAPIInstance from './beClient';
import { UNKNOWN_ERROR_MESSAGE } from '../types/constants';

type AIParams = {
    url: string;
    query: string;
    bookID: number;
    history: History[];
};

type AIResult =
    | { success: true; result: string }
    | { success: false; error: string };

export async function fetchAIResponse(aiParams: AIParams): Promise<AIResult> {
    try {
        const result = await backendAPIInstance.post(
            aiParams.url,
            {
                query: aiParams.query,
                book_id: aiParams.bookID,
                history: aiParams.history,
            },
            {
                timeout: 300_000,
            },
        );
        const answer: unknown = result.data?.message?.answer;
        if (typeof answer !== 'string') {
            return {
                success: false,
                error: 'The server returned an invalid chat response.',
            };
        }
        return { success: true, result: answer };
    } catch (error: unknown) {
        const message =
            error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
        console.error(message);
        return { success: false, error: message };
    }
}
