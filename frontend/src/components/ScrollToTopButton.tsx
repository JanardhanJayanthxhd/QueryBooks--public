import { useEffect, useState } from 'react';
import type { JSX } from 'react/jsx-runtime';
import useTheme from '../hooks/Theme';
import upArrow from '../../assets/icons/up_arrow.png';

type ScrollToTopButtonProps = {
    className?: string;
};

export default function ScrollToTopButton({
    className = 'bottom-6',
}: ScrollToTopButtonProps): JSX.Element | null {
    const [isVisible, setIsVisible] = useState(false);
    const { theme } = useTheme();

    useEffect(() => {
        function updateVisibility() {
            setIsVisible(
                document.documentElement.scrollHeight > window.innerHeight + 1,
            );
        }

        const observedElement = document.documentElement;
        const mutationObserver = new MutationObserver(updateVisibility);
        mutationObserver.observe(observedElement, {
            childList: true,
            subtree: true,
            characterData: true,
        });
        const resizeObserver = new ResizeObserver(updateVisibility);
        resizeObserver.observe(observedElement);
        window.addEventListener('scroll', updateVisibility, { passive: true });
        window.addEventListener('resize', updateVisibility);
        updateVisibility();

        return () => {
            mutationObserver.disconnect();
            resizeObserver.disconnect();
            window.removeEventListener('scroll', updateVisibility);
            window.removeEventListener('resize', updateVisibility);
        };
    }, []);

    if (!isVisible) return null;

    function scrollToTop() {
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    return (
        <button
            type="button"
            className={`fixed right-5 z-40 grid size-11 place-items-center rounded-full border border-app-border bg-app-surface text-app-text shadow-lg shadow-black/15 transition hover:-translate-y-0.5 hover:border-app-primary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-app-primary ${className}`}
            onClick={scrollToTop}
            aria-label="Go to top"
            title="Go to top"
        >
            <img
                className={`size-5 object-contain ${theme === 'dark' ? 'invert' : ''}`}
                src={upArrow}
                alt=""
                aria-hidden="true"
            />
        </button>
    );
}
