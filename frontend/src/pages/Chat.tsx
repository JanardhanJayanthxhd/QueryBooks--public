import { useEffect, useState, type SubmitEvent } from 'react';
import { useParams } from 'react-router';
import type { JSX } from 'react/jsx-runtime';
import type { History } from '../types/constants';
import { fetchAIResponse } from '../api/chatRequests';
import { getBookById, type Book } from '../api/bookRequests';

export default function Chat(): JSX.Element {
    const [query, setQuery] = useState<string>('');
    const [history, setHistory] = useState<History[]>([]);
    const [isSending, setIsSending] = useState<boolean>(false);
    const [error, setError] = useState<string | null>(null);
    const [book, setBook] = useState<Book | null>(null);
    const [bookError, setBookError] = useState<string | null>(null);
    const { bookID } = useParams();

    async function handleQuery(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        const parsedBookID = Number(bookID);
        const submittedQuery = query.trim();

        if (
            !Number.isInteger(parsedBookID) ||
            parsedBookID <= 0 ||
            !submittedQuery ||
            isSending
        ) {
            return;
        }

        setIsSending(true);
        setError(null);
        try {
            const result = await fetchAIResponse({
                url: '/chat',
                bookID: parsedBookID,
                query: submittedQuery,
                history,
            });

            if (!result.success) {
                setError(result.error);
                return;
            }

            setHistory((prevHistory) => [
                ...prevHistory,
                { role: 'user', content: submittedQuery },
                { role: 'assistant', content: result.result },
            ]);
            setQuery('');
        } finally {
            setIsSending(false);
        }
    }

    useEffect(() => {
        if (!bookID) return;

        let cancelled = false;

        async function loadBook() {
            const result = await getBookById({ url: `/books/${bookID}` });

            if (cancelled) return;

            if (result.success) {
                setBook(result.book);
            } else {
                setBookError(result.error);
            }
        }

        void loadBook();
        return () => {
            cancelled = true;
        };
    }, [bookID]);

    return (
        <>
            <h1>Chat page</h1>
            {book && !bookError && <p>title: {book.title}</p>}
            {bookError && <p role="alert">{bookError}</p>}
            {bookID && <p>BOOK ID: {bookID}</p>}
            <hr />
            <div>
                <div>
                    {history.map((message, index) => (
                        <div className="border-3 my-5" key={index}>
                            <p>role: {message.role}</p>
                            <p>{message.content}</p>
                        </div>
                    ))}
                </div>
                <form onSubmit={handleQuery}>
                    <input
                        value={query}
                        onChange={(e) => setQuery(e.target.value)}
                        type="text"
                        name="query"
                    />
                    <button type="submit" disabled={isSending || !query.trim()}>
                        {isSending ? 'Asking...' : 'Ask'}
                    </button>
                    {error && <p role="alert">{error}</p>}
                </form>
            </div>
        </>
    );
}
