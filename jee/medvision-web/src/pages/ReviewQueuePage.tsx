import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, Page, TaskSummary } from '../api';
import { hasRole, useSession } from '../App';
import { Badge, date, ErrorBox, fmt, label, PageHeader } from '../components/ui';

export function ReviewQueuePage() {
  const { roles } = useSession();
  const navigate = useNavigate();
  const [status, setStatus] = useState('TODO');
  const [page, setPage] = useState<Page<TaskSummary> | null>(null);
  const [error, setError] = useState<unknown>(null);
  const load = useCallback(() => {
    api<Page<TaskSummary>>(`/api/reviews?size=50${status ? `&status=${status}` : ''}`).then(setPage).catch(setError);
  }, [status]);
  useEffect(load, [load]);

  async function claim(id: string) {
    try { await api(`/api/reviews/${id}/claim`, { method: 'POST' }); navigate(`/reviews/${id}`); } catch (e) { setError(e); load(); }
  }

  return (
    <>
      <PageHeader pretitle="Validation" title="File de revue" />
      <div className="page-body"><div className="container-xl">
        <ErrorBox error={error} />
        <div className="card">
          <div className="card-header">
            <ul className="nav nav-tabs card-header-tabs">
              {['TODO', 'IN_PROGRESS', 'DONE', ''].map(s => <li key={s} className="nav-item"><button className={`nav-link ${s === status ? 'active' : ''}`} aria-pressed={s === status} onClick={() => setStatus(s)}>{s ? label(s) : 'Toutes'}</button></li>)}
            </ul>
          </div>
          <div className="card-body py-2 text-secondary">Les tâches où U-Net et U-Net++ sont en désaccord (Dice entre masques &lt; 0,70) sont prioritaires.</div>
          <div className="table-responsive">
            <table className="table table-vcenter card-table table-hover">
              <thead><tr><th>Priorité</th><th>Statut</th><th>Accord des modèles (Dice)</th><th>Prise par</th><th>Créée le</th><th /></tr></thead>
              <tbody>{page?.content.map(t => (
                <tr key={t.id}>
                  <td><Badge value={t.priority} /></td><td><Badge value={t.status} /></td>
                  <td><div className="d-flex align-items-center gap-2"><span className="num">{fmt(t.interModelDice)}</span>
                    <div className="progress progress-sm flex-fill agree"><div className={`progress-bar ${t.priority === 'HIGH' ? 'bg-red' : 'bg-primary'}`} style={{ width: `${100 * (t.interModelDice ?? 0)}%` }} /></div></div></td>
                  <td>{t.assignedTo ?? '—'}</td><td className="text-secondary">{date(t.createdAt)}</td>
                  <td className="text-end">{t.status === 'TODO' && hasRole(roles, 'RADIOLOGUE')
                    ? <button className="btn btn-sm btn-primary" onClick={() => claim(t.id)}>Prendre en charge</button>
                    : <Link className="btn btn-sm" to={`/reviews/${t.id}`}>Ouvrir</Link>}</td>
                </tr>
              ))}
              {page?.content.length === 0 && <tr><td colSpan={6} className="text-secondary">Aucune tâche dans cette liste.</td></tr>}</tbody>
            </table>
          </div>
        </div>
      </div></div>
    </>
  );
}
