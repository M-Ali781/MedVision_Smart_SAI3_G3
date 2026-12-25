import { PointerEvent, useEffect, useMemo, useState } from 'react';
import { IconChevronLeft, IconChevronRight, IconDownload } from '@tabler/icons-react';
import { send } from '../api';
import { COLORS, ErrorBox, fmt, PageHeader, Stat } from '../components/ui';

type Metric = 'dice' | 'dice_small' | 'iou' | 'hd95' | 'false_alarm_count' | 'missed_lesion_count' | 'n_normal' | 'n_positive' | 'dice_boot_ci_low' | 'dice_boot_ci_high';
interface Run {
  id: string; arch: string; name: string; resolution: number; filters: number | null; seed: number; params: number | null; stage: string; loss: string;
  epochs: number | null; bestEpoch: number | null; cpuMs: number | null; valDice: number; test: Partial<Record<Metric, number | null>>; history?: [number, number, number, number][];
}
interface Series { id: string; label: string; note: string; runs: Run[] }
interface Img { file: string; w: number; h: number; category: string; size: string; ref: string }
interface Data { series: Series[]; images: Record<string, Img>; split: Record<string, Record<string, number>>; dedup: { groups: number; pairs: number }; resize: { resolution: number; lost: number; mean: number; min: number }[] }
type Contours = Record<string, Record<string, [string, number | null]>>;

const BASE = '/experiences/';
const load = <T,>(f: string): Promise<T> => send(BASE + f).then(r => { if (!r.ok) throw new Error(`Résultats introuvables (${f})`); return r.json(); });
const PALETTE = ['#257de0', '#f47230', '#00b894', '#f2a600'];
const rgb = (k: string) => `rgb(${COLORS[k].join(',')})`;
const CATEGORY: Record<string, string> = { benign: 'Bénigne', malignant: 'Maligne', normal: 'Normale' };
const SIZE: Record<string, string> = { small: 'petite lésion', medium: 'lésion moyenne', large: 'grande lésion', normal: 'sans lésion' };
const LOSS: Record<string, string> = { bce_dice: '', none: '', gini: '', yolo_default: '' };
const detail = (r: Run) => [`${r.resolution} px`, r.filters && `${r.filters} filtres`, LOSS[r.loss] ?? r.loss].filter(Boolean).join(', ');

/** Phases du notebook GPU, dans l'ordre d'exécution (scripts/run_experiments.py). */
const STAGES: [string, string, string][] = [
  ['fair', 'Comparaison équitable', 'U-Net et U-Net++ à 512 px : 16 filtres, 32 filtres, puis encodeur ResNet34 commun'],
  ['resolutions', 'Résolutions', 'U-Net++ à 96, 128, 256 et 512 px'],
  ['baselines', 'Modèles de référence', 'Otsu, Random Forest, CNN simple, YOLO11n-seg avec et sans préentraînement'],
  ['losses', 'Fonctions de perte', 'BCE, Dice, BCE + Dice, Focal, Tversky, Focal Tversky (phase étendue)'],
  ['ara_tune', 'Réglage de ARA', 'τ, part de négatifs difficiles, λ et μ, choisis sur la validation (phase étendue)'],
  ['ablation', 'Ablation de ARA', 'Huit configurations sur trois graines (phase étendue)'],
];

const METRICS: { key: Metric; label: string; hint: string; max?: number }[] = [
  { key: 'dice', label: 'Dice', hint: 'Images avec lésion. Plus haut est meilleur.', max: 1 },
  { key: 'dice_small', label: 'Dice, petites lésions', hint: 'Plus haut est meilleur.', max: 1 },
  { key: 'false_alarm_count', label: 'Fausses alarmes', hint: 'Images normales où une lésion est dessinée. Plus bas est meilleur.' },
  { key: 'missed_lesion_count', label: 'Lésions manquées', hint: 'Moins de 10 % de la lésion retrouvée. Plus bas est meilleur.' },
  { key: 'hd95', label: 'HD95 (px)', hint: 'Distance entre les contours. Plus bas est meilleur.' },
];

function Bars({ runs, metric }: { runs: Run[]; metric: typeof METRICS[number] }) {
  const count = metric.key === 'false_alarm_count' ? 'n_normal' : metric.key === 'missed_lesion_count' ? 'n_positive' : null;
  const value = (r: Run) => r.test[metric.key] ?? 0;
  const rows = [...runs].sort((a, b) => metric.max ? value(b) - value(a) : value(a) - value(b));
  const max = metric.max ?? (count ? runs[0]?.test[count] ?? 1 : Math.max(1, ...runs.map(value)));
  const ci = metric.key === 'dice' && rows.some(r => r.test.dice_boot_ci_low != null);
  return (
    <>
      <div className="bars">{rows.map(r => {
        const lo = r.test.dice_boot_ci_low, hi = r.test.dice_boot_ci_high;
        const text = count ? `${value(r)}/${r.test[count]}` : fmt(value(r), metric.key === 'hd95' ? 1 : 3);
        return [
          <div key={r.id + 'n'} className="name">{r.name}<small>{detail(r)}</small></div>,
          <div key={r.id + 'b'} className="track" title={`${r.name}, ${detail(r)} : ${text}${ci && lo != null && hi != null ? ` (IC 95 % : ${fmt(lo)} à ${fmt(hi)})` : ''}`}>
            <div className="bar" style={{ width: `${100 * value(r) / max}%` }} />
            {ci && lo != null && hi != null && <div className="ci" style={{ left: `${100 * lo}%`, width: `${100 * (hi - lo)}%` }} />}
          </div>,
          <strong key={r.id + 'v'} className="num text-end">{text}</strong>,
        ];
      })}</div>
      <p className="text-secondary mt-3 mb-0">{metric.hint}{ci && ' Le trait horizontal est l\'intervalle de confiance à 95 % ; il n\'a pas été calculé pour les modèles sans trait.'}</p>
    </>
  );
}

function Curves({ runs }: { runs: Run[] }) {
  const [at, setAt] = useState<number | null>(null);
  const W = 460, H = 280, L = 36, B = 28, R = 8;
  const last = Math.max(...runs.map(r => r.history![r.history!.length - 1][0]));
  const x = (e: number) => L + (W - L - R) * (e - 1) / Math.max(1, last - 1), y = (d: number) => 8 + (H - B - 8) * (1 - d / 0.8);
  const move = (e: PointerEvent<SVGSVGElement>) => {
    const b = e.currentTarget.getBoundingClientRect();
    setAt(Math.min(last, Math.max(1, Math.round(1 + ((e.clientX - b.left) / b.width * W - L) / (W - L - R) * (last - 1)))));
  };
  const ticks = [1, ...Array.from({ length: Math.floor(last / 10) }, (_, i) => 10 * (i + 1))];
  return (
    <div className="curve-box">
      <div className="mb-2">{runs.map((r, i) => <span key={r.id} className="me-3 d-inline-block"><span className="key" style={{ background: PALETTE[i] }} />{r.name}, {r.resolution} px</span>)}</div>
      <svg className="curves" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Dice de validation par époque" onPointerMove={move} onPointerLeave={() => setAt(null)}>
        <rect width={W} height={H} fill="transparent" />
        {[0, .2, .4, .6, .8].map(v => <g key={v}><line x1={L} x2={W - R} y1={y(v)} y2={y(v)} stroke="#e3e7ec" /><text x={L - 8} y={y(v) + 4} textAnchor="end">{v.toFixed(1)}</text></g>)}
        {ticks.map(t => <text key={t} x={x(t)} y={H - 8} textAnchor="middle">{t}</text>)}
        {at && <line x1={x(at)} x2={x(at)} y1={8} y2={H - B} stroke="#8a97a8" />}
        {runs.map((r, i) => <g key={r.id}>
          <polyline points={r.history!.map(h => `${x(h[0])},${y(h[1])}`).join(' ')} fill="none" stroke={PALETTE[i]} strokeWidth={2} strokeLinejoin="round" />
          {r.history!.filter(h => h[0] === (at ?? r.bestEpoch)).map(h => <circle key={h[0]} cx={x(h[0])} cy={y(h[1])} r={4.5} fill={PALETTE[i]} stroke="#fff" strokeWidth={2} />)}
        </g>)}
      </svg>
      {at && <div className="curve-tip" style={at > last / 2 ? { right: `${100 - 100 * x(at) / W + 2}%` } : { left: `${100 * x(at) / W + 2}%` }}>
        <strong>Époque {at}</strong>{runs.map((r, i) => <div key={r.id}><span className="key" style={{ background: PALETTE[i] }} />{r.resolution} px : {fmt(r.history!.find(h => h[0] === at)?.[1])}</div>)}</div>}
      <p className="text-secondary mt-2 mb-0">Dice de validation par époque. Le point marque l'époque retenue pour le test.</p>
    </div>
  );
}

function Gallery({ data, runs, contours }: { data: Data; runs: Run[]; contours: Contours }) {
  const [cat, setCat] = useState('');
  const names = useMemo(() => Object.keys(data.images).filter(n => !cat || data.images[n].category === cat)
    .sort((a, b) => data.images[a].category.localeCompare(data.images[b].category) || parseInt(a.match(/\d+/)![0]) - parseInt(b.match(/\d+/)![0])), [data, cat]);
  const [name, setName] = useState('benign/benign (28)');
  const current = names.includes(name) ? name : names[0];
  const img = data.images[current], i = names.indexOf(current);
  const step = (d: number) => setName(names[(i + d + names.length) % names.length]);
  const tile = (path?: string) => (
    <svg viewBox={`0 0 ${img.w} ${img.h}`} role="img" aria-label={path === undefined ? 'Échographie et contour de référence' : 'Masque prédit et contour de référence'}>
      <image href={`${BASE}images/${img.file}`} width={img.w} height={img.h} />
      {path && <path d={path} fill={rgb('UNETPP')} fillOpacity={.4} fillRule="evenodd" stroke={rgb('UNETPP')} strokeWidth={1.5} />}
      <path d={img.ref} fill="none" stroke={rgb('REF')} strokeWidth={2} />
    </svg>
  );
  return (
    <div className="card">
      <div className="card-header flex-wrap gap-2">
        <h3 className="card-title me-auto">Masques sur les images de test</h3>
        <select className="form-select w-auto" aria-label="Catégorie" value={cat} onChange={e => setCat(e.target.value)}>
          <option value="">Toutes les catégories</option>{Object.entries(CATEGORY).map(([k, t]) => <option key={k} value={k}>{t}</option>)}
        </select>
        <div className="btn-list flex-nowrap">
          <button className="btn btn-icon" aria-label="Image précédente" onClick={() => step(-1)}><IconChevronLeft size={18} /></button>
          <select className="form-select w-auto" aria-label="Image de test" value={current} onChange={e => setName(e.target.value)}>{names.map(n => <option key={n} value={n}>{n.split('/')[1]}</option>)}</select>
          <button className="btn btn-icon" aria-label="Image suivante" onClick={() => step(1)}><IconChevronRight size={18} /></button>
        </div>
      </div>
      <div className="card-body">
        <p className="text-secondary">
          Image {i + 1} sur {names.length} : {CATEGORY[img.category].toLowerCase()}, {SIZE[img.size] ?? img.size}.
          <span className="ms-3 d-inline-block"><span className="key" style={{ background: rgb('REF') }} />Référence</span><span className="ms-3 d-inline-block"><span className="key" style={{ background: rgb('UNETPP') }} />Masque du modèle</span>
        </p>
        <div className="gallery">
          <figure>{tile()}<figcaption><span>Échographie</span></figcaption></figure>
          {runs.map(r => {
            const shape = contours[r.id]?.[current];
            if (!shape) return null;
            return <figure key={r.id}>{tile(shape[0])}<figcaption><span>{r.name}, {r.resolution} px</span><strong className="num text-nowrap">{shape[1] === null ? (shape[0] ? 'Fausse alarme' : 'Correct') : fmt(shape[1], 2)}</strong></figcaption></figure>;
          })}
        </div>
      </div>
    </div>
  );
}

/** Essais des notebooks Kaggle / Colab, exportés par scripts/experiences.py. */
export function ExperimentsPage() {
  const [data, setData] = useState<Data | null>(null);
  const [sid, setSid] = useState('');
  const [contours, setContours] = useState<Record<string, Contours>>({});
  const [metric, setMetric] = useState(METRICS[0]);
  const [error, setError] = useState<unknown>(null);
  useEffect(() => { load<Data>('index.json').then(d => { d.series.forEach(s => s.runs.sort((a, b) => a.name.localeCompare(b.name) || a.resolution - b.resolution)); setData(d); setSid((d.series.find(s => s.id === 'gpu60') ?? d.series[0]).id); }).catch(setError); }, []);
  useEffect(() => { if (sid && !contours[sid]) load<Contours>(`contours_${sid}.json`).then(c => setContours(o => ({ ...o, [sid]: c }))).catch(setError); }, [sid, contours]);
  const serie = data?.series.find(s => s.id === sid);
  const curves = serie?.runs.filter(r => r.history?.length).sort((a, b) => a.name.localeCompare(b.name) || a.resolution - b.resolution).slice(0, 4) ?? [];
  const sum = (k: string) => Object.values(data!.split[k]).reduce((a, b) => a + b, 0);
  const allRuns = data?.series.flatMap(s => s.runs) ?? [];
  return (
    <>
      <PageHeader pretitle="Intelligence artificielle" title="Expériences">
        <a className="btn" href={`${BASE}notebooks/MedVision_Kaggle_GPU_60ep.ipynb`} download><IconDownload size={18} className="me-1" aria-hidden />Notebook Kaggle</a>
        <a className="btn" href={`${BASE}notebooks/MedVision_Smart_Colab_Kaggle.ipynb`} download><IconDownload size={18} className="me-1" aria-hidden />Notebook Colab</a>
      </PageHeader>
      <div className="page-body"><div className="container-xl">
        <ErrorBox error={error} />
        {data && serie && <div className="row row-cards">
          <div className="col-sm-6 col-lg-3"><Stat title="Entraînement" value={sum('train')} note="images, dont 106 normales" /></div>
          <div className="col-sm-6 col-lg-3"><Stat title="Validation" value={sum('val')} note="arrêt anticipé et seuils" /></div>
          <div className="col-sm-6 col-lg-3"><Stat title="Test" value={sum('test')} note={`${data.split.test.benign} bénignes, ${data.split.test.malignant} malignes, ${data.split.test.normal} normales`} /></div>
          <div className="col-sm-6 col-lg-3"><Stat title="Quasi-doublons" value={`${data.dedup.pairs} paires`} note={`${data.dedup.groups} groupes, jamais coupés entre deux ensembles`} /></div>

          <div className="col-12 d-flex flex-wrap align-items-center gap-3">
            <div className="btn-group flex-wrap" role="group" aria-label="Série d'essais">{data.series.map(s => <button key={s.id} className={`btn ${s.id === sid ? 'btn-primary' : ''}`} aria-pressed={s.id === sid} onClick={() => setSid(s.id)}>{s.label}</button>)}</div>
            <span className="text-secondary">{serie.note}</span>
          </div>

          <div className="col-lg-7"><div className="card h-100">
            <div className="card-header flex-wrap gap-2"><h3 className="card-title me-auto">Résultats sur le test</h3>
              <select className="form-select w-auto" aria-label="Métrique" value={metric.key} onChange={e => setMetric(METRICS.find(m => m.key === e.target.value)!)}>{METRICS.map(m => <option key={m.key} value={m.key}>{m.label}</option>)}</select></div>
            <div className="card-body"><Bars runs={serie.runs} metric={metric} /></div>
          </div></div>
          <div className="col-lg-5"><div className="card h-100">
            <div className="card-header"><h3 className="card-title">Entraînement</h3></div>
            <div className="card-body">{curves.length ? <Curves runs={curves} /> : <p className="text-secondary mb-0">Aucune courbe enregistrée pour cette série.</p>}</div>
          </div></div>

          <div className="col-12">{contours[sid] && <Gallery data={data} runs={serie.runs} contours={contours[sid]} />}</div>

          <div className="col-12"><div className="card">
            <div className="card-header"><h3 className="card-title">Tous les chiffres de la série</h3></div>
            <div className="table-responsive"><table className="table table-vcenter card-table num figures">
              <thead><tr><th>Modèle</th><th>Entrée</th><th>Époques</th><th>Dice val.</th><th>Dice test</th><th>IoU test</th><th>Petites lésions</th><th>HD95</th><th>Fausses alarmes</th><th>Paramètres</th><th>CPU</th></tr></thead>
              <tbody>{serie.runs.map(r => <tr key={r.id}>
                <td>{r.name}</td><td>{r.resolution} px</td><td>{r.epochs ?? '—'}</td><td>{fmt(r.valDice)}</td><td><strong>{fmt(r.test.dice)}</strong></td><td>{fmt(r.test.iou)}</td><td>{fmt(r.test.dice_small)}</td><td>{fmt(r.test.hd95, 1)}</td>
                <td>{r.test.false_alarm_count}/{r.test.n_normal}</td><td>{r.params ? `${(r.params / 1e6).toFixed(2)} M` : '—'}</td><td>{r.cpuMs ? `${r.cpuMs.toFixed(0)} ms` : '—'}</td></tr>)}</tbody>
            </table></div>
          </div></div>

          <div className="col-lg-7"><div className="card h-100">
            <div className="card-header"><h3 className="card-title">Phases des notebooks</h3></div>
            <div className="table-responsive"><table className="table table-vcenter card-table">
              <thead><tr><th>Phase</th><th>Tailles testées</th></tr></thead>
              <tbody>{STAGES.map(([k, t, d]) => {
                const sizes = [...new Set(allRuns.filter(r => r.stage === k).map(r => r.resolution))].sort((a, b) => a - b);
                return <tr key={k}><td><strong>{t}</strong><div className="text-secondary">{d}</div></td><td className="text-nowrap">{sizes.length ? sizes.join(', ') + ' px' : <span className="badge bg-secondary-lt">À lancer sur GPU</span>}</td></tr>;
              })}</tbody>
            </table></div>
          </div></div>
          <div className="col-lg-5"><div className="card h-100">
            <div className="card-header"><h3 className="card-title">Effet du redimensionnement</h3></div>
            <div className="card-body flex-grow-0 pb-0"><p className="text-secondary">Masque de référence réduit à la taille d'entrée, puis ramené à l'origine et comparé à lui-même. La perte vient de la taille seule, sans aucun modèle.</p></div>
            <div className="table-responsive"><table className="table card-table num"><thead><tr><th>Entrée</th><th>Dice moyen</th><th>Dice minimal</th><th>Lésions effacées</th></tr></thead>
              <tbody>{data.resize.map(r => <tr key={r.resolution}><td>{r.resolution} px</td><td>{fmt(r.mean)}</td><td>{fmt(r.min)}</td><td>{r.lost}</td></tr>)}</tbody></table></div>
          </div></div>
        </div>}
      </div></div>
    </>
  );
}
