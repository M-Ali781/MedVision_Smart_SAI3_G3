import { ReactNode, useEffect, useRef } from 'react';
import { ApiError } from '../api';

export function ErrorBox({ error }: { error: unknown }) {
  if (!error) return null;
  const msg = error instanceof ApiError
    ? `${error.problem.status} — ${error.message}${error.problem.errors ? ' : ' + error.problem.errors.map(e => `${e.field} ${e.message}`).join(', ') : ''}`
    : error instanceof TypeError || (error as Error).name === 'TimeoutError' ? 'Le serveur ne répond pas. Vérifier que la plateforme est démarrée, puis recharger la page.' : String(error);
  return <div className="alert alert-danger error" role="alert">{msg}</div>;
}

/** Libellé français et couleur Tabler de chaque statut renvoyé par l'API. */
const STATUS: Record<string, [string, string]> = {
  IMPORTED: ['Importé', 'secondary'], SEGMENTING: ['Segmentation…', 'orange'], SEGMENTED: ['Segmenté', 'azure'], IN_REVIEW: ['En revue', 'purple'],
  VALIDATED: ['Validé', 'green'], CORRECTED: ['Corrigé', 'yellow'], REJECTED: ['Rejeté', 'red'],
  TODO: ['À faire', 'azure'], IN_PROGRESS: ['En cours', 'orange'], DONE: ['Terminé', 'green'],
  HIGH: ['Prioritaire', 'red'], NORMAL: ['Normale', 'secondary'],
  COMPLETED: ['Terminé', 'green'], PARTIAL: ['Partiel', 'orange'], FAILED: ['Échec', 'red'],
};
export const label = (v: string) => STATUS[v]?.[0] ?? v;

export function Badge({ value }: { value: string }) {
  return <span className={`badge bg-${STATUS[value]?.[1] ?? 'secondary'}-lt`}>{label(value)}</span>;
}

export const fmt = (v: number | undefined | null, d = 3) => (v === undefined || v === null ? '—' : v.toFixed(d));
export const pct = (v: number, d = 2) => `${(100 * v).toFixed(d)} %`;
export const date = (v: string) => new Date(v).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' });

/** Une couleur fixe par masque, identique sur tous les écrans. */
export const COLORS: Record<string, [number, number, number]> = { UNET: [0, 184, 148], UNETPP: [244, 114, 48], REF: [77, 159, 255] };
export const NAMES: Record<string, string> = { UNET: 'U-Net', UNETPP: 'U-Net++', REF: 'Référence' };
export const Swatch = ({ k }: { k: string }) => <span className="swatch" style={{ background: `rgb(${COLORS[k].join(',')})` }} />;

export function PageHeader({ pretitle, title, children }: { pretitle: string; title: string; children?: ReactNode }) {
  return (
    <div className="page-header d-print-none">
      <div className="container-xl">
        <div className="row g-2 align-items-center">
          <div className="col"><div className="page-pretitle">{pretitle}</div><h2 className="page-title">{title}</h2></div>
          {children && <div className="col-12 col-sm-auto ms-auto"><div className="btn-list">{children}</div></div>}
        </div>
      </div>
    </div>
  );
}

export function Stat({ title, value, note, children }: { title: string; value: ReactNode; note?: ReactNode; children?: ReactNode }) {
  return (
    <div className="card h-100"><div className="card-body">
      <div className="subheader">{title}</div>
      <div className="h1 mb-1">{value}</div>
      {note && <div className="text-secondary">{note}</div>}
      {children}
    </div></div>
  );
}

/** Fenêtre modale native : le navigateur gère le focus, Échap et l'arrière-plan. */
export function Modal({ title, open, onClose, children }: { title: string; open: boolean; onClose: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { if (open) ref.current?.showModal(); else ref.current?.close(); }, [open]);
  return (
    <dialog ref={ref} className="dialog" onClose={onClose} aria-label={title}>
      <div className="card">
        <div className="card-header"><h3 className="card-title">{title}</h3>
          <button type="button" className="btn-close ms-auto" aria-label="Fermer" onClick={onClose} /></div>
        {open && children}
      </div>
    </dialog>
  );
}
