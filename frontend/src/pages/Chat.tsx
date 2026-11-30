import { useState } from 'react';
import { useParams } from 'react-router';
import type { JSX } from 'react/jsx-runtime';

type History = {
    role: 'user' | 'assistant';
    content: string;
};

export default function Chat(): JSX.Element {
    const [query, setQuery] = useState<string>('');
    const [history, setHistory] = useState<History[]>([]);
    const { bookID } = useParams();

    function handleQuery() {}
    return (
        <>
            <h1>Chat page</h1>
            {bookID && <p>BOOK ID: {bookID}</p>}
            <hr />
            <div>
                <div></div>
                <form onSubmit={handleQuery}>
                    <input
                        value={query}
                        onChange={(e) => setQuery(e.target.value)}
                        type="text"
                        name="query"
                    />
                    <button type="submit">ask</button>
                </form>
            </div>
        </>
    );
}
