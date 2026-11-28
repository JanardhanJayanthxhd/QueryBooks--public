import { useEffect, useState, type FormEvent } from 'react';
import type { JSX } from 'react/jsx-runtime';
import type { Book } from '../api/bookRequests';
import { getBooks, uploadBook } from '../api/bookRequests';

export default function Library(): JSX.Element {
    const [books, setBooks] = useState<Book[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [isUploading, setIsUploading] = useState(false);
    const [uploadError, setUploadError] = useState<string | null>(null);
    const [uploadMessage, setUploadMessage] = useState<string | null>(null);

    useEffect(() => {
        let ignoreResult = false;

        async function loadBooks() {
            const result = await getBooks({ url: '/books' });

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

        void loadBooks();
        return () => {
            ignoreResult = true;
        };
    }, []);

    async function handleUpload(event: FormEvent<HTMLFormElement>) {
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
                        <article key={book.id}>
                            <h2>{book.title}</h2>
                            <p>{book.original_filename}</p>
                            <p>{book.page_count} pages</p>
                        </article>
                    ))}
            </div>
        </>
    );
}
