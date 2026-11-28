import backendAPIInstance from './beClient';
import { UNKNOWN_ERROR_MESSAGE } from '../types/constants';

type BookParam = {
    url: string;
};

type RenameBookTItleParams = BookParam & {
    title: string;
};

export type BookStatus = 'processing' | 'ready' | 'failed';

export type Book = {
    id: number;
    title: string;
    original_filename: string;
    file_hash: string;
    page_count: number;
    chunk_count: number;
    status: BookStatus;
    created_at: string;
};

export type BookResults =
    | { success: true; books: Book[] }
    | { success: false; error: string };

type ActionResult =
    | { success: true; bookId: number }
    | { success: false; error: string };

type DeleteBookResults = ActionResult;
type UploadBookResult = ActionResult;
type GetBookByIDResults =
    | { success: true; book: Book }
    | { success: false; error: string };

type RenameBookTItleResults =
    | { success: true; newBook: Book }
    | { success: false; error: string };

export async function renameBookTitle(
    renameBook: RenameBookTItleParams,
): Promise<RenameBookTItleResults> {
    try {
        const result = backendAPIInstance.patch(renameBook.url, {
            title: renameBook.title,
        });
        const newBook: Book = (await result).data.message.book;
        return { success: true, newBook: newBook };
    } catch (error: unknown) {
        const message =
            error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
        console.error(message);
        return { success: false, error: message };
    }
}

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
        const resutl = await backendAPIInstance.post('/books', formData);
        return { success: true, bookId: resutl.data.message['book_id'] };
    } catch (error: unknown) {
        const message =
            error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
        console.error(message);
        return { success: false, error: message };
    }
}

export async function getBookById(
    bookById: BookParam,
): Promise<GetBookByIDResults> {
    try {
        const result = await backendAPIInstance.get(bookById.url);
        return { success: true, book: result.data.message.book };
    } catch (error: unknown) {
        const message =
            error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
        console.error(message);
        return { success: false, error: message };
    }
}
