import axios from 'axios';
import backendAPIInstance from './beClient';
import { UNKNOWN_ERROR_MESSAGE } from '../types/constants';

type BookParam = {
    url: string;
};

type RenameBookTItleParams = BookParam & {
    title: string;
};

export type BookStatus = 'processing' | 'ready' | 'failed' | 'deleting';

export type IngestionJobStatus =
    | 'QUEUED'
    | 'RUNNING'
    | 'CANCEL_REQUESTED'
    | 'CANCELLED'
    | 'COMPLETED'
    | 'FAILED';

export type IngestionJob = {
    id: string;
    book_id: number;
    status: IngestionJobStatus | string;
    error: string | null;
    updated_at: string;
};

export type Book = {
    id: number;
    user_id?: number;
    title: string;
    original_filename: string;
    file_hash: string;
    page_count: number | null;
    chunk_count: number | null;
    status: BookStatus;
    created_at: string | null;
    embeddings_count: number;
    job: IngestionJob | null;
};

export type BookResults =
    | { success: true; books: Book[] }
    | RequestFailure;

type ActionResult =
    | { success: true; bookId: number }
    | RequestFailure;

type DeleteBookResults = ActionResult;
type UploadBookResult =
    | { success: true; bookId: number; jobId: string; status: BookStatus }
    | RequestFailure;
type GetBookByIDResults =
    | { success: true; book: Book }
    | RequestFailure;

type RenameBookTItleResults =
    | { success: true; newBook: Book }
    | RequestFailure;

type RequestFailure = { success: false; error: string; statusCode?: number };

function toRequestFailure(error: unknown): RequestFailure {
    let message: string | undefined;
    let statusCode: number | undefined;

    if (axios.isAxiosError(error)) {
        statusCode = error.response?.status;
        const responseData: unknown = error.response?.data;
        if (typeof responseData === 'object' && responseData !== null) {
            if (
                'detail' in responseData &&
                typeof responseData.detail === 'string'
            ) {
                message = responseData.detail;
            } else if (
                'message' in responseData &&
                typeof responseData.message === 'string'
            ) {
                message = responseData.message;
            }
        }
    }

    message ??=
        error instanceof Error ? error.message : UNKNOWN_ERROR_MESSAGE;
    console.error(message);
    return { success: false, error: message, statusCode };
}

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
        return toRequestFailure(error);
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
        return toRequestFailure(error);
    }
}

export async function getBooks(bookParam: BookParam): Promise<BookResults> {
    try {
        const result = await backendAPIInstance.get(bookParam.url);
        console.log(result.data.message.books);
        return { success: true, books: result.data.message.books };
    } catch (error: unknown) {
        return toRequestFailure(error);
    }
}

export async function uploadBook(file: File): Promise<UploadBookResult> {
    const formData = new FormData();
    formData.append('file', file);

    try {
        const result = await backendAPIInstance.post('/books', formData, {
            timeout: 60000,
        });
        const message = result.data.message;
        return {
            success: true,
            bookId: message['book_id'],
            jobId: message['job_id'],
            status: message['status'],
        };
    } catch (error: unknown) {
        return toRequestFailure(error);
    }
}

export async function getBookById(
    bookById: BookParam,
): Promise<GetBookByIDResults> {
    try {
        const result = await backendAPIInstance.get(bookById.url);
        return { success: true, book: result.data.message.book };
    } catch (error: unknown) {
        return toRequestFailure(error);
    }
}
