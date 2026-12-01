export const buttonBase =
    'inline-flex min-h-11 items-center justify-center gap-2 rounded-xl border border-transparent px-4 text-sm font-semibold leading-none transition duration-150 hover:-translate-y-px disabled:cursor-not-allowed disabled:opacity-50';

export const buttonPrimary =
    `${buttonBase} bg-app-primary text-white hover:brightness-90`;

export const buttonOutline =
    `${buttonBase} border-app-border bg-app-surface text-app-text hover:border-app-primary`;

export const buttonLight =
    `${buttonBase} bg-white text-[#30241e] hover:bg-[#f0e2d4]`;

export const buttonGlass =
    `${buttonBase} border-white/30 bg-white/10 text-white backdrop-blur-md hover:bg-white/20`;

export const buttonDanger =
    `${buttonBase} border-white/20 bg-red-950/70 text-white hover:bg-red-900/90`;

export const textInput =
    'min-h-12 w-full rounded-xl border border-app-border bg-app-background px-3.5 text-sm text-app-text placeholder:text-app-muted/80 focus-visible:border-app-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-app-primary/30';
