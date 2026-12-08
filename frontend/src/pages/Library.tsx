import {
    useCallback,
    useEffect,
    useRef,
    useState,
    type SubmitEvent,
} from 'react';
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
import useNotifications from '../hooks/Notifications';
import ScrollToTopButton from '../components/ScrollToTopButton';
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

function getBookProgress(book: Book): number {
    if (book.status === 'ready') return 100;
    if (book.status !== 'processing') return 0;

    const totalChunks = book.chunk_count ?? 0;
    const embeddedChunks = book.embeddings_count ?? 0;

    if (totalChunks > 0) {
        const ratio = Math.min(1, Math.max(0, embeddedChunks / totalChunks));
        return Math.min(96, Math.round(10 + ratio * 86));
    }

    if (book.job?.status === 'RUNNING') {
        return 6;
    }

    return 0;
}

function getStatusLabel(book: Book, progress: number): string {
    if (book.status === 'deleting') return 'Deleting…';
    if (book.status === 'failed') return 'Processing failed';
    if (book.status === 'processing') {
        if ((book.chunk_count ?? 0) > 0) {
            return `Processing · ${progress}%`;
        }
        if (book.job?.status === 'RUNNING') {
            return `Preparing · ${progress}%`;
        }
        return 'Queued · 0%';
    }
    return '';
}

/**
 * Renders the library page and manages book loading, uploading, polling, deletion, and renaming.
 */
export default function Library(): JSX.Element {
    const [books, setBooks] = useState<Book[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [isUploading, setIsUploading] = useState(false);
    const [newTitle, setNewTitle] = useState<string>('');
    const [pendingBookIDs, setPendingBookIDs] = useState<number[]>([]);
    const [searchQuery, setSearchQuery] = useState('');
    const [isSearchExpanded, setIsSearchExpanded] = useState(false);
    const fileInputRef = useRef<HTMLInputElement>(null);
    const searchInputRef = useRef<HTMLInputElement>(null);
    const [editingBookID, setEditingBookID] = useState<number | null>(null);
    const notifiedCheckFailures = useRef(new Set<number>());
    const { notify } = useNotifications();
    const { user } = useUser();
    const editingBook = books.find((book) => book.id === editingBookID);

    useEffect(() => {
        if (isSearchExpanded) searchInputRef.current?.focus();
    }, [isSearchExpanded]);

    useEffect(() => {
        if (editingBookID === null) return;

        function handleKeyDown(event: KeyboardEvent) {
            if (event.key === 'Escape') {
                setEditingBookID(null);
                setNewTitle('');
            }
        }

        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, [editingBookID]);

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
                    if (result.statusCode === 404) {
                        notifiedCheckFailures.current.delete(id);
                        finished.push(id);
                        setBooks((prev) => prev.filter((b) => b.id !== id));
                        setEditingBookID((current) =>
                            current === id ? null : current,
                        );
                        return;
                    }
                    if (!notifiedCheckFailures.current.has(id)) {
                        errors.push(
                            `Could not check book ${id}: ${result.error}`,
                        );
                        notifiedCheckFailures.current.add(id);
                    }
                    return;
                }

                notifiedCheckFailures.current.delete(id);
                const book = result.book;
                setBooks((prev) =>
                    prev.some((b) => b.id === id)
                        ? prev.map((b) => (b.id === id ? book : b))
                        : [book, ...prev],
                );

                if (
                    book.status === 'processing' ||
                    book.status === 'deleting'
                ) {
                    return;
                }

                finished.push(id);
                if (book.status === 'ready') {
                    notify(`"${book.title}" is ready.`, 'success');
                } else {
                    const detail = book.job?.error
                        ? `: ${book.job.error}`
                        : '.';
                    errors.push(
                        `Processing failed for "${book.title}"${detail}`,
                    );
                }
            });

            if (errors.length) notify(errors.join(' '), 'error');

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
    }, [notify, pendingBookIDs]);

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
                const activeIDs = result.books
                    .filter(
                        (book) =>
                            book.status === 'processing' ||
                            book.status === 'deleting',
                    )
                    .map((book) => book.id);
                if (activeIDs.length > 0) {
                    setPendingBookIDs((prev) =>
                        Array.from(new Set([...prev, ...activeIDs])),
                    );
                }
            } else {
                setError(result.error);
                notify(`Could not load books: ${result.error}`);
            }
            setIsLoading(false);
        }

        void fetchBooks();
        return () => {
            ignoreResult = true;
        };
    }, [loadBooks, notify]);

    /**
     * Marks a book as deleting and tracks cleanup until removal.
     */
    async function delBook(id: number): Promise<void> {
        const result = await deleteBook({
            url: `/books/${id}`,
        });

        if (!result.success) {
            notify(`Could not delete the book: ${result.error}`, 'error');
            return;
        }

        if (editingBookID === id) {
            setEditingBookID(null);
            setNewTitle('');
        }

        setBooks((currentBooks) =>
            currentBooks.map((book) =>
                book.id === result.bookId
                    ? { ...book, status: 'deleting' }
                    : book,
            ),
        );
        notifiedCheckFailures.current.delete(result.bookId);
        setPendingBookIDs((pendingIDs) =>
            pendingIDs.includes(result.bookId)
                ? pendingIDs
                : [...pendingIDs, result.bookId],
        );
    }

    function cancelFileSelection(): void {
        setSelectedFile(null);
        if (fileInputRef.current) fileInputRef.current.value = '';
    }

    /**
     * Uploads the selected PDF and starts tracking its processing status.
     */
    async function handleUpload(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        if (!selectedFile) {
            notify('Choose a PDF file to upload.', 'error');
            return;
        }
        if (!selectedFile.name.toLowerCase().endsWith('.pdf')) {
            notify('Only .pdf files are supported.', 'error');
            return;
        }

        const form = event.currentTarget;
        setIsUploading(true);

        try {
            const result = await uploadBook(selectedFile);
            if (!result.success) {
                notify(result.error, 'error');
                return;
            }
            setPendingBookIDs((prevIDs) =>
                prevIDs.includes(result.bookId)
                    ? prevIDs
                    : [...prevIDs, result.bookId],
            );

            const booksResult = await getBooks({ url: '/books' });
            if (booksResult.success) {
                setBooks(booksResult.books);
                setError(null);
                setIsLoading(false);
            } else {
                notify(
                    `Upload accepted, but the library could not be refreshed: ${booksResult.error}`,
                    'error',
                );
            }

            notify('Upload accepted. The book is being processed.', 'success');
            setSelectedFile(null);
            if (fileInputRef.current) fileInputRef.current.value = '';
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
            notify('Enter a title before saving.');
            return;
        }

        const result = await renameBookTitle({
            url: `/books/${bookId}`,
            title,
        });

        if (!result.success) {
            notify(`Could not rename the book: ${result.error}`);
            return;
        }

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
            <section className="grid grid-cols-1 items-start gap-y-5 lg:grid-cols-[minmax(0,1fr)_auto] lg:gap-x-8 lg:gap-y-0">
                <div className="min-w-0 lg:col-start-1 lg:row-start-1">
                    <h1 className="m-0 font-heading text-[clamp(2.35rem,8vw,4rem)] leading-none font-semibold tracking-[-0.075em]">
                        {user?.name ? `${user.name}'s Library` : 'Your Library'}
                    </h1>
                    <p className="mt-3 mb-0 text-sm text-app-muted">
                        {books.length} {books.length === 1 ? 'book' : 'books'}{' '}
                        in your collection
                    </p>
                </div>
                <form
                    className="flex w-full flex-col items-stretch gap-2 lg:col-start-2 lg:row-start-1 lg:w-auto lg:flex-row lg:flex-wrap lg:items-center lg:justify-end"
                    onSubmit={handleUpload}
                >
                    <label
                        className={`${buttonOutline} w-full cursor-pointer lg:w-auto`}
                    >
                        <input
                            ref={fileInputRef}
                            className="sr-only"
                            type="file"
                            accept=".pdf,application/pdf"
                            onChange={(event) =>
                                setSelectedFile(
                                    event.currentTarget.files?.[0] ?? null,
                                )
                            }
                        />
                        Choose a PDF
                    </label>
                    {selectedFile && (
                        <>
                            <span
                                className="w-full truncate text-xs text-app-muted lg:w-auto lg:max-w-[180px]"
                                title={selectedFile.name}
                            >
                                {selectedFile.name}
                            </span>
                            <button
                                type="button"
                                className={`${buttonOutline} min-h-10 w-full px-3 text-xs lg:w-auto`}
                                onClick={cancelFileSelection}
                            >
                                Cancel
                            </button>
                            <button
                                type="submit"
                                className={`${buttonPrimary} w-full lg:w-auto`}
                                disabled={isUploading}
                            >
                                {isUploading ? 'Uploading…' : 'Add a book'}
                            </button>
                        </>
                    )}
                </form>
                <section
                    className="mb-7 flex w-full max-w-[520px] lg:col-start-1 lg:row-start-2 lg:mt-5 lg:mb-9"
                    aria-label="Library tools"
                >
                    <div
                        className={`flex h-12 overflow-hidden rounded-xl border border-app-border/80 bg-app-surface/50 transition-[width,background-color,border-color] duration-300 ease-out focus-within:border-app-primary hover:border-app-primary/60 ${
                            isSearchExpanded ? 'w-full' : 'w-12'
                        }`}
                    >
                        <button
                            type="button"
                            className="grid size-12 shrink-0 place-items-center border-0 bg-transparent text-app-muted transition hover:text-app-primary"
                            onClick={() => setIsSearchExpanded(true)}
                            aria-label="Open library search"
                            aria-expanded={isSearchExpanded}
                            aria-controls="library-search-input"
                        >
                            <svg
                                className="size-5 fill-none stroke-current stroke-[1.7]"
                                viewBox="0 0 24 24"
                                aria-hidden="true"
                            >
                                <circle cx="11" cy="11" r="6.5" />
                                <path d="m16 16 4 4" />
                            </svg>
                        </button>
                        <input
                            ref={searchInputRef}
                            className={`min-w-0 flex-1 border-0 bg-transparent text-sm text-app-text outline-none placeholder:text-app-muted transition-[width,opacity] duration-200 focus-visible:outline-none ${
                                isSearchExpanded
                                    ? 'w-full pr-2 opacity-100'
                                    : 'pointer-events-none w-0 p-0 opacity-0'
                            }`}
                            id="library-search-input"
                            type="text"
                            role="searchbox"
                            value={searchQuery}
                            onChange={(event) =>
                                setSearchQuery(event.target.value)
                            }
                            placeholder="Search your library"
                            aria-label="Search your library"
                            aria-hidden={!isSearchExpanded}
                            tabIndex={isSearchExpanded ? 0 : -1}
                            onKeyDown={(event) => {
                                if (event.key === 'Escape') {
                                    setSearchQuery('');
                                    setIsSearchExpanded(false);
                                }
                            }}
                        />
                        {isSearchExpanded && (
                            <button
                                type="button"
                                className="mr-1 grid size-10 shrink-0 place-items-center self-center rounded-full border-0 bg-transparent text-xl leading-none text-app-muted transition hover:bg-app-background hover:text-app-text"
                                onClick={() => {
                                    setSearchQuery('');
                                    setIsSearchExpanded(false);
                                }}
                                aria-label="Close library search"
                            >
                                ×
                            </button>
                        )}
                    </div>
                </section>
            </section>

            {isLoading && (
                <p className="py-16 text-center text-app-muted">
                    Loading your books…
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
            {!isLoading &&
                !error &&
                books.length > 0 &&
                visibleBooks.length === 0 && (
                    <p className="px-5 py-16 text-center text-app-muted">
                        No books match “{searchQuery}”.
                    </p>
                )}
            {!error && visibleBooks.length > 0 && (
                <section
                    className="grid grid-cols-2 gap-3 sm:grid-cols-[repeat(auto-fill,minmax(190px,1fr))] sm:gap-6"
                    aria-label="Your books"
                >
                    {visibleBooks.map((book, index) => {
                        const ready = book.status === 'ready';
                        const isProcessing = book.status === 'processing';
                        const isDeleting = book.status === 'deleting';
                        const isFailed = book.status === 'failed';
                        const canRename = ready;
                        const canDelete = !isDeleting;
                        const tone = coverTones[index % coverTones.length];
                        const progress = getBookProgress(book);
                        const statusLabel = getStatusLabel(book, progress);

                        return (
                            <article
                                className="group relative aspect-[0.74] min-w-0 overflow-hidden rounded-2xl bg-app-surface shadow-lg shadow-black/10"
                                key={book.id}
                            >
                                <div
                                    aria-hidden="true"
                                    className={`pointer-events-none absolute inset-0 grayscale ${
                                        isDeleting ? 'opacity-65' : ''
                                    } ${tone}`}
                                />
                                <div
                                    aria-hidden="true"
                                    className={`pointer-events-none absolute inset-0 transition-[clip-path,filter] duration-700 ease-out motion-reduce:transition-none ${
                                        ready ? 'group-hover:brightness-75' : ''
                                    } ${tone}`}
                                    style={{
                                        clipPath: `inset(${100 - progress}% 0 0 0)`,
                                    }}
                                />
                                {isProcessing &&
                                    progress > 0 &&
                                    progress < 100 && (
                                        <div
                                            aria-hidden="true"
                                            className="pointer-events-none absolute inset-x-0 h-[2px] bg-white/70 shadow-[0_0_8px_rgba(255,255,255,0.65)] transition-[bottom] duration-700 ease-out motion-reduce:transition-none"
                                            style={{ bottom: `${progress}%` }}
                                        />
                                    )}
                                {ready ? (
                                    <Link
                                        to={`/chat/${book.id}`}
                                        className="relative z-10 flex h-full w-full flex-col justify-between overflow-hidden rounded-2xl border border-white/30 bg-transparent p-3 text-white transition duration-200 sm:p-5"
                                        aria-label={`Open ${book.title}`}
                                    >
                                        <span className="line-clamp-4 break-words font-heading text-[clamp(1rem,5vw,1.8rem)] leading-tight font-semibold tracking-[-0.055em]">
                                            {book.title}
                                        </span>
                                    </Link>
                                ) : (
                                    <div
                                        className={`relative z-10 flex h-full w-full cursor-not-allowed flex-col justify-between overflow-hidden rounded-2xl border border-white/30 bg-transparent p-3 text-white sm:p-5 ${
                                            isDeleting ? 'opacity-75' : ''
                                        }`}
                                        aria-disabled="true"
                                    >
                                        <span
                                            className={`inline-flex w-fit max-w-full items-center gap-1.5 rounded-full border border-white/20 px-2.5 py-1.5 text-[10px] font-semibold text-white backdrop-blur-md sm:text-xs ${
                                                isFailed
                                                    ? 'bg-red-900/80'
                                                    : 'bg-slate-950/75'
                                            }`}
                                            title={
                                                isProcessing &&
                                                (book.chunk_count ?? 0) > 0
                                                    ? `${book.embeddings_count}/${book.chunk_count} chunks embedded`
                                                    : isFailed
                                                      ? (book.job?.error ??
                                                        undefined)
                                                      : undefined
                                            }
                                        >
                                            {isProcessing && (
                                                <span
                                                    aria-hidden="true"
                                                    className="inline-block size-1.5 shrink-0 animate-pulse rounded-full bg-emerald-400"
                                                />
                                            )}
                                            <span className="truncate">
                                                {statusLabel}
                                            </span>
                                        </span>
                                        <span className="line-clamp-4 break-words font-heading text-[clamp(1rem,5vw,1.8rem)] leading-tight font-semibold tracking-[-0.055em]">
                                            {book.title}
                                        </span>
                                    </div>
                                )}
                                {editingBookID !== book.id && (
                                    <div className="pointer-events-auto absolute inset-x-0 bottom-0 z-20 grid grid-cols-2 overflow-hidden rounded-b-2xl opacity-100 transition duration-150 sm:pointer-events-none sm:opacity-0 sm:group-hover:pointer-events-auto sm:group-hover:opacity-100 sm:group-focus-within:pointer-events-auto sm:group-focus-within:opacity-100">
                                        <button
                                            type="button"
                                            disabled={!canRename}
                                            title={
                                                !canRename
                                                    ? 'Available once processing finishes'
                                                    : undefined
                                            }
                                            className={`${buttonGlass} min-h-10 rounded-tl-none rounded-tr-none rounded-br-none rounded-bl-2xl px-2 text-xs disabled:hover:translate-y-0 disabled:hover:bg-white/10 sm:min-h-11`}
                                            onClick={() => {
                                                if (!canRename) return;
                                                setEditingBookID(book.id);
                                                setNewTitle(book.title);
                                            }}
                                        >
                                            Rename
                                        </button>
                                        <button
                                            type="button"
                                            disabled={!canDelete}
                                            className={`${buttonDanger} min-h-10 rounded-tl-none rounded-tr-none rounded-bl-none rounded-br-2xl border-l border-white/20 px-2 text-xs disabled:hover:translate-y-0 disabled:hover:bg-red-950/70 sm:min-h-11`}
                                            onClick={() => {
                                                if (!canDelete) return;
                                                void delBook(book.id);
                                            }}
                                        >
                                            {isDeleting
                                                ? 'Deleting…'
                                                : 'Delete'}
                                        </button>
                                    </div>
                                )}
                            </article>
                        );
                    })}
                </section>
            )}
            {editingBook && (
                <div
                    className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4 backdrop-blur-md"
                    onMouseDown={(event) => {
                        if (event.target === event.currentTarget) {
                            setEditingBookID(null);
                            setNewTitle('');
                        }
                    }}
                >
                    <section
                        className="relative w-full max-w-md rounded-2xl border border-app-border bg-app-surface p-6 text-app-text shadow-2xl shadow-black/30 sm:p-8"
                        role="dialog"
                        aria-modal="true"
                        aria-labelledby="rename-book-heading"
                    >
                        <button
                            type="button"
                            className="absolute top-3 right-3 inline-flex size-10 items-center justify-center rounded-full text-2xl leading-none text-app-muted transition hover:bg-app-background hover:text-app-text focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-app-primary"
                            onClick={() => {
                                setEditingBookID(null);
                                setNewTitle('');
                            }}
                            aria-label="Close rename form"
                        >
                            ×
                        </button>
                        <h2
                            className="mb-1 pr-10 font-heading text-2xl font-semibold tracking-tight"
                            id="rename-book-heading"
                        >
                            Rename book
                        </h2>
                        <p className="mb-6 text-sm text-app-muted">
                            Update the title for “{editingBook.title}”.
                        </p>
                        <form
                            className="grid gap-4"
                            onSubmit={(event) =>
                                void handleTitleChange(event, editingBook.id)
                            }
                        >
                            <label
                                className="text-sm font-semibold"
                                htmlFor="rename-book-title"
                            >
                                Book title
                            </label>
                            <input
                                className={textInput}
                                id="rename-book-title"
                                value={newTitle}
                                onChange={(event) =>
                                    setNewTitle(event.target.value)
                                }
                                autoFocus
                                required
                            />
                            <div className="mt-2 flex justify-end gap-3">
                                <button
                                    type="button"
                                    className={buttonOutline}
                                    onClick={() => {
                                        setEditingBookID(null);
                                        setNewTitle('');
                                    }}
                                >
                                    Cancel
                                </button>
                                <button type="submit" className={buttonPrimary}>
                                    Save title
                                </button>
                            </div>
                        </form>
                    </section>
                </div>
            )}
            <ScrollToTopButton />
        </main>
    );
}
