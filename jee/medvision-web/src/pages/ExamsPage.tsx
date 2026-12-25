import { FormEvent, useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IconFileZip, IconPlus, IconRefresh } from '@tabler/icons-react';
import { api, ExamSummary, multipart, Page } from '../api';
import { hasRole, useSession } from '../App';
import { Badge, date, ErrorBox, label, Modal, PageHeader } from '../components/ui';

export function ExamsPage() {
  const { roles } = useSession();
  const [page, setPage] = useState<Page<ExamSummary> | null>(null);
  const [status, setStatus] = useState('');
  const [n, setN] = useState(0);
  const [error, setError] = useState<unknown>(null);
  const [formError, setFormError] = useState<unknown>(null);
  const [info, setInfo] = useState('');
  const [dialog, setDialog] = useState<'exam' | 'busi' | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    api<Page<ExamSummary>>(`/api/exams?page=${n}&size=15${status ? `&status=${status}` : ''}`).then(p => { setPage(p); setError(null); }).catch(setError);
  }, [n, status]);
  useEffect(load, [load]);

  function openDialog(d: 'exam' | 'busi') { setFormError(null); setInfo(''); setDialog(d); }
  async function send(action: () => Promise<string>) {
    setFormError(null); setBusy(true);
    try { setInfo(await action()); setDialog(null); load(); } catch (err) { setFormError(err); } finally { setBusy(false); }
  }

  async function upload(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const file = f.get('file') as File;
    const metadata = {
      pseudoPatientCode: f.get('pseudo'), acquisitionDate: f.get('date') || null,
      referenceCategory: f.get('category') || null, autoSegment: f.get('auto') === 'on',
    };
    await send(async () => `Examen ${(await api<ExamSummary>('/api/exams', { method: 'POST', body: multipart({ file, metadata }) })).code} importé.`);
  }

  async function importBusi(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const archive = new FormData(e.currentTarget).get('archive') as File;
    await send(async () => {
      const r = await api<{ imported: number; skipped: number }>('/api/data/import', { method: 'POST', body: multipart({ archive }) });
      return `${r.imported} examens importés, ${r.skipped} ignorés.`;
    });
  }

  return (
    <>
      <PageHeader pretitle="Gestion" title="Examens">
        {hasRole(roles, 'DATA_SCIENTIST', 'ADMIN') && <button className="btn" onClick={() => openDialog('busi')}><IconFileZip size={18} className="me-1" aria-hidden />Lot BUSI</button>}
        {hasRole(roles, 'OPERATEUR', 'RADIOLOGUE', 'ADMIN') && <button className="btn btn-primary" onClick={() => openDialog('exam')}><IconPlus size={18} className="me-1" aria-hidden />Nouvel examen</button>}
      </PageHeader>
      <div className="page-body"><div className="container-xl">
        <ErrorBox error={error} />
        {info && <div className="alert alert-success info" role="status">{info}</div>}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">{page ? `${page.totalElements} examen${page.totalElements > 1 ? 's' : ''}` : 'Chargement…'}</h3>
            <div className="ms-auto d-flex gap-2">
              <select className="form-select" aria-label="Filtrer par statut" value={status} onChange={e => { setStatus(e.target.value); setN(0); }}>
                <option value="">Tous les statuts</option>
                {['IMPORTED', 'SEGMENTING', 'IN_REVIEW', 'VALIDATED', 'REJECTED'].map(s => <option key={s} value={s}>{label(s)}</option>)}
              </select>
              <button className="btn btn-icon" title="Actualiser" aria-label="Actualiser" onClick={load}><IconRefresh size={18} /></button>
            </div>
          </div>
          <div className="table-responsive">
            <table className="table table-vcenter card-table table-hover">
              <thead><tr><th>Code</th><th>Patient (pseudo)</th><th>Catégorie</th><th>Statut</th><th>Source</th><th>Créé le</th><th /></tr></thead>
              <tbody>
                {page?.content.map(e => (
                  <tr key={e.id}>
                    <td><Link to={`/exams/${e.id}`}>{e.code}</Link></td><td>{e.pseudoPatientCode}</td><td>{e.referenceCategory ?? '—'}</td>
                    <td><Badge value={e.status} /></td><td>{e.source}</td><td className="text-secondary">{date(e.createdAt)}</td>
                    <td className="text-end"><Link className="btn btn-sm" to={`/exams/${e.id}`} aria-label={`Ouvrir ${e.code}`}>Ouvrir</Link></td>
                  </tr>
                ))}
                {page?.content.length === 0 && <tr><td colSpan={7} className="text-secondary">Aucun examen avec ce statut.</td></tr>}
              </tbody>
            </table>
          </div>
          {page && page.totalPages > 1 && (
            <div className="card-footer d-flex align-items-center gap-2">
              <span className="text-secondary me-auto">Page {n + 1} / {page.totalPages}</span>
              <button className="btn btn-sm" disabled={n === 0} onClick={() => setN(n - 1)}>Précédent</button>
              <button className="btn btn-sm" disabled={n + 1 >= page.totalPages} onClick={() => setN(n + 1)}>Suivant</button>
            </div>
          )}
        </div>
      </div></div>

      <Modal title="Nouvel examen" open={dialog === 'exam'} onClose={() => setDialog(null)}>
        <form onSubmit={upload}>
          <div className="card-body">
            <ErrorBox error={formError} />
            <p className="text-secondary">Métadonnées <strong>fictives</strong> uniquement : aucun nom ni identifiant réel.</p>
            <label className="form-label mb-3">Image (PNG ou JPEG, 10 Mo au plus)<input className="form-control mt-1" name="file" type="file" accept="image/png,image/jpeg" required /></label>
            <div className="row">
              <label className="form-label mb-3 col-sm-6">Code pseudonyme<input className="form-control mt-1" name="pseudo" placeholder="P-0001" pattern="^P-\d{4,6}$" title="P- suivi de 4 à 6 chiffres" required /></label>
              <label className="form-label mb-3 col-sm-6">Date d'acquisition<input className="form-control mt-1" name="date" type="date" /></label>
            </div>
            <label className="form-label mb-3">Catégorie de référence (facultatif)
              <select className="form-select mt-1" name="category"><option value="">—</option><option>BENIGN</option><option>MALIGNANT</option><option>NORMAL</option></select>
            </label>
            <label className="form-check"><input className="form-check-input" name="auto" type="checkbox" /><span className="form-check-label">Segmenter automatiquement</span></label>
          </div>
          <div className="card-footer d-flex"><button type="button" className="btn btn-link" onClick={() => setDialog(null)}>Annuler</button><button className="btn btn-primary ms-auto" disabled={busy}>{busy ? 'Import…' : 'Importer'}</button></div>
        </form>
      </Modal>
      <Modal title="Importer un lot BUSI" open={dialog === 'busi'} onClose={() => setDialog(null)}>
        <form onSubmit={importBusi}>
          <div className="card-body">
            <ErrorBox error={formError} />
            <label className="form-label">Archive ZIP<input className="form-control mt-1" name="archive" type="file" accept=".zip" required /></label>
          </div>
          <div className="card-footer d-flex"><button type="button" className="btn btn-link" onClick={() => setDialog(null)}>Annuler</button><button className="btn btn-primary ms-auto" disabled={busy}>{busy ? 'Import…' : 'Importer le lot'}</button></div>
        </form>
      </Modal>
    </>
  );
}
