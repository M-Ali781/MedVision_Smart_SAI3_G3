import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useParams } from 'react-router-dom';
import { IconEye, IconEyeOff } from '@tabler/icons-react';
import { api, ExamResponse, ExamSummary, Page, Prediction, StatusChange } from '../api';
import { hasRole, useSession } from '../App';
import { MaskCanvasHandle, MaskLayer } from '../components/MaskCanvas';
import { Badge, COLORS, date, ErrorBox, fmt, NAMES, pct, Swatch } from '../components/ui';
import { LengthList, Panel, saveSnapshot, Study, useViewer, Viewport, ViewerShell } from '../components/Viewer';

type Kind = 'IMAGE' | 'UNET' | 'UNETPP' | 'ALL';
const TITLES: Record<Kind, string> = { IMAGE: 'Image', UNET: 'U-Net', UNETPP: 'U-Net++', ALL: 'Superposition' };

/** La clé remet l'écran à zéro quand on passe d'une étude à l'autre. */
export function ExamDetailPage() {
  const { id } = useParams();
  return <ExamViewer key={id} id={id!} />;
}

function ExamViewer({ id }: { id: string }) {
  const { roles } = useSession();
  const state = useViewer();
  const [exam, setExam] = useState<ExamResponse | null>(null);
  const [studies, setStudies] = useState<ExamSummary[]>([]);
  const [imageUrl, setImageUrl] = useState('');
  const [refUrl, setRefUrl] = useState<string | null>(null);
  const [pred, setPred] = useState<Prediction | null>(null);
  const [maskUrls, setMaskUrls] = useState<Record<string, string>>({});
  const [history, setHistory] = useState<StatusChange[]>([]);
  const [show, setShow] = useState<Record<string, boolean>>({ UNET: true, UNETPP: true, REF: false });
  const [opacity, setOpacity] = useState(0.45);
  const [chosenLayout, setLayout] = useState<number | null>(null);
  const [active, setActive] = useState<Kind>('ALL');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const canvas = useRef<MaskCanvasHandle>(null);

  const load = useCallback(async () => {
    try {
      const url = (path: string) => api<{ url: string }>(path).then(r => r.url);
      // Tout part en parallèle : l'image s'affiche sans attendre les masques
      await Promise.all([
        api<ExamResponse>(`/api/exams/${id}`).then(async e => { setExam(e); if (e.hasReferenceMask) setRefUrl(await url(`/api/exams/${id}/reference-mask-url`)); }),
        url(`/api/exams/${id}/image-url`).then(setImageUrl),
        api<StatusChange[]>(`/api/exams/${id}/history`).then(setHistory),
        api<Page<Prediction>>(`/api/predictions?examId=${id}&size=1`).then(async jobs => {
          const last = jobs.content[0] ?? null;
          if (last) setMaskUrls(Object.fromEntries(await Promise.all(last.results.map(async r => [r.model, await url(`/api/predictions/${last.id}/masks/${r.model}/url`)]))));
          setPred(last);
        }),
      ]);
    } catch (err) { setError(err); }
  }, [id]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { api<Page<ExamSummary>>('/api/exams?size=12').then(p => setStudies(p.content)).catch(() => undefined); }, []);
  // Segmentation lancée à l'import : l'écran se met à jour tout seul
  useEffect(() => {
    if (exam?.status !== 'SEGMENTING' || busy) return;
    const t = setTimeout(load, 3000);
    return () => clearTimeout(t);
  }, [exam, busy, load]);

  async function segment() {
    setBusy(true); setError(null);
    try {
      await api<Prediction>('/api/predictions', { method: 'POST', body: JSON.stringify({ examId: id, models: ['UNET', 'UNETPP'] }) });
      await load();
    } catch (err) { setError(err); await load(); } finally { setBusy(false); }
  }

  const layers = useMemo(() => {
    const one = (k: string): MaskLayer[] => {
      const url = k === 'REF' ? refUrl : maskUrls[k];
      return url && show[k] ? [{ url, color: COLORS[k], label: NAMES[k] }] : [];
    };
    return { IMAGE: [], UNET: one('UNET'), UNETPP: one('UNETPP'), ALL: ['REF', 'UNET', 'UNETPP'].flatMap(one) } as Record<Kind, MaskLayer[]>;
  }, [show, maskUrls, refUrl]);

  const hasMasks = !!pred?.results.length;
  const layout = hasMasks ? chosenLayout ?? (window.innerWidth < 992 ? 1 : 4) : 1;
  const kinds: Kind[] = !hasMasks ? ['ALL'] : layout === 4 ? ['IMAGE', 'UNET', 'UNETPP', 'ALL'] : layout === 2 ? ['UNET', 'UNETPP'] : [active];
  const list = exam && !studies.some(s => s.id === id) ? [exam, ...studies] : studies;
  const disagree = pred?.interModelDice != null && pred.interModelDice < 0.7;

  return (
    <ViewerShell back="/exams" title={exam?.code ?? 'Examen'} badges={exam && <Badge value={exam.status} />} state={state} layout={layout}
      layouts={hasMasks ? [1, 2, 4] : []} onLayout={n => { setLayout(n); if (n === 2 && active !== 'UNET') setActive('UNETPP'); }}
      onSnapshot={() => saveSnapshot(canvas.current, `${exam?.code ?? 'examen'}_${TITLES[active]}`)}
      left={<><h2 className="v-head">Études récentes</h2>{list.map(s => <Study key={s.id} to={`/exams/${s.id}`} examId={s.id} current={s.id === id} title={s.code}>{s.pseudoPatientCode}<Badge value={s.status} /></Study>)}</>}
      right={exam && <>
        <ErrorBox error={error} />
        {hasRole(roles, 'OPERATEUR', 'RADIOLOGUE', 'DATA_SCIENTIST', 'ADMIN') && (
          <button className="btn btn-primary w-100 mb-3" disabled={busy || exam.status === 'SEGMENTING'} onClick={segment}>{busy || exam.status === 'SEGMENTING' ? 'Segmentation…' : 'Segmenter (U-Net + U-Net++)'}</button>
        )}
        <Panel title={<>Segmentations {pred && <Badge value={pred.status} />}</>}>
          {pred?.errorMessage && <div className="alert alert-danger">{pred.errorCode} : {pred.errorMessage}</div>}
          {!pred && !refUrl && <p className="v-hint">Aucun masque. Lancer la segmentation pour comparer les deux modèles.</p>}
          {['UNET', 'UNETPP', 'REF'].filter(k => k === 'REF' ? refUrl : maskUrls[k]).map(k => {
            const r = pred?.results.find(x => x.model === k);
            return (
              <div key={k} className="v-seg">
                <div className="v-segtop"><Swatch k={k} /><strong title={r?.modelVersion}>{NAMES[k]}</strong>
                  <button type="button" className="v-tool sm ms-auto" aria-pressed={show[k]} title={show[k] ? 'Masquer' : 'Afficher'} aria-label={`${show[k] ? 'Masquer' : 'Afficher'} ${NAMES[k]}`} onClick={() => setShow({ ...show, [k]: !show[k] })}>{show[k] ? <IconEye size={17} /> : <IconEyeOff size={17} />}</button></div>
                {r ? <dl className="v-dl"><dt>Dice réf.</dt><dd>{fmt(r.diceVsReference)}</dd><dt>IoU réf.</dt><dd>{fmt(r.iouVsReference)}</dd><dt>Surface</dt><dd>{pct(r.lesionRatio)}</dd><dt>Confiance</dt><dd>{fmt(r.meanConfidence, 2)}</dd><dt>Latence</dt><dd>{r.latencyMs.toFixed(0)} ms</dd></dl>
                  : <p className="v-hint mb-0">Tracé de l'expert (BUSI), visible dans la superposition.</p>}
              </div>
            );
          })}
          {hasMasks && <>
            <div className={`v-agree ${disagree ? 'bad' : ''}`}>Dice entre les deux modèles <strong>{fmt(pred!.interModelDice)}</strong>{disagree && <small>Désaccord : revue prioritaire</small>}</div>
            <label className="v-range">Opacité<input type="range" className="form-range" min={0.1} max={0.9} step={0.05} value={opacity} onChange={e => setOpacity(+e.target.value)} /></label>
          </>}
        </Panel>
        <Panel title="Mesures"><LengthList state={state} /></Panel>
        <Panel title="Examen">
          <dl className="v-dl one"><dt>Patient (pseudo)</dt><dd>{exam.pseudoPatientCode}</dd><dt>Catégorie de référence</dt><dd>{exam.referenceCategory ?? '—'}</dd><dt>Importé par</dt><dd>{exam.createdBy}</dd></dl>
        </Panel>
        <Panel title="Historique">
          <ul className="v-time">{history.map((h, i) => <li key={i}><Badge value={h.toStatus} /><span>{h.reason}</span><small>{date(h.changedAt)}</small></li>)}</ul>
        </Panel>
      </>}>
      {!exam || !imageUrl ? <div className="v-wait">{error ? <ErrorBox error={error} /> : 'Chargement…'}</div> : kinds.map(k => {
        const r = pred?.results.find(x => x.model === k);
        const on = k === active || kinds.length === 1;
        return <Viewport key={k} state={state} active={on} onSelect={() => setActive(k)} onMaximize={hasMasks ? () => { setActive(k); setLayout(layout === 1 ? 4 : 1); } : undefined}
          canvas={on ? canvas : undefined} title={<><strong>{hasMasks ? TITLES[k] : 'Image'}</strong>{exam.pseudoPatientCode}</>} info={r && <>Dice réf. {fmt(r.diceVsReference)} · Surface {pct(r.lesionRatio)}</>}
          imageUrl={imageUrl} width={exam.image.width} height={exam.image.height} layers={layers[k]} opacity={opacity} />;
      })}
    </ViewerShell>
  );
}
