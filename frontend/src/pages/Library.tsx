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
import useUser from '../hooks/User';
import {
    buttonDanger,
    buttonOutline,
    buttonPrimary,
    buttonGlass,
    textInput,
} from '../styles';

const coverTones = [
    'bg-gradient-to-br from-[#865d46] to-[#342c32]',
    'bg-gradient-to-br from-[#365479] to-[#1d2949]',
    'bg-gradient-to-br from-[#8c4e6f] to-[#412641]',
    'bg-gradient-to-br from-[#42675e] to-[#1e3c3a]',
    'bg-gradient-to-br from-[#956a42] to-[#503a32]',
    'bg-gradient-to-br from-[#68618b] to-[#312e4e]',
];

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
    const [searchQuery, setSearchQuery] = useState('');
    const [editingBookID, setEditingBookID] = useState<number | null>(null);
    const [actionError, setActionError] = useState<string | null>(null);
    const { user } = useUser();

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
        const result = await deleteBook({
            url: `/books/${id}`,
        });

        if (!result.success) {
            setActionError(`Could not delete the book: ${result.error}`);
            return;
        }

        setActionError(null);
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
    async function handleTitleChange(
        event: SubmitEvent<HTMLFormElement>,
        bookId: number,
    ): Promise<void> {
        event.preventDefault();
        const title = newTitle.trim();
        if (!title) {
            setActionError('Enter a title before saving.');
            return;
        }

        const result = await renameBookTitle({
            url: `/books/${bookId}`,
            title,
        });

        if (!result.success) {
            setActionError(`Could not rename the book: ${result.error}`);
            return;
        }

        setActionError(null);
        setEditingBookID(null);
        setNewTitle('');
        setBooks((prevBooks) =>
            prevBooks.map((book) =>
                book.id === bookId
                    ? { ...book, title: result.newBook.title }
                    : book,
            ),
        );
    }

    const visibleBooks = books.filter((book) => {
        const query = searchQuery.trim().toLocaleLowerCase();
        return (
            !query ||
            book.title.toLocaleLowerCase().includes(query) ||
            book.original_filename.toLocaleLowerCase().includes(query)
        );
    });

    return (
        <main className="mx-auto w-[calc(100%-34px)] max-w-[1210px] py-10 sm:w-[calc(100%-48px)] sm:py-16">
            <section className="flex flex-col items-start justify-between gap-6 sm:flex-row sm:items-end">
                <div>
                    <p className="mb-3 font-heading text-xs font-bold tracking-[0.12em] text-app-primary uppercase">
                        Your reading room
                    </p>
                    <h1 className="m-0 font-heading text-[clamp(2.35rem,8vw,4rem)] leading-none font-semibold tracking-[-0.075em]">
                        {user?.name ? `${user.name}'s Library` : 'Your Library'}
                    </h1>
                    <p className="mt-3 mb-0 text-sm text-app-muted">
                        {books.length} {books.length === 1 ? 'book' : 'books'} in your collection
                    </p>
                </div>
                <form className="flex w-full items-center gap-2.5 sm:w-auto" onSubmit={handleUpload}>
                    <label className={`${buttonOutline} min-w-0 max-w-[225px] flex-1 cursor-pointer truncate sm:flex-none`}>
                        <input
                            className="sr-only"
                            type="file"
                            accept=".pdf,application/pdf"
                            onChange={(event) =>
                                setSelectedFile(
                                    event.currentTarget.files?.[0] ?? null,
                                )
                            }
                        />
                        {selectedFile ? selectedFile.name : 'Choose a PDF'}
                    </label>
                    <button
                        type="submit"
                        className={buttonPrimary}
                        disabled={!selectedFile || isUploading}
                    >
                        {isUploading ? 'Uploading…' : 'Add a book'}
                    </button>
                </form>
            </section>

            <section className="my-7 flex justify-end sm:my-9" aria-label="Library tools">
                <label className="flex min-h-12 w-full items-center gap-2.5 rounded-xl border border-app-border bg-app-surface px-3.5 focus-within:border-app-primary sm:max-w-[380px]">
                    <svg className="size-5 shrink-0 fill-none stroke-app-muted stroke-[1.7]" viewBox="0 0 24 24" aria-hidden="true">
                        <circle cx="11" cy="11" r="6.5" />
                        <path d="m16 16 4 4" />
                    </svg>
                    <input
                        className="w-full min-w-0 border-0 bg-transparent text-sm text-app-text outline-none placeholder:text-app-muted"
                        type="search"
                        value={searchQuery}
                        onChange={(event) => setSearchQuery(event.target.value)}
                        placeholder="Search your library"
                        aria-label="Search your library"
                    />
                    {searchQuery && (
                        <button
                            type="button"
                            className="cursor-pointer border-0 bg-transparent text-2xl leading-none text-app-muted"
                            onClick={() => setSearchQuery('')}
                            aria-label="Clear search"
                        >
                            ×
                        </button>
                    )}
                </label>
            </section>

            {(uploadError || actionError) && (
                <p className="my-3 text-sm leading-6 text-app-danger" role="alert">
                    {uploadError || actionError}
                </p>
            )}
            {uploadMessage && (
                <p className="my-3 text-sm leading-6 text-app-success" role="status">
                    {uploadMessage}
                </p>
            )}
            {isLoading && <p className="py-16 text-center text-app-muted">Loading your books…</p>}
            {error && (
                <p className="my-3 text-sm leading-6 text-app-danger" role="alert">
                    Could not load books: {error}
                </p>
            )}
            {!isLoading && !error && books.length === 0 && (
                <div className="px-5 py-16 text-center text-app-muted">
                    <h2 className="mb-2 font-heading text-2xl font-semibold tracking-tight text-app-text">
                        Your library is ready for its first book.
                    </h2>
                    <p className="m-0">Choose a PDF above to get started.</p>
                </div>
            )}
            {!isLoading && !error && books.length > 0 && visibleBooks.length === 0 && (
                <p className="px-5 py-16 text-center text-app-muted">
                    No books match “{searchQuery}”.
                </p>
            )}
            {!error && visibleBooks.length > 0 && (
                <section className="grid grid-cols-2 gap-3 sm:grid-cols-[repeat(auto-fill,minmax(190px,1fr))] sm:gap-6" aria-label="Your books">
                    {visibleBooks.map((book, index) => {
                        const ready = book.status === 'ready';
                        return (
                            <article
                                className="group relative aspect-[0.74] min-w-0 overflow-visible rounded-2xl bg-app-surface shadow-lg shadow-black/10"
                                key={book.id}
                            >
                                {ready ? (
                                    <Link
                                        to={`/chat/${book.id}`}
                                        className={`relative flex h-full w-full flex-col justify-between overflow-hidden rounded-2xl border border-white/30 p-3 text-white transition duration-200 hover:brightness-75 sm:p-5 ${coverTones[index % coverTones.length]}`}
                                        aria-label={`Open ${book.title}`}
                                    >
                                        <span className="w-fit rounded-full border border-white/40 px-2 py-1 font-heading text-[10px] font-semibold tracking-widest">
                                            QB
                                        </span>
                                        <span className="line-clamp-4 break-words font-heading text-[clamp(1rem,5vw,1.8rem)] leading-tight font-semibold tracking-[-0.055em]">
                                            {book.title}
                                        </span>
                                        <span className="text-[8px] font-semibold tracking-[0.16em] text-white/75 sm:text-[9px]">
                                            QUERYBOOKS EDITION
                                        </span>
                                    </Link>
                                ) : (
                                    <div
                                        className={`relative flex h-full w-full cursor-not-allowed flex-col justify-between overflow-hidden rounded-2xl border border-white/30 p-3 text-white saturate-50 sm:p-5 ${coverTones[index % coverTones.length]}`}
                                        aria-disabled="true"
                                    >
                                        <span className="w-fit rounded-full border border-white/40 px-2 py-1 font-heading text-[10px] font-semibold tracking-widest">
                                            QB
                                        </span>
                                        <span className="line-clamp-4 break-words font-heading text-[clamp(1rem,5vw,1.8rem)] leading-tight font-semibold tracking-[-0.055em]">
                                            {book.title}
                                        </span>
                                        <span className="text-[8px] font-semibold tracking-[0.16em] text-white/75 sm:text-[9px]">
                                            QUERYBOOKS EDITION
                                        </span>
                                        <span
                                            className={`absolute bottom-10 left-3 max-w-[calc(100%-24px)] rounded-full border border-white/20 px-2.5 py-1.5 text-[10px] font-semibold text-white backdrop-blur-md sm:left-4 sm:text-xs ${book.status === 'failed' ? 'bg-red-900/80' : 'bg-slate-950/75'}`}
                                        >
                                            {book.status === 'processing'
                                                ? 'Being prepared'
                                                : 'Processing failed'}
                                        </span>
                                    </div>
                                )}
                                <div className="pointer-events-none absolute top-2 right-2 left-2 z-10 flex justify-center gap-1 opacity-0 transition duration-150 group-hover:pointer-events-auto group-hover:opacity-100 group-focus-within:pointer-events-auto group-focus-within:opacity-100 sm:top-3 sm:right-3 sm:left-3 sm:gap-2">
                                    <button
                                        type="button"
                                        className={`${buttonGlass} pointer-events-auto min-h-8 rounded-lg px-2 text-[11px] sm:min-h-9 sm:px-3 sm:text-xs`}
                                        onClick={() => {
                                            setEditingBookID(book.id);
                                            setNewTitle(book.title);
                                            setActionError(null);
                                        }}
                                    >
                                        Rename
                                    </button>
                                    <button
                                        type="button"
                                        className={`${buttonDanger} pointer-events-auto min-h-8 rounded-lg px-2 text-[11px] sm:min-h-9 sm:px-3 sm:text-xs`}
                                        onClick={() => void delBook(book.id)}
                                    >
                                        Delete
                                    </button>
                                </div>
                                {editingBookID === book.id && (
                                    <form
                                        className="absolute -right-2 -bottom-2 -left-2 z-20 grid gap-2 rounded-xl border border-app-border bg-app-surface p-3 shadow-xl shadow-black/20"
                                        onSubmit={(event) =>
                                            void handleTitleChange(event, book.id)
                                        }
                                    >
                                        <label className="text-xs font-semibold" htmlFor={`rename-${book.id}`}>
                                            Book title
                                        </label>
                                        <input
                                            className={`${textInput} min-h-10 px-2.5`}
                                            id={`rename-${book.id}`}
                                            value={newTitle}
                                            onChange={(event) =>
                                                setNewTitle(event.target.value)
                                            }
                                            autoFocus
                                            required
                                        />
                                        <div className="flex justify-end gap-2">
                                            <button
                                                type="button"
                                                className={`${buttonOutline} min-h-8 rounded-lg px-2.5 text-xs`}
                                                onClick={() => {
                                                    setEditingBookID(null);
                                                    setNewTitle('');
                                                }}
                                            >
                                                Cancel
                                            </button>
                                            <button
                                                type="submit"
                                                className={`${buttonPrimary} min-h-8 rounded-lg px-2.5 text-xs`}
                                            >
                                                Save
                                            </button>
                                        </div>
                                    </form>
                                )}
                            </article>
                        );
                    })}
                </section>
            )}
        </main>
    );
}
