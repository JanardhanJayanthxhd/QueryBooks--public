import {
    useEffect,
    useState,
    type KeyboardEvent,
    type SubmitEvent,
} from 'react';
import { useParams } from 'react-router';
import type { JSX } from 'react/jsx-runtime';
import type { History } from '../types/constants';
import { fetchAIResponse } from '../api/chatRequests';
import { getBookById, type Book } from '../api/bookRequests';
import useNotifications from '../hooks/Notifications';
import { buttonPrimary } from '../styles';

const defaultQuestions = [
    'Who is the author of this book? Describe the author.',
    'Summarize the first chapter, including any examples.',
    'List all the chapters in this book.',
];

export default function Chat(): JSX.Element {
    const [query, setQuery] = useState('');
    const [history, setHistory] = useState<History[]>([]);
    const [isSending, setIsSending] = useState(false);
    const [book, setBook] = useState<Book | null>(null);
    const [bookError, setBookError] = useState<string | null>(null);
    const { notify } = useNotifications();
    const { bookID } = useParams();

    async function sendQuery(queryText: string): Promise<void> {
        const parsedBookID = Number(bookID);
        const submittedQuery = queryText.trim();

        if (
            !Number.isInteger(parsedBookID) ||
            parsedBookID <= 0 ||
            !submittedQuery ||
            isSending
        ) {
            return;
        }

        setIsSending(true);
        setQuery('');
        setHistory((previousHistory) => [
            ...previousHistory,
            { role: 'user', content: submittedQuery },
        ]);

        try {
            const result = await fetchAIResponse({
                url: '/chat',
                bookID: parsedBookID,
                query: submittedQuery,
                history,
            });

            if (!result.success) {
                notify(result.error);
                return;
            }

            setHistory((previousHistory) => [
                ...previousHistory,
                { role: 'assistant', content: result.result },
            ]);
        } finally {
            setIsSending(false);
        }
    }

    async function handleQuery(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        await sendQuery(query);
    }

    function handleComposerKeyDown(
        event: KeyboardEvent<HTMLTextAreaElement>,
    ): void {
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault();
            event.currentTarget.form?.requestSubmit();
        }
    }

    useEffect(() => {
        if (!bookID) return;

        let cancelled = false;

        async function loadBook() {
            const result = await getBookById({ url: `/books/${bookID}` });
            if (cancelled) return;

            setBook(null);
            setBookError(null);
            setHistory([]);
            if (result.success) {
                setBook(result.book);
            } else {
                setBookError(result.error);
                notify(`Could not load this book: ${result.error}`);
            }
        }

        void loadBook();
        return () => {
            cancelled = true;
        };
    }, [bookID, notify]);

    return (
        <main className="mx-auto flex min-h-[calc(100dvh-121px)] w-[calc(100%-28px)] max-w-[1020px] flex-col sm:w-[calc(100%-40px)]">
            <section className="mx-auto flex w-full max-w-[1020px] flex-1 flex-col py-4 sm:py-7">
                {book && (
                    <p
                        className="mx-auto mb-2 w-full max-w-[760px] truncate px-1 text-xs text-app-muted"
                        title={book.title}
                    >
                        {book.title}
                    </p>
                )}
                <div className="flex-1">
                    {!bookError && !book && (
                        <p className="mx-auto flex min-h-full w-full max-w-[760px] items-center justify-center py-16 text-center text-sm text-app-muted">
                            Opening your book…
                        </p>
                    )}
                    {book && history.length === 0 && (
                        <div className="mx-auto flex min-h-full w-full max-w-[760px] flex-col items-center justify-center px-4 py-12 text-center text-app-muted">
                            <p className="m-0 font-heading text-lg font-semibold text-app-text">
                                What would you like to know?
                            </p>
                            <div className="mt-7 grid w-full max-w-[680px] grid-cols-1 items-start gap-3 text-left sm:grid-cols-3">
                                {defaultQuestions.map((question) => (
                                    <button
                                        className="flex items-start gap-3 rounded-2xl border border-app-border bg-app-surface p-4 text-left text-sm leading-6 text-app-text shadow-sm shadow-black/5 transition hover:-translate-y-1 hover:border-app-primary hover:shadow-md disabled:cursor-wait disabled:opacity-60"
                                        key={question}
                                        type="button"
                                        onClick={() => void sendQuery(question)}
                                        disabled={isSending}
                                    >
                                        <span>{question}</span>
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}
                    {history.length > 0 && (
                        <div
                            className="mx-auto flex w-full max-w-[760px] flex-col gap-6 py-7"
                            aria-live="polite"
                        >
                            {history.map((message, index) => (
                                <article
                                    className={`flex items-start gap-3 ${message.role === 'user' ? 'justify-end' : ''}`}
                                    key={`${index}-${message.role}`}
                                >
                                    {message.role === 'assistant' && (
                                        <span
                                            className="grid size-[30px] shrink-0 place-items-center rounded-full border border-app-border bg-app-surface font-heading text-[9px] font-bold text-app-primary"
                                            aria-hidden="true"
                                        >
                                            QB
                                        </span>
                                    )}
                                    <p
                                        className={`m-0 max-w-[90%] text-sm leading-7 whitespace-pre-wrap sm:max-w-[86%] sm:text-base ${message.role === 'user' ? 'rounded-[19px] rounded-br-[5px] bg-app-primary px-4 py-3 text-white' : 'pt-1.5 text-app-text'}`}
                                    >
                                        {message.content}
                                    </p>
                                </article>
                            ))}
                            {isSending && (
                                <div
                                    className="flex items-center gap-1.5 py-1 pl-10"
                                    role="status"
                                >
                                    <span className="size-1.5 animate-bounce rounded-full bg-app-muted/60" />
                                    <span className="size-1.5 animate-bounce rounded-full bg-app-muted/60 [animation-delay:120ms]" />
                                    <span className="size-1.5 animate-bounce rounded-full bg-app-muted/60 [animation-delay:240ms]" />
                                    <span className="sr-only">Thinking</span>
                                </div>
                            )}
                        </div>
                    )}
                </div>
                <form
                    className="mx-auto mt-3 flex min-h-[62px] w-full max-w-[760px] shrink-0 items-end gap-2 rounded-[18px] border border-app-border bg-app-surface p-2.5 pl-3.5 shadow-lg shadow-black/5 transition focus-within:border-app-primary sm:gap-3 sm:pl-[17px]"
                    onSubmit={handleQuery}
                >
                    <textarea
                        className="min-h-[42px] max-h-[180px] w-full resize-y border-0 bg-transparent py-2.5 text-sm leading-5 text-app-text outline-none placeholder:text-app-muted focus-visible:outline-none"
                        value={query}
                        onChange={(event) => setQuery(event.target.value)}
                        onKeyDown={handleComposerKeyDown}
                        name="query"
                        placeholder="Ask questions..."
                        aria-label="Ask a questions"
                        rows={1}
                        disabled={!book || isSending}
                    />
                    <button
                        type="submit"
                        className={`${buttonPrimary} min-h-10 shrink-0 rounded-xl px-3 text-xs sm:min-h-11 sm:px-4 sm:text-sm`}
                        disabled={isSending || !query.trim() || !book}
                        aria-label={
                            isSending ? 'Asking question' : 'Send question'
                        }
                    >
                        {isSending ? 'Thinking…' : 'Ask'}
                        {!isSending && <span aria-hidden="true">↗</span>}
                    </button>
                </form>
            </section>
        </main>
    );
}
