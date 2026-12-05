# QueryBooks Frontend

The frontend is a React and TypeScript single-page application built with Vite. It provides the login and registration flows, personal library, document chat, and account settings.

## Requirements

- Node.js and npm
- The QueryBooks backend running locally or at a reachable URL

## Setup

Run these commands from the `frontend` directory.

1. Install the locked dependencies:

   ```powershell
   npm ci
   ```

2. Create `.env` from the template:

   ```powershell
   Copy-Item .env.example .env
   ```

3. Set `VITE_BACKEND_URL` in `.env` to the backend base URL. For local development:

   ```dotenv
   VITE_BACKEND_URL=http://localhost:5002
   ```

   The frontend requires this value for API requests and OAuth sign-in; it does not provide a backend URL fallback. Configure the backend's `FE_URL` to `http://localhost:5173` for local development. See the [backend setup guide](../backend/README.md) for backend and OAuth configuration.

4. Start the development server:

   ```powershell
   npm run dev
   ```

Vite prints the local URL when the server starts; the default is `http://localhost:5173`.

## Checks

```powershell
npm run lint
npm run build
```

## Architecture

```mermaid
flowchart TB
    Browser["Browser<br/>Vite dev server or Nginx"] --> Main["main.tsx<br/>createBrowserRouter"]
    Main --> Layout["Layout.tsx<br/>providers, Header, Outlet, Footer"]

    subgraph Providers["Context providers (nested in Layout)"]
        UserCtx["UserContextProvider<br/>user saved in localStorage"]
        ThemeCtx["ThemeContextProvider<br/>light or dark"]
        NotifCtx["NotificationProvider<br/>toasts"]
    end
    Layout --> Providers

    subgraph Public["Public routes"]
        Home["Home.tsx<br/>/"]
        Login["Login.tsx<br/>/auth/login"]
        Register["Register.tsx<br/>/auth/register"]
        Unauth["Unauthorized.tsx<br/>any other path"]
    end

    Layout --> Public
    Layout --> Guard["ProtectedRoute.tsx<br/>token in localStorage, else check cookie session"]
    Guard -->|"no session"| Login

    subgraph Protected["Protected routes"]
        Library["Library.tsx<br/>/library<br/>upload, rename, delete, status polling"]
        Account["Account.tsx<br/>/account<br/>linked providers, delete account"]
        Chat["Chat.tsx<br/>/chat/:bookID<br/>history kept in component state"]
    end
    Guard -->|"session valid"| Protected

    subgraph Shared["Shared components"]
        Header["Header.tsx + ThemeToggle.tsx"]
        OAuthBtn["OAuthButtons.tsx"]
        UI["PasswordField, GradientBackground,<br/>ScrollToTopButton, Footer"]
    end
    Layout --> Header
    Login & Register --> OAuthBtn & UI
    Home & Library & Account & Chat --> UI

    subgraph Api["API layer (src/api)"]
        Client["beClient.ts<br/>Axios, VITE_BACKEND_URL,<br/>cookies + Bearer token"]
        AuthReq["authRequests.ts"]
        BookReq["bookRequests.ts"]
        ChatReq["chatRequests.ts"]
    end

    Guard & Login & Register & Account & Header --> AuthReq
    Library & Chat --> BookReq
    Chat --> ChatReq
    AuthReq & BookReq & ChatReq --> Client

    Client -->|"REST with credentials"| Backend["QueryBooks FastAPI backend"]
    OAuthBtn -->|"browser redirect<br/>/auth/provider/login"| Backend
```

## Folder structure

```text
frontend/
├── assets/
│   └── icons/
│       ├── book_main.png                 # Primary book illustration icon
│       ├── books_title.png               # Stacked books brand title icon
│       ├── github.png                    # GitHub OAuth provider button icon
│       ├── google.png                    # Google OAuth provider button icon
│       └── up_arrow.png                  # Scroll-to-top button arrow icon
├── src/
│   ├── api/
│   │   ├── authRequests.ts               # Auth, OAuth identity, logout, and account deletion API calls
│   │   ├── beClient.ts                   # Configured Axios client with base URL, credentials, and bearer token
│   │   ├── bookRequests.ts               # Book upload, listing, detail, and rename API calls
│   │   └── chatRequests.ts               # Document chat query API request helper
│   ├── components/
│   │   ├── Footer.tsx                    # Application footer hidden on auth routes
│   │   ├── GradientBackground.tsx        # Theme-aware animated Neat gradient canvas background
│   │   ├── Header.tsx                    # Top navigation bar with auth links and sign-out control
│   │   ├── OAuthButtons.tsx              # Google and GitHub OAuth sign-in action buttons
│   │   ├── PasswordField.tsx             # Password input with visibility toggle
│   │   ├── ProtectedRoute.tsx            # Route guard verifying active user session via backend
│   │   ├── ScrollToTopButton.tsx         # Floating button to scroll back to the top of the page
│   │   └── ThemeToggle.tsx               # Light/dark color mode toggle button
│   ├── context/
│   │   ├── notification/
│   │   │   ├── NotificationContext.tsx   # Toast notification context definition and types
│   │   │   └── NotificationProvider.tsx  # Notification queue state and toast renderer
│   │   ├── theme/
│   │   │   ├── ThemeContext.ts           # Theme state context definition
│   │   │   └── ThemeContextProvider.tsx  # Light/dark theme persistence and root class sync
│   │   └── user/
│   │       ├── UserContext.ts            # Authenticated user context definition
│   │       └── UserContextProvider.tsx   # Authenticated user state synced with localStorage
│   ├── hooks/
│   │   ├── Notifications.ts              # Hook to access toast notification dispatchers
│   │   ├── Theme.ts                      # Hook to read and toggle the active theme
│   │   └── User.ts                       # Hook to read and update the signed-in user
│   ├── pages/
│   │   ├── Account.tsx                   # Connected OAuth provider management and account deletion page
│   │   ├── Chat.tsx                      # Interactive RAG Q&A chat page for a selected book
│   │   ├── Home.tsx                      # Landing page with feature overview and navigation CTAs
│   │   ├── Library.tsx                   # Personal PDF library page: upload, rename, delete, and processing-status polling
│   │   ├── Login.tsx                     # Password and OAuth login page
│   │   ├── Register.tsx                  # Password and OAuth registration page
│   │   └── Unauthorized.tsx              # Fallback page for unmatched or unauthorized routes
│   ├── types/
│   │   └── constants.ts                  # Shared TypeScript types, error constants, and color mode types
│   ├── index.css                         # Tailwind CSS v4 theme tokens and global styles
│   ├── Layout.tsx                        # Root application shell with providers, header, outlet, and footer
│   ├── main.tsx                          # React DOM entry point and BrowserRouter route definitions
│   └── styles.ts                         # Shared Tailwind button, input, and surface utility classes
├── .dockerignore                         # Files excluded from the frontend Docker build context
├── .env.example                          # Frontend environment variable template
├── .gitignore                            # Git ignore rules for Node, Vite, and local env files
├── Dockerfile                            # Multi-stage Node build and Nginx runtime Dockerfile
├── eslint.config.js                      # ESLint flat configuration for TypeScript and React
├── index.html                            # Vite HTML shell entry file
├── nginx.conf                            # Nginx SPA fallback routing configuration
├── package-lock.json                     # Locked npm dependency versions
├── package.json                          # Frontend scripts and npm dependencies
├── README.md                             # Frontend setup and architecture guide
├── tsconfig.app.json                     # TypeScript compiler options for browser source files
├── tsconfig.json                         # Root TypeScript project references config
├── tsconfig.node.json                    # TypeScript compiler options for Vite/Node config files
└── vite.config.ts                        # Vite bundler and Tailwind CSS plugin configuration
```
