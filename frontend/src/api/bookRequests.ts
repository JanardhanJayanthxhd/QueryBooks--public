import backendAPIInstance from './beClient';
import { UNKNOWN_ERROR_MESSAGE } from '../types/constants';

type GetBooksParams = {
    url: string;
};

export type Book = {
    id: number;
    title: string;
    original_filename: string;
    file_hash: string;
    page_count: number;
    chunk_count: number;
    status: boolean;
    created_at: string;
};

type BookResults =
    | { success: true; books: Book[] }
    | { success: false; error: string };

export async function getBooks(
    bookParam: GetBooksParams,
): Promise<BookResults> {
    try {
        const result = await backendAPIInstance.get(bookParam.url);
        return { success: true, books: result.data.message.books };
    } catch (error: unknown) {
        const message =
            error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
        console.error(message);
        return { success: false, error: message };
    }
}
