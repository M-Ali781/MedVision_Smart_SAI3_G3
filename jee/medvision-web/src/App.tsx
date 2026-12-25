import { createContext, useContext, useEffect, useState } from 'react';
import { BrowserRouter, Link, NavLink, Navigate, Outlet, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import type { User } from 'oidc-client-ts';
import { IconBrain, IconFlask, IconHeartRateMonitor, IconHome, IconLogout, IconMenu2, IconPhotoScan, IconStethoscope } from '@tabler/icons-react';
import { Role, registrationManager, rolesOf, userManager } from './auth';
import { DashboardPage } from './pages/DashboardPage';
import { ExamsPage } from './pages/ExamsPage';
import { ExamDetailPage } from './pages/ExamDetailPage';
import { ReviewQueuePage } from './pages/ReviewQueuePage';
import { ReviewPage } from './pages/ReviewPage';
import { ModelsPage } from './pages/ModelsPage';
import { ExperimentsPage } from './pages/ExperimentsPage';

const Session = createContext<{ user: User | null; roles: Role[] }>({ user: null, roles: [] });
export const useSession = () => useContext(Session);
export const hasRole = (roles: Role[], ...wanted: Role[]) => wanted.some(r => roles.includes(r));
const ROLE_NAMES: Record<Role, string> = { OPERATEUR: 'Opérateur', RADIOLOGUE: 'Radiologue', DATA_SCIENTIST: 'Data scientist', ADMIN: 'Administrateur' };

function Callback() {
  const navigate = useNavigate();
  useEffect(() => {
    userManager.signinRedirectCallback().then(() => navigate('/', { replace: true })).catch(() => navigate('/', { replace: true }));
  }, [navigate]);
  return <p className="text-secondary p-4">Connexion…</p>;
}

const Brand = () => <><IconHeartRateMonitor className="brand-icon" size={28} aria-hidden /> MedVision Smart</>;

/** Accueil : carte de connexion posée sur une échographie de test, même mise en page que le thème Keycloak. */
function Welcome() {
  const [error, setError] = useState('');
  const go = (m: typeof userManager) => { setError(''); m.signinRedirect().catch(() => m.signinRedirect()).catch(() => setError('Le service de connexion ne répond pas. Réessayer dans un instant.')); };
  return (
    <main className="login">
      <div className="login-card">
        <p className="login-brand"><Brand /></p>
        <h1>Bienvenue</h1>
        <p className="text-secondary">Délimitez une lésion sur une échographie mammaire, comparez les modèles et faites relire le masque par un radiologue.</p>
        {error && <div className="alert alert-danger" role="alert">{error}</div>}
        <button className="btn btn-primary btn-lg w-100" onClick={() => go(userManager)}>Se connecter</button>
        <div className="hr-text my-3">Pas encore de compte ?</div>
        <button className="btn btn-lg w-100" onClick={() => go(registrationManager)}>S'inscrire</button>
        <p className="login-note">Un nouveau compte reçoit le rôle Opérateur. Outil pédagogique : aucun diagnostic n'est posé.</p>
      </div>
      <p className="login-legend"><span><i style={{ background: '#4d9fff' }} />Contour de référence</span><span><i style={{ background: '#f47230' }} />Contour de U-Net++</span><small>Image de test BUSI, Dice 0,92</small></p>
    </main>
  );
}

/** Cadre des pages de gestion : disposition verticale de Tabler. */
function Shell() {
  const { user, roles } = useSession();
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  useEffect(() => setOpen(false), [pathname]);
  const name = String(user?.profile.preferred_username ?? '');
  const items = [
    { to: '/dashboard', text: 'Tableau de bord', icon: IconHome, show: true },
    { to: '/exams', text: 'Examens', icon: IconPhotoScan, show: true },
    { to: '/reviews', text: 'Revue', icon: IconStethoscope, show: hasRole(roles, 'RADIOLOGUE', 'DATA_SCIENTIST', 'ADMIN') },
    { to: '/models', text: 'Modèles', icon: IconBrain, show: true },
    { to: '/experiments', text: 'Expériences', icon: IconFlask, show: true },
  ];
  return (
    <div className="page">
      <aside className="navbar navbar-vertical navbar-expand-lg">
        <div className="container-fluid">
          <button className="navbar-toggler" aria-label="Menu" aria-expanded={open} onClick={() => setOpen(!open)}><IconMenu2 /></button>
          <Link to="/dashboard" className="navbar-brand"><Brand /></Link>
          <div className={`collapse navbar-collapse ${open ? 'show' : ''}`}>
            <nav className="w-100" aria-label="Navigation principale">
              <ul className="navbar-nav pt-lg-3">
                {items.filter(i => i.show).map(i => (
                  <li key={i.to} className={`nav-item ${pathname.startsWith(i.to) ? 'active' : ''}`}>
                    <NavLink to={i.to} className="nav-link"><span className="nav-link-icon"><i.icon size={20} aria-hidden /></span><span className="nav-link-title">{i.text}</span></NavLink>
                  </li>
                ))}
              </ul>
            </nav>
            <div className="who mt-auto">
              <span className="avatar avatar-sm bg-primary-lt">{name.slice(0, 2).toUpperCase()}</span>
              <span className="flex-fill"><strong>{name}</strong><small>{(Object.keys(ROLE_NAMES) as Role[]).filter(r => roles.includes(r)).map(r => ROLE_NAMES[r]).join(', ')}</small></span>
              <button className="btn btn-icon btn-ghost-secondary" title="Déconnexion" aria-label="Déconnexion" onClick={() => userManager.signoutRedirect()}><IconLogout size={18} /></button>
            </div>
          </div>
        </div>
      </aside>
      <main className="page-wrapper"><Outlet /></main>
    </div>
  );
}

export function App() {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    userManager.getUser().then(u => { setUser(u); setReady(true); });
    const onLoad = (u: User) => setUser(u);
    userManager.events.addUserLoaded(onLoad);
    return () => userManager.events.removeUserLoaded(onLoad);
  }, []);
  const roles = rolesOf(user);
  if (!ready) return null;
  const isCallback = window.location.pathname === '/callback';
  return (
    <Session.Provider value={{ user, roles }}>
      <BrowserRouter>
        {isCallback ? <Routes><Route path="/callback" element={<Callback />} /></Routes> : !user ? <Welcome /> : (
          <Routes>
            <Route element={<Shell />}>
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/exams" element={<ExamsPage />} />
              <Route path="/reviews" element={<ReviewQueuePage />} />
              <Route path="/models" element={<ModelsPage />} />
              <Route path="/experiments" element={<ExperimentsPage />} />
            </Route>
            {/* Écrans d'image : visionneuse plein écran, sans le menu de gestion */}
            <Route path="/exams/:id" element={<ExamDetailPage />} />
            <Route path="/reviews/:id" element={<ReviewPage />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        )}
      </BrowserRouter>
    </Session.Provider>
  );
}
