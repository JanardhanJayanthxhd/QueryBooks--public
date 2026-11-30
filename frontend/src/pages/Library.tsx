import { useCallback, useEffect, useState, type SubmitEvent } from 'react';
import type { JSX } from 'react/jsx-runtime';
import type { Book, BookResults } from '../api/bookRequests';
import {
    getBooks,
    uploadBook,
    deleteBook,
    renameBookTitle,
    getBookById,
} from '../api/bookRequests';
import { POLL_INTERVAL_MS } from '../types/constants';
import { Link } from 'react-router';

/**
 * Renders the library page and manages book loading, uploading, polling, deletion, and renaming.
 */
export default function Library(): JSX.Element {
    const [books, setBooks] = useState<Book[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [isUploading, setIsUploading] = useState(false);
    const [uploadError, setUploadError] = useState<string | null>(null);
    const [uploadMessage, setUploadMessage] = useState<string | null>(null);
    const [newTitle, setNewTitle] = useState<string>('');
    const [pendingBookIDs, setPendingBookIDs] = useState<number[]>([]);

    /**
     * Loads the user's complete list of books.
     */
    const loadBooks = useCallback(
        (): Promise<BookResults> => getBooks({ url: '/books' }),
        [],
    );

    useEffect(() => {
        if (pendingBookIDs.length === 0) return;

        let cancelled = false;
        let timeoutId: number | undefined;

        /**
         * Checks pending books until they finish processing or are removed.
         */
        const poll = async () => {
            const results = await Promise.all(
                pendingBookIDs.map((id) =>
                    getBookById({ url: `/books/${id}` }),
                ),
            );
            if (cancelled) return;

            const finished: number[] = [];
            const errors: string[] = [];

            results.forEach((result, i) => {
                const id = pendingBookIDs[i];
                if (!result.success) {
                    errors.push(`Could not check book ${id}: ${result.error}`);
                    return;
                }

                const book = result.book;
                setBooks((prev) =>
                    prev.some((b) => b.id === id)
                        ? prev.map((b) => (b.id === id ? book : b))
                        : [book, ...prev],
                );

                if (book.status === 'processing') return;
                finished.push(id);
                if (book.status === 'ready')
                    setUploadMessage(`Book ${id} is ready.`);
                else errors.push(`Processing failed for book ${id}.`);
            });

            if (errors.length) setUploadError(errors.join(' '));

            if (finished.length) {
                setPendingBookIDs((ids) =>
                    ids.filter((id) => !finished.includes(id)),
                );
            } else {
                timeoutId = window.setTimeout(
                    () => void poll(),
                    POLL_INTERVAL_MS,
                );
            }
        };

        void poll();
        return () => {
            cancelled = true;
            window.clearTimeout(timeoutId);
        };
    }, [pendingBookIDs]);

    useEffect(() => {
        let ignoreResult = false;

        /**
         * Fetches books and updates the loading state and library data.
         */
        async function fetchBooks() {
            const result = await loadBooks();

            if (ignoreResult) {
                return;
            }

            if (result.success) {
                setBooks(result.books);
            } else {
                setError(result.error);
            }
            setIsLoading(false);
        }

        void fetchBooks();
        return () => {
            ignoreResult = true;
        };
    }, [loadBooks]);

    /**
     * Deletes a book by ID and removes it from the displayed library.
     */
    async function delBook(id: number): Promise<void> {
        console.log(`Deleting book with id - ${id}`);
        const result = await deleteBook({
            url: `/books/${id}`,
        });

        if (!result.success) {
            return;
        }

        setBooks((currentBooks) =>
            currentBooks.filter((book) => book.id !== result.bookId),
        );
    }

    /**
     * Uploads the selected PDF and starts tracking its processing status.
     */
    async function handleUpload(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        if (!selectedFile) {
            setUploadError('Choose a PDF file to upload.');
            return;
        }

        const form = event.currentTarget;
        setIsUploading(true);
        setUploadError(null);
        setUploadMessage(null);

        try {
            const result = await uploadBook(selectedFile);
            if (!result.success) {
                setUploadError(result.error);
                return;
            }
            setPendingBookIDs((prevIDs) => [...prevIDs, result.bookId]);

            const booksResult = await getBooks({ url: '/books' });
            if (booksResult.success) {
                setBooks(booksResult.books);
                setError(null);
                setIsLoading(false);
            } else {
                setUploadError(
                    `Upload accepted, but the library could not be refreshed: ${booksResult.error}`,
                );
            }

            setUploadMessage('Upload accepted. The book is being processed.');
            setSelectedFile(null);
            form.reset();
        } finally {
            setIsUploading(false);
        }
    }

    /**
     * Renames a book and updates its title in the displayed library.
     */
    async function handleTitleChange(bookId: number): Promise<void> {
        const result = await renameBookTitle({
            url: `/books/${bookId}`,
            title: newTitle,
        });

        if (!result.success) {
            return;
        }

        setBooks((prevBooks) =>
            prevBooks.map((book) =>
                book.id === bookId
                    ? { ...book, title: result.newBook.title }
                    : book,
            ),
        );
    }

    return (
        <>
            <h1>Library</h1>
            <div>
                <div>
                    <p>Search</p>
                    <input type="text" placeholder="search your library" />
                    <span>search</span>
                </div>
                <form onSubmit={handleUpload}>
                    <p> Upload </p>
                    <input
                        type="file"
                        accept=".pdf"
                        onChange={(event) =>
                            setSelectedFile(
                                event.currentTarget.files?.[0] ?? null,
                            )
                        }
                    />
                    <button
                        type="submit"
                        disabled={!selectedFile || isUploading}
                    >
                        {isUploading ? 'Uploading...' : 'Upload to library'}
                    </button>
                    {uploadError && <p role="alert">{uploadError}</p>}
                    {uploadMessage && <p>{uploadMessage}</p>}
                </form>
            </div>
            <div>
                {isLoading && <p>Loading books...</p>}
                {error && <p role="alert">Could not load books: {error}</p>}
                {!isLoading && !error && books.length === 0 && (
                    <p>Your library is empty.</p>
                )}
                {!error &&
                    books.map((book) => (
                        <Link to={`/chat/${book.id}`} key={book.id}>
                            <article key={book.id} className="border-1">
                                <h2>{book.title}</h2>
                                {book.page_count && (
                                    <p>{book.page_count} pages</p>
                                )}
                                <p>{`book's Status: ${book.status}`}</p>
                                <p onClick={() => delBook(book.id)}>
                                    Delete
                                </p>{' '}
                                <form
                                    onSubmit={() => handleTitleChange(book.id)}
                                >
                                    <p>rename title</p>
                                    <input
                                        value={newTitle}
                                        onChange={(e) =>
                                            setNewTitle(e.target.value)
                                        }
                                    />
                                    <button type="submit">rename</button>
                                </form>
                            </article>
                        </Link>
                    ))}
            </div>
        </>
    );
}
