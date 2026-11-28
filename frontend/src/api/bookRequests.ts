import backendAPIInstance from './beClient';
import { UNKNOWN_ERROR_MESSAGE } from '../types/constants';

type BookParam = {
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

export type BookResults =
    | { success: true; books: Book[] }
    | { success: false; error: string };

type UploadBookResult = { success: true } | { success: false; error: string };

type DeleteBookResults =
    | { success: true; bookId: number }
    | { success: false; error: string };

export async function deleteBook(
    deleteBook: BookParam,
): Promise<DeleteBookResults> {
    try {
        const result = await backendAPIInstance.delete(deleteBook.url);
        console.log(result.data);
        return { success: true, bookId: result.data.message['book_id'] };
    } catch (error: unknown) {
        const message =
            error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
        console.error(message);
        return { success: false, error: message };
    }
}

export async function getBooks(bookParam: BookParam): Promise<BookResults> {
    try {
        const result = await backendAPIInstance.get(bookParam.url);
        console.log(result.data.message.books);
        return { success: true, books: result.data.message.books };
    } catch (error: unknown) {
        const message =
            error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
        console.error(message);
        return { success: false, error: message };
    }
}

export async function uploadBook(file: File): Promise<UploadBookResult> {
    const formData = new FormData();
    formData.append('file', file);

    try {
        await backendAPIInstance.post('/books', formData);
        return { success: true };
    } catch (error: unknown) {
        const message =
            error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
        console.error(message);
        return { success: false, error: message };
    }
}
