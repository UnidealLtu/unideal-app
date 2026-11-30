# React frontend

Simple marketplace frontend (React + Vite) with two services:

- **Listing service** (`src/services/listingService.js`): browse, search, create, edit and delete listings.
- **Profile service** (`src/services/profileService.js`): view/edit profile and saved (favorite) listings.

Both services currently store data in the browser's `localStorage`, so no backend is needed.
Later, replace the function bodies with `fetch()` calls to `listings-service` and `favorites-service`.

## Run with Docker (recommended)

Requires [Docker Desktop](https://www.docker.com/products/docker-desktop/). From the **repository root**:

```bash
docker compose up --build
```

Then open http://localhost:8080. Stop with `Ctrl+C` or `docker compose down`.

## Run without Docker (development, hot reload)

Requires Node.js 20+. From this `frontend/` folder:

```bash
npm install
npm run dev
```

Then open http://localhost:5173.

To reset the demo data, clear the site's localStorage in your browser dev tools.

## Login (Keycloak)

Login uses Keycloak (`keycloak-js`, public client with PKCE S256), set up in `src/keycloak.js`
and exposed through `useAuth()` from `src/auth/AuthContext.jsx`.
Browsing listings works without login; Sell, Edit listing and Profile require login (`src/auth/RequireAuth.jsx`).

Settings are Vite env variables, read at build time. They are not secrets, and the code falls back to these defaults:

| Variable | Default |
|---|---|
| `VITE_KEYCLOAK_URL` | `https://keycloak.group-6-m7011e-ltu.se` |
| `VITE_KEYCLOAK_REALM` | `unideal` |
| `VITE_KEYCLOAK_CLIENT_ID` | `unideal-frontend` |

To override locally, create `frontend/.env.local` (git-ignored), e.g. `VITE_KEYCLOAK_REALM=unideal-dev`.

The Keycloak client must allow the frontend's origin, e.g. `http://localhost:5173/*` and `http://localhost:8080/*`,
under *Valid redirect URIs* and *Valid post logout redirect URIs*, and `+` under *Web origins*.
