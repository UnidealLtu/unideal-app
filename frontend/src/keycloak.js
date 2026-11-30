// Single Keycloak instance for the whole app.
// Settings come from Vite env variables (build time) with our defaults as fallback.
// They are not secrets: the frontend is a public client using PKCE.
import Keycloak from 'keycloak-js';

const keycloak = new Keycloak({
  url: import.meta.env.VITE_KEYCLOAK_URL || 'https://keycloak.group-6-m7011e-ltu.se',
  realm: import.meta.env.VITE_KEYCLOAK_REALM || 'unideal',
  clientId: import.meta.env.VITE_KEYCLOAK_CLIENT_ID || 'unideal-frontend',
});

// keycloak.init() must only run once. React StrictMode runs effects twice in
// development, so we keep the first promise and hand it out on every call.
let initPromise = null;

export function initKeycloak() {
  if (!initPromise) {
    initPromise = keycloak.init({
      onLoad: 'check-sso', // find out if the user is logged in, but don't force login
      pkceMethod: 'S256',
      checkLoginIframe: false,
      silentCheckSsoRedirectUri: `${window.location.origin}/silent-check-sso.html`,
    });
  }
  return initPromise;
}

export default keycloak;
