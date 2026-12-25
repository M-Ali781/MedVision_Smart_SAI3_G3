import { useEffect, useState } from 'react';
import { api } from '../api';
import { hasRole, useSession } from '../App';
import { ErrorBox, fmt, NAMES, PageHeader, Stat, Swatch } from '../components/ui';

interface Manifest { preprocess?: string; size: number; seuil?: number; modeles: Record<string, { nom: string; version: string; threshold?: number; test_metrics?: Record<string, number>; params_M?: number; dice_test?: number; parametres_M?: number }> }
interface Feedback { model: string; version: string; validated: number; corrected: number; rejected: number; acceptanceRate: number }
interface ReviewStats { total: number; todo: number; validated: number; corrected: number; rejected: number; chosenByModel: Record<string, number>; meanMinutesClaimToDecision?: number }

/** Catalogue des modèles (métriques de test du protocole) et accord humain / modèle (BF9, BF10). */
export function ModelsPage() {
  const { roles } = useSession();
  const [m, setM] = useState<Manifest | null>(null);
  const [fb, setFb] = useState<Feedback[]>([]);
  const [rs, setRs] = useState<ReviewStats | null>(null);
  const [error, setError] = useState<unknown>(null);
  useEffect(() => {
    api<Manifest>('/api/models').then(setM).catch(setError);
    if (hasRole(roles, 'RADIOLOGUE', 'DATA_SCIENTIST', 'ADMIN')) {
      api<Feedback[]>('/api/models/stats').then(setFb).catch(setError);
      api<ReviewStats>('/api/reviews/stats').then(setRs).catch(setError);
    }
  }, [roles]);
  const key = (k: string) => k.toUpperCase();
  return (
    <>
      <PageHeader pretitle="Intelligence artificielle" title="Modèles" />
      <div className="page-body"><div className="container-xl">
        <ErrorBox error={error} />
        <div className="row row-cards">
          {m && Object.entries(m.modeles).map(([k, v]) => (
            <div key={k} className={Object.keys(m.modeles).length % 3 ? 'col-md-6' : 'col-md-6 col-lg-4'}><div className="card">
              <div className="card-header"><h3 className="card-title">{NAMES[key(k)] && <Swatch k={key(k)} />} {NAMES[key(k)] ?? k.replace('cnn_simple', 'CNN simple')}</h3><span className="badge bg-blue-lt ms-auto">{v.version}</span></div>
              <div className="card-body">
                <div className="subheader">Dice sur le test</div>
                <div className="h1 mb-2">{fmt(v.test_metrics?.Dice ?? v.dice_test)}</div>
                <div className="progress progress-sm mb-3"><div className="progress-bar bg-primary" style={{ width: `${100 * (v.test_metrics?.Dice ?? v.dice_test ?? 0)}%` }} /></div>
                <div className="datagrid">
                  {[['Entrée', `${m.size} × ${m.size} px`], ['Préparation', m.preprocess ?? 'resize'], ['Seuil', fmt(v.threshold ?? m.seuil, 2)], ['Paramètres', `${fmt(v.params_M ?? v.parametres_M, 2)} M`],
                    ...(v.test_metrics ? [['HD95 test', fmt(v.test_metrics.HD95, 1)], ['Fausses alarmes', `${v.test_metrics.FA_count}/${v.test_metrics.n_normal}`]] : [])].map(([t, c]) => (
                    <div key={t} className="datagrid-item"><div className="datagrid-title">{t}</div><div className="datagrid-content">{c}</div></div>))}
                </div>
              </div>
            </div></div>
          ))}
          {rs && <>
            <div className="col-sm-6 col-lg-3"><Stat title="Tâches de revue" value={rs.total} note={`${rs.todo} à faire`} /></div>
            <div className="col-sm-6 col-lg-3"><Stat title="Validées" value={rs.validated} note="masque accepté tel quel" /></div>
            <div className="col-sm-6 col-lg-3"><Stat title="Corrigées" value={rs.corrected} note={`rejets : ${rs.rejected}`} /></div>
            <div className="col-sm-6 col-lg-3"><Stat title="Temps par décision" value={rs.meanMinutesClaimToDecision == null ? '—' : `${rs.meanMinutesClaimToDecision.toFixed(1)} min`} note="en moyenne, depuis la prise en charge" /></div>
          </>}
          {fb.length > 0 && (
            <div className="col-12"><div className="card">
              <div className="card-header"><h3 className="card-title">Accord entre le radiologue et le modèle</h3></div>
              <div className="card-body">
                {fb.map(f => {
                  const total = f.validated + f.corrected + f.rejected;
                  const parts = [['Validé', f.validated, 'bg-green'], ['Corrigé', f.corrected, 'bg-yellow'], ['Rejeté', f.rejected, 'bg-red']] as const;
                  return (
                    <div key={f.model + f.version} className="mb-3">
                      <div className="d-flex justify-content-between mb-1"><span><Swatch k={f.model} /> {NAMES[f.model]} <span className="text-secondary">{f.version}</span></span><strong>{total ? `${(100 * f.acceptanceRate).toFixed(0)} % validés sans correction` : 'Aucune décision'}</strong></div>
                      <div className="progress progress-separated">{parts.map(([t, n, c]) => n > 0 && <div key={t} className={`progress-bar ${c}`} style={{ width: `${100 * n / total}%` }} title={`${t} : ${n}`} />)}</div>
                      <div className="text-secondary mt-1">{parts.map(([t, n, c]) => <span key={t} className="me-3"><span className={`legend me-1 ${c}`} />{t} : {n}</span>)}</div>
                    </div>
                  );
                })}
              </div>
            </div></div>
          )}
        </div>
      </div></div>
    </>
  );
}
