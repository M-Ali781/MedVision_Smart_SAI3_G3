import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { api, ExamResponse, multipart, Page, TaskDetail, TaskSummary } from '../api';
import { useSession } from '../App';
import { MaskCanvasHandle, MaskLayer } from '../components/MaskCanvas';
import { Badge, COLORS, date, ErrorBox, fmt, NAMES, pct, Swatch } from '../components/ui';
import { LengthList, Panel, saveSnapshot, Study, useViewer, Viewport, ViewerShell } from '../components/Viewer';

/** UC10 / UC11 : comparer les deux masques, valider, corriger au pinceau ou rejeter. */
export function ReviewPage() {
  const { id } = useParams();
  return <ReviewViewer key={id} id={id!} />;
}

function ReviewViewer({ id }: { id: string }) {
  const navigate = useNavigate();
  const { user } = useSession();
  const state = useViewer();
  const [d, setD] = useState<TaskDetail | null>(null);
  const [exam, setExam] = useState<ExamResponse | null>(null);
  const [tasks, setTasks] = useState<TaskSummary[]>([]);
  const [chosen, setChosen] = useState('UNETPP');
  const [layout, setLayout] = useState(window.innerWidth < 992 ? 1 : 2);
  const [editing, setEditing] = useState(false);
  const [brush, setBrush] = useState(10);
  const [opacity, setOpacity] = useState(0.45);
  const [comment, setComment] = useState('');
  const [history, setHistory] = useState<{ action: string; actor: string; at: string }[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const canvas = useRef<MaskCanvasHandle>(null);

  const load = useCallback(async () => {
    try {
      const t = await api<TaskDetail>(`/api/reviews/${id}`);
      setD(t);
      if (!t.masks.some(m => m.model === 'UNETPP') && t.masks[0]) setChosen(t.masks[0].model);   // segmentation partielle
      setHistory(await api(`/api/reviews/${id}/history`));
      setExam(await api<ExamResponse>(`/api/exams/${t.task.examId}`));
    } catch (e) { setError(e); }
  }, [id]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { api<Page<TaskSummary>>('/api/reviews?size=12').then(p => setTasks(p.content)).catch(() => undefined); }, []);

  const mine = d?.task.status === 'IN_PROGRESS' && d.task.assignedTo === user?.profile.preferred_username;
  const layers = useMemo(() => Object.fromEntries((d?.masks ?? []).map(m => [m.model, { url: m.maskUrl, color: COLORS[m.model], label: NAMES[m.model] } as MaskLayer])), [d]);

  function edit(on: boolean) { setEditing(on); state.setTool(on ? 'brush' : 'pan'); }

  async function decide(decision: 'VALIDATED' | 'CORRECTED' | 'REJECTED') {
    if (!d) return;
    setError(null); setBusy(true);
    try {
      const correctedMask = decision === 'CORRECTED' ? (await canvas.current?.exportMask()) ?? undefined : undefined;
      await api(`/api/reviews/${id}/decision`, {
        method: 'POST',
        body: multipart({ decision: { decision, chosenModel: decision === 'REJECTED' ? null : chosen, comment: comment || null, version: d.task.version }, correctedMask }),
      });
      navigate('/reviews');
    } catch (e) { setError(e); if (!editing) load(); } finally { setBusy(false); }
  }
  async function release() {
    try { await api(`/api/reviews/${id}/release`, { method: 'POST' }); navigate('/reviews'); } catch (e) { setError(e); }
  }

  const shown = d?.masks.filter(m => (!editing && layout === 2) || m.model === chosen) ?? [];
  const list = d && !tasks.some(t => t.id === id) ? [d.task, ...tasks] : tasks;
  return (
    <ViewerShell back="/reviews" title={exam ? `Revue ${exam.code}` : 'Revue'} state={state} editing={editing}
      badges={d && <><Badge value={d.task.priority} /><Badge value={d.task.status} /></>}
      layout={shown.length > 1 ? 2 : 1} layouts={editing || (d?.masks.length ?? 0) < 2 ? [] : [1, 2]} onLayout={setLayout}
      onSnapshot={() => saveSnapshot(canvas.current, `${exam?.code ?? 'revue'}_${NAMES[chosen]}`)}
      left={<><h2 className="v-head">File de revue</h2>{list.map(t => <Study key={t.id} to={`/reviews/${t.id}`} examId={t.examId} current={t.id === id} title={`Dice ${fmt(t.interModelDice)}`}>{date(t.createdAt)}<Badge value={t.priority === 'HIGH' && t.status === 'TODO' ? 'HIGH' : t.status} /></Study>)}</>}
      right={d && <>
        <ErrorBox error={error} />
        <Panel title={editing ? `Correction de ${NAMES[chosen]}` : 'Masque retenu'}>
          {!editing && <div role="radiogroup" aria-label="Masque retenu">{d.masks.map(m => (
            <button key={m.model} type="button" role="radio" aria-checked={chosen === m.model} className={`v-seg pick ${chosen === m.model ? 'on' : ''}`} onClick={() => setChosen(m.model)}>
              <span className="v-segtop"><Swatch k={m.model} /><strong>{NAMES[m.model]}</strong>{chosen === m.model && <span className="ms-auto">Retenu</span>}</span>
              <span className="v-hint">Surface {pct(m.result.lesionRatio)} · confiance {fmt(m.result.meanConfidence, 2)}{m.result.diceVsReference != null && <> · Dice réf. {fmt(m.result.diceVsReference)}</>}</span>
            </button>))}</div>}
          {editing && <label className="v-range">Taille du trait : {2 * brush} px<input type="range" className="form-range" min={2} max={40} value={brush} onChange={e => setBrush(+e.target.value)} /></label>}
          <label className="v-range">Opacité<input type="range" className="form-range" min={0.1} max={0.9} step={0.05} value={opacity} onChange={e => setOpacity(+e.target.value)} /></label>
          <div className={`v-agree ${d.task.priority === 'HIGH' ? 'bad' : ''}`}>Dice entre les deux modèles <strong>{fmt(d.task.interModelDice)}</strong></div>
        </Panel>
        {mine ? (
          <Panel title="Décision">
            <label className="v-range">Commentaire (obligatoire pour un rejet)<textarea className="form-control mt-1" rows={2} value={comment} onChange={e => setComment(e.target.value)} maxLength={1000} /></label>
            <div className="d-grid gap-2">
              {editing ? <>
                <button className="btn btn-success" disabled={busy} onClick={() => decide('CORRECTED')}>Enregistrer la correction</button>
                <button className="btn" disabled={busy} onClick={() => edit(false)}>Annuler la correction</button>
              </> : <>
                <button className="btn btn-success" disabled={busy} onClick={() => decide('VALIDATED')}>Valider le masque {NAMES[chosen]}</button>
                <button className="btn" disabled={busy} onClick={() => edit(true)}>Corriger {NAMES[chosen]}</button>
                <button className="btn btn-outline-danger" disabled={busy || !comment.trim()} title={comment.trim() ? undefined : 'Écrire d’abord un commentaire'} onClick={() => decide('REJECTED')}>Rejeter</button>
                <button className="btn btn-ghost-secondary" disabled={busy} onClick={release}>Libérer la tâche</button>
              </>}
            </div>
          </Panel>
        ) : d.decision ? (
          <Panel title={<>Décision <Badge value={d.decision.decision} /></>}>
            <p className="mb-1">{d.decision.chosenModel && <>Modèle retenu : {NAMES[d.decision.chosenModel]}. </>}Par {d.decision.reviewer}, le {date(d.decision.decidedAt)}.</p>
            {d.decision.comment && <p className="mb-0">« {d.decision.comment} »</p>}
          </Panel>
        ) : <Panel title="Décision"><p className="v-hint">{d.task.status === 'IN_PROGRESS' ? `Tâche prise en charge par ${d.task.assignedTo}.` : 'Prendre la tâche en charge depuis la file pour statuer.'}</p></Panel>}
        <Panel title="Mesures"><LengthList state={state} /></Panel>
        <Panel title="Journal d'audit"><ul className="v-time">{history.map((h, i) => <li key={i}><span>{h.action} · {h.actor}</span><small>{date(h.at)}</small></li>)}</ul></Panel>
      </>}>
      {!d ? <div className="v-wait">{error ? <ErrorBox error={error} /> : 'Chargement…'}</div> : shown.map(m => (
        <Viewport key={m.model} state={state} active={m.model === chosen} onSelect={() => setChosen(m.model)} onMaximize={d.masks.length > 1 ? () => { setChosen(m.model); setLayout(layout === 1 ? 2 : 1); } : undefined}
          canvas={m.model === chosen ? canvas : undefined} title={<><strong>{NAMES[m.model]}</strong>{exam?.pseudoPatientCode}</>} info={editing ? 'Correction en cours' : <>Surface {pct(m.result.lesionRatio)}</>}
          imageUrl={d.imageUrl} width={d.width} height={d.height} layers={editing ? [] : [layers[m.model]]} editable={editing ? layers[m.model] : undefined} opacity={opacity} brush={brush} />
      ))}
    </ViewerShell>
  );
}
