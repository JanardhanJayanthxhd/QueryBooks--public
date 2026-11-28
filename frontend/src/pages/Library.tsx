import { useEffect, useState } from 'react';
import type { JSX } from 'react/jsx-runtime';
import type { Book } from '../api/bookRequests';
import { getBooks } from '../api/bookRequests';

export default function Library(): JSX.Element {
    const [books, setBooks] = useState<Book[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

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

    return (
        <>
            <h1>Library</h1>
            <div>
                <div>
                    <p>Search</p>
                    <input type="text" placeholder="search your library" />
                    <span>search</span>
                </div>
                <div>
                    <p> Upload </p>
                    <input type="file" />
                    <span>upload to library</span>
                </div>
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
