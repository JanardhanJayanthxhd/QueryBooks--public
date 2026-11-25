import { useState } from 'react';
import type { ColorModes } from './types/constants';
import type { JSX } from 'react';

function App(): JSX.Element {
    const [colorMode, setColorMode] = useState<ColorModes>('dark');

    function updateColorMode(): void {
        setColorMode((prev) => (prev === 'dark' ? 'light' : 'dark'));
    }

    return (
        <>
            <header>
                <p onClick={updateColorMode}>color mode: {colorMode}</p>
            </header>
            <main>
                <h1>Hello world</h1>
            </main>
            <footer></footer>
        </>
    );
}

export default App;
