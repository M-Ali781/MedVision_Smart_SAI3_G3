import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IconPhotoScan, IconStethoscope } from '@tabler/icons-react';
import { api, ExamStatus, ExamSummary, Page } from '../api';
import { hasRole, useSession } from '../App';
import { Badge, date, ErrorBox, label, PageHeader, Stat } from '../components/ui';

const STATUSES: ExamStatus[] = ['IMPORTED', 'SEGMENTING', 'SEGMENTED', 'IN_REVIEW', 'VALIDATED', 'REJECTED'];
interface ReviewStats { total: number; todo: number; validated: number; corrected: number; rejected: number }

/** Accueil des utilisateurs connectés : volumes par statut et derniers examens. */
export function DashboardPage() {
  const { user, roles } = useSession();
  const [recent, setRecent] = useState<Page<ExamSummary> | null>(null);
  const [counts, setCounts] = useState<Partial<Record<ExamStatus, number>>>({});
  const [rs, setRs] = useState<ReviewStats | null>(null);
  const [error, setError] = useState<unknown>(null);
  const reviewer = hasRole(roles, 'RADIOLOGUE', 'DATA_SCIENTIST', 'ADMIN');

  useEffect(() => {
    api<Page<ExamSummary>>('/api/exams?size=6').then(setRecent).catch(setError);
    // Chaque compteur s'affiche dès qu'il arrive : un appel en échec ne vide pas les autres
    STATUSES.forEach(s => api<Page<ExamSummary>>(`/api/exams?status=${s}&size=1`)
      .then(p => setCounts(c => ({ ...c, [s]: p.totalElements }))).catch(setError));
    if (reviewer) api<ReviewStats>('/api/reviews/stats').then(setRs).catch(setError);
  }, [reviewer]);

  const max = Math.max(1, ...Object.values(counts));
  const decided = rs ? rs.validated + rs.corrected + rs.rejected : 0;
  return (
    <>
      <PageHeader pretitle="Vue d'ensemble" title="Tableau de bord" />
      <div className="page-body"><div className="container-xl">
        <ErrorBox error={error} />
        <div className="row row-cards">
          <div className="col-lg-6">
            <div className="card h-100 bg-primary-lt"><div className="card-body d-flex flex-column">
              <h3 className="h2">Bonjour, {String(user?.profile.given_name ?? user?.profile.preferred_username ?? '')}</h3>
              <p>{rs ? (rs.todo ? `${rs.todo} masque${rs.todo > 1 ? 's' : ''} à relire dans la file de revue.` : 'La file de revue est vide.') : 'Importez une échographie, puis comparez les masques de U-Net et de U-Net++.'}</p>
              <div className="btn-list mt-auto">
                {hasRole(roles, 'RADIOLOGUE') && <Link className="btn btn-primary" to="/reviews"><IconStethoscope size={18} className="me-1" aria-hidden />Ouvrir la file de revue</Link>}
                <Link className={`btn ${hasRole(roles, 'RADIOLOGUE') ? '' : 'btn-primary'}`} to="/exams"><IconPhotoScan size={18} className="me-1" aria-hidden />Voir les examens</Link>
              </div>
            </div></div>
          </div>
          <div className="col-sm-6 col-lg-3"><Stat title="Examens" value={recent?.totalElements ?? '—'} note={`${counts.IN_REVIEW ?? '—'} en revue`} /></div>
          <div className="col-sm-6 col-lg-3">{rs
            ? <Stat title="Décisions rendues" value={decided} note={`validés : ${rs.validated} · corrigés : ${rs.corrected} · rejetés : ${rs.rejected}`} />
            : <Stat title="Examens validés" value={counts.VALIDATED ?? '—'} note={`rejetés : ${counts.REJECTED ?? '—'}`} />}</div>
          <div className="col-lg-5">
            <div className="card h-100"><div className="card-header"><h3 className="card-title">Examens par statut</h3></div>
              <div className="card-body">{STATUSES.map(s => (
                <div key={s} className="mb-3">
                  <div className="d-flex justify-content-between mb-1"><span>{label(s)}</span><strong>{counts[s] ?? '—'}</strong></div>
                  <div className="progress progress-sm"><div className="progress-bar bg-primary" style={{ width: `${100 * (counts[s] ?? 0) / max}%` }} /></div>
                </div>))}</div></div>
          </div>
          <div className="col-lg-7">
            <div className="card h-100"><div className="card-header"><h3 className="card-title">Derniers examens</h3><Link to="/exams" className="ms-auto">Tout voir</Link></div>
              <div className="table-responsive"><table className="table table-vcenter card-table">
                <thead><tr><th>Code</th><th>Patient (pseudo)</th><th>Statut</th><th>Créé le</th></tr></thead>
                <tbody>{recent?.content.map(e => (
                  <tr key={e.id}><td><Link to={`/exams/${e.id}`}>{e.code}</Link></td><td>{e.pseudoPatientCode}</td><td><Badge value={e.status} /></td><td className="text-secondary">{date(e.createdAt)}</td></tr>))}
                  {recent?.content.length === 0 && <tr><td colSpan={4} className="text-secondary">Aucun examen pour l'instant.</td></tr>}</tbody>
              </table></div></div>
          </div>
        </div>
      </div></div>
    </>
  );
}
