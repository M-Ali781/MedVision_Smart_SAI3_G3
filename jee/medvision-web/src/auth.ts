import { User, UserManager, UserManagerSettings, WebStorageStateStore } from 'oidc-client-ts';
import { CONFIG } from './config';

/** OpenID Connect avec Keycloak : flux Authorization Code + PKCE (client public medvision-web). */
const settings: UserManagerSettings = {
  authority: CONFIG.authority,
  client_id: CONFIG.clientId,
  redirect_uri: `${window.location.origin}/callback`,
  post_logout_redirect_uri: window.location.origin,
  response_type: 'code',
  scope: 'openid profile',
  automaticSilentRenew: true,
  requestTimeoutInSeconds: 6,
  userStore: new WebStorageStateStore({ store: window.sessionStorage }),
};
export const userManager = new UserManager(settings);

/**
 * Inscription : même flux, mais Keycloak ouvre directement son formulaire de création de compte
 * (Keycloak 26.0 ignore prompt=create). Le retour sur /callback est traité par userManager.
 */
export const registrationManager = new UserManager({
  ...settings,
  automaticSilentRenew: false,
  metadata: {
    issuer: CONFIG.authority,
    authorization_endpoint: `${CONFIG.authority}/protocol/openid-connect/registrations`,
  },
});

export type Role = 'OPERATEUR' | 'RADIOLOGUE' | 'DATA_SCIENTIST' | 'ADMIN';

export function rolesOf(user: User | null): Role[] {
  if (!user) return [];
  try {
    const payload = JSON.parse(atob(user.access_token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')));
    return (payload.realm_access?.roles ?? []) as Role[];
  } catch {
    return [];
  }
}
