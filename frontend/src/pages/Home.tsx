import type { JSX } from 'react/jsx-runtime';
import { Link } from 'react-router';
import GradientBackground from '../components/GradientBackground';
import useUser from '../hooks/User';
import { buttonGlass, buttonLight } from '../styles';

export default function Home(): JSX.Element {
    const { user } = useUser();

    return (
        <main className="flex min-h-[calc(100dvh-121px)] flex-1">
            <section className="relative isolate grid flex-1 grid-cols-1 items-center gap-9 overflow-hidden bg-[#061827] px-6 py-12 text-[#f8f2ed] sm:px-10 md:grid-cols-[minmax(0,1fr)_minmax(300px,0.83fr)] md:gap-10 lg:gap-[8vw] lg:px-[7vw] lg:py-[7vw]">
                <GradientBackground />
                <div className="relative z-10 max-w-[620px]">
                    <p className="mb-4 font-heading text-xs font-bold tracking-[0.12em] text-[#e7c7a6] uppercase">
                        A quieter way to read
                    </p>
                    <h1 className="m-0 font-heading text-[clamp(3rem,12vw,7.5rem)] leading-[0.9] font-semibold tracking-[-0.085em] md:text-[clamp(4rem,8vw,8.8rem)]">
                        QueryBooks
                    </h1>
                    <p className="mt-7 mb-3 font-heading text-xl font-medium tracking-tight text-[#f0dfcb] sm:text-2xl">
                        Chat with your books.
                    </p>
                    <p className="m-0 max-w-[430px] text-sm leading-7 text-white/75 sm:text-base">
                        Keep your books close, ask thoughtful questions, and
                        find the answers waiting inside every page.
                    </p>
                    <div className="mt-7 flex flex-wrap gap-3">
                        {user ? (
                            <Link
                                to="/library"
                                className={`${buttonLight} min-h-12 px-5`}
                            >
                                View my books
                            </Link>
                        ) : (
                            <>
                                <Link
                                    to="/auth/register"
                                    className={`${buttonLight} min-h-12 px-5`}
                                >
                                    Create your library
                                </Link>
                                <Link
                                    to="/auth/login"
                                    className={`${buttonGlass} min-h-12 px-5`}
                                >
                                    Log in
                                </Link>
                            </>
                        )}
                    </div>
                </div>
                <div
                    className="relative z-10 w-full justify-self-center rounded-[23px] border border-white/20 bg-slate-950/65 p-5 shadow-2xl shadow-black/20 backdrop-blur-xl md:max-w-[410px] md:rotate-[1.5deg] md:p-6"
                    aria-label="Example book chat"
                >
                    <div className="flex items-center gap-2.5 text-xs font-semibold text-white/85">
                        <span className="size-2 rounded-full bg-[#c23e73] shadow-[0_0_14px_#c23e73]" />
                        <span>Meditations</span>
                        <span className="ml-auto rounded-full bg-white/10 px-2.5 py-1.5 text-[11px] text-[#e5d6c5]">
                            Book chat
                        </span>
                    </div>
                    <div className="my-7 ml-auto max-w-[90%] rounded-2xl rounded-br-sm bg-[#f0e2d4] px-4 py-3.5 text-sm leading-6 font-semibold text-[#2d211b]">
                        What can I do when things feel outside my control?
                    </div>
                    <p className="m-0 text-sm leading-7 text-white/85">
                        Focus on what is yours to shape: your choices, your
                        attention, and the way you meet each moment.
                    </p>
                    <div className="mt-6 flex min-h-11 items-center justify-between rounded-xl border border-white/20 px-3 text-xs text-white/60">
                        Ask anything about this book…
                        <span className="text-base text-[#e7c7a6]" aria-hidden="true">
                            ↗
                        </span>
                    </div>
                </div>
                <div className="pointer-events-none absolute -top-[310px] right-[12%] z-0 size-[440px] rounded-full border border-white/[0.07]" />
                <div className="pointer-events-none absolute -right-[260px] -bottom-[350px] z-0 size-[620px] rounded-full border border-white/[0.07]" />
            </section>
        </main>
    );
}
