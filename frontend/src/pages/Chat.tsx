import { useParams } from 'react-router';
import type { JSX } from 'react/jsx-runtime';

export default function Chat(): JSX.Element {
    const { bookID } = useParams();
    return (
        <>
            <h1>Chat page</h1>
            {bookID && <p>BOOK ID: {bookID}</p>}
        </>
    );
}
