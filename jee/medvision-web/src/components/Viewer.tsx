import { ReactNode, RefObject, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  IconArrowLeft, IconArrowsMove, IconBrush, IconCamera, IconContrast, IconEraser, IconLayoutGrid, IconLayoutSidebar, IconLayoutSidebarRight,
  IconMaximize, IconRefresh, IconRuler2, IconSquare, IconColumns2, IconTrash, IconZoomIn,
} from '@tabler/icons-react';
import { api } from '../api';
import { MaskCanvas, MaskCanvasHandle, MaskLayer } from './MaskCanvas';

/*
 * Visionneuse d'échographies, dans l'esprit d'OHIF : barre d'outils, liste d'études, grille de vues, panneau de mesures.
 * OHIF lui-même lit des séries DICOM ; nos images sont des PNG ou des JPEG, d'où ce composant dédié.
 */
export type Tool = 'pan' | 'zoom' | 'contrast' | 'length' | 'brush' | 'eraser';
export interface View { zoom: number; x: number; y: number; brightness: number; contrast: number }
export interface Length { x1: number; y1: number; x2: number; y2: number }
export const INITIAL_VIEW: View = { zoom: 1, x: 0, y: 0, brightness: 1, contrast: 1 };
export const lengthPx = (l: Length) => Math.hypot(l.x2 - l.x1, l.y2 - l.y1);
const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));

/** État partagé par toutes les vues : déplacer ou agrandir l'une déplace les autres, pour comparer au même endroit. */
export function useViewer(initial: Tool = 'pan') {
  const [tool, setTool] = useState<Tool>(initial);
  const [view, setView] = useState<View>(INITIAL_VIEW);
  const [lengths, setLengths] = useState<Length[]>([]);
  return { tool, setTool, view, setView, lengths, setLengths };
}
export type ViewerState = ReturnType<typeof useViewer>;

const TOOLS = [
  { id: 'pan', text: 'Déplacer', icon: IconArrowsMove }, { id: 'zoom', text: 'Zoom', icon: IconZoomIn },
  { id: 'contrast', text: 'Contraste', icon: IconContrast }, { id: 'length', text: 'Mesurer une longueur', icon: IconRuler2 },
] as const;
const EDIT_TOOLS = [{ id: 'brush', text: 'Pinceau', icon: IconBrush }, { id: 'eraser', text: 'Gomme', icon: IconEraser }] as const;
const LAYOUTS = [{ n: 1, text: 'Une vue', icon: IconSquare }, { n: 2, text: 'Deux vues', icon: IconColumns2 }, { n: 4, text: 'Quatre vues', icon: IconLayoutGrid }] as const;

export function ViewerShell({ back, title, badges, state, editing = false, layout, layouts = [], onLayout, onSnapshot, left, right, children }: {
  back: string; title: string; badges?: ReactNode; state: ViewerState; editing?: boolean;
  layout: number; layouts?: number[]; onLayout?: (n: number) => void; onSnapshot: () => void; left: ReactNode; right: ReactNode; children: ReactNode;
}) {
  const [showLeft, setShowLeft] = useState(true);
  const [showRight, setShowRight] = useState(true);
  const root = useRef<HTMLDivElement>(null);
  const button = (on: boolean, text: string, Icon: typeof IconBrush, act: () => void) => (
    <button key={text} type="button" className={`v-tool ${on ? 'on' : ''}`} title={text} aria-label={text} aria-pressed={on} onClick={act}><Icon size={20} stroke={1.7} /></button>
  );
  return (
    <div className="viewer" data-bs-theme="dark" ref={root}>
      <header className="v-top">
        <Link to={back} className="v-tool" title="Retour" aria-label="Retour"><IconArrowLeft size={20} /></Link>
        <h1>{title}</h1>{badges}
        <div className="v-tools" role="toolbar" aria-label="Outils d'image">
          {(editing ? [...EDIT_TOOLS, ...TOOLS] : TOOLS).map(t => button(state.tool === t.id, t.text, t.icon, () => state.setTool(t.id)))}
          <span className="v-sep" />
          {button(false, 'Réinitialiser la vue', IconRefresh, () => state.setView(INITIAL_VIEW))}
          {button(false, 'Enregistrer la vue en PNG', IconCamera, onSnapshot)}
          {layouts.length > 1 && <><span className="v-sep" />{LAYOUTS.filter(l => layouts.includes(l.n)).map(l => button(layout === l.n, l.text, l.icon, () => onLayout?.(l.n)))}</>}
        </div>
        <div className="v-tools">
          {button(showLeft, 'Panneau des études', IconLayoutSidebar, () => setShowLeft(!showLeft))}
          {button(showRight, 'Panneau des résultats', IconLayoutSidebarRight, () => setShowRight(!showRight))}
          {button(false, 'Plein écran', IconMaximize, () => { if (document.fullscreenElement) document.exitFullscreen(); else root.current?.requestFullscreen(); })}
        </div>
      </header>
      <div className="v-body">
        {showLeft && <aside className="v-left" aria-label="Études">{left}</aside>}
        <main className={`v-grid n${layout}`}>{children}</main>
        {showRight && <aside className="v-right" aria-label="Résultats">{right}</aside>}
      </div>
    </div>
  );
}

export function Viewport({ state, title, info, active = false, onSelect, onMaximize, canvas, imageUrl, width, height, layers, editable, opacity, brush }: {
  state: ViewerState; title: ReactNode; info?: ReactNode; active?: boolean; onSelect?: () => void; onMaximize?: () => void; canvas?: RefObject<MaskCanvasHandle>;
  imageUrl: string; width: number; height: number; layers: MaskLayer[]; editable?: MaskLayer; opacity: number; brush?: number;
}) {
  const { tool, view, setView, lengths, setLengths } = state;
  const box = useRef<HTMLDivElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ w: 0, h: 0 });
  const [draft, setDraft] = useState<Length | null>(null);
  const from = useRef<{ x: number; y: number; view: View } | null>(null);
  const painting = !!editable && (tool === 'brush' || tool === 'eraser');

  useEffect(() => {
    const el = box.current!;
    const ro = new ResizeObserver(() => setSize({ w: el.clientWidth, h: el.clientHeight }));
    // Écouteur natif : React déclare « wheel » passif, ce qui interdit de bloquer le défilement de la page.
    const wheel = (e: WheelEvent) => { e.preventDefault(); setView(v => ({ ...v, zoom: clamp(v.zoom * Math.exp(-e.deltaY / 600), 0.5, 12) })); };
    ro.observe(el); el.addEventListener('wheel', wheel, { passive: false });
    return () => { ro.disconnect(); el.removeEventListener('wheel', wheel); };
  }, [setView]);

  const fit = Math.min(size.w / width, size.h / height) || 0;
  const w = width * fit * view.zoom, h = height * fit * view.zoom;
  const point = (e: React.PointerEvent) => {
    const r = stage.current!.getBoundingClientRect();
    return [clamp((e.clientX - r.left) * width / r.width, 0, width), clamp((e.clientY - r.top) * height / r.height, 0, height)] as const;
  };

  function down(e: React.PointerEvent<HTMLDivElement>) {
    if (e.button !== 0) return;
    onSelect?.();
    if (painting) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    from.current = { x: e.clientX, y: e.clientY, view };
    if (tool === 'length') { const [x, y] = point(e); setDraft({ x1: x, y1: y, x2: x, y2: y }); }
  }
  function move(e: React.PointerEvent<HTMLDivElement>) {
    const f = from.current;
    if (!f) return;
    const dx = e.clientX - f.x, dy = e.clientY - f.y;
    if (tool === 'length') { const [x, y] = point(e); setDraft(d => d && { ...d, x2: x, y2: y }); }
    else if (tool === 'zoom') setView({ ...f.view, zoom: clamp(f.view.zoom * Math.exp(-dy / 200), 0.5, 12) });
    else if (tool === 'contrast') setView({ ...f.view, contrast: clamp(f.view.contrast + dx / 250, 0.2, 4), brightness: clamp(f.view.brightness - dy / 250, 0.2, 4) });
    else setView({ ...f.view, x: clamp(f.view.x + dx / w, -1, 1), y: clamp(f.view.y + dy / h, -1, 1) });
  }
  function up() {
    from.current = null;
    if (draft && lengthPx(draft) >= 3) setLengths(l => [...l, draft]);
    setDraft(null);
  }

  const k = fit * view.zoom || 1;   // épaisseur constante à l'écran, quel que soit le zoom
  return (
    <section className={`v-port ${active ? 'active' : ''} t-${painting ? 'brush' : tool}`}>
      <div className="v-stagebox" ref={box} onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onDoubleClick={() => { if (tool !== 'length' && !painting) onMaximize?.(); }}>
        <div className="v-stage" ref={stage} style={{ width: w, height: h, transform: `translate(-50%, -50%) translate(${view.x * w}px, ${view.y * h}px)` }}>
          <MaskCanvas ref={canvas} imageUrl={imageUrl} width={width} height={height} layers={layers} editable={editable} opacity={opacity}
            tool={painting ? (tool as 'brush' | 'eraser') : null} brush={brush} filter={`brightness(${view.brightness}) contrast(${view.contrast})`} />
          <svg viewBox={`0 0 ${width} ${height}`} aria-hidden>
            {[...lengths, ...(draft ? [draft] : [])].map((l, i) => (
              <g key={i} stroke="#ffe14d" fill="#ffe14d">
                <line {...l} strokeWidth={1.5 / k} />
                <circle cx={l.x1} cy={l.y1} r={3 / k} stroke="none" /><circle cx={l.x2} cy={l.y2} r={3 / k} stroke="none" />
                <text x={l.x2 + 8 / k} y={l.y2 - 6 / k} fontSize={13 / k} stroke="none">{lengthPx(l).toFixed(0)} px</text>
              </g>
            ))}
          </svg>
        </div>
      </div>
      <div className="v-tl">{title}</div>
      {info && <div className="v-tr">{info}</div>}
      <div className="v-bl">Zoom {view.zoom.toFixed(1)}× · Contraste {view.contrast.toFixed(2)} · Luminosité {view.brightness.toFixed(2)}</div>
      <div className="v-br">{width} × {height} px</div>
    </section>
  );
}

export function LengthList({ state }: { state: ViewerState }) {
  if (!state.lengths.length) return <p className="v-hint">Outil règle : tracer un trait sur l'image. La longueur est en pixels, car l'échelle réelle n'est pas connue.</p>;
  return (
    <ul className="v-list">{state.lengths.map((l, i) => (
      <li key={i}>Longueur {i + 1} <strong className="ms-auto">{lengthPx(l).toFixed(0)} px</strong>
        <button type="button" className="v-tool sm" title="Supprimer la mesure" aria-label={`Supprimer la mesure ${i + 1}`} onClick={() => state.setLengths(a => a.filter((_, j) => j !== i))}><IconTrash size={15} /></button></li>
    ))}</ul>
  );
}

export function Panel({ title, children }: { title: ReactNode; children: ReactNode }) {
  return <section className="v-panel"><h2>{title}</h2>{children}</section>;
}

export async function saveSnapshot(handle: MaskCanvasHandle | null, name: string) {
  const blob = await handle?.snapshot();
  if (!blob) return;
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = `${name}.png`; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// Les liens MinIO sont signés pour 5 minutes : on les réutilise pendant 4 minutes.
const thumbs = new Map<string, { at: number; url: Promise<string> }>();
function thumbUrl(examId: string) {
  let t = thumbs.get(examId);
  if (!t || Date.now() - t.at > 240_000) {
    t = { at: Date.now(), url: api<{ url: string }>(`/api/exams/${examId}/image-url`).then(r => r.url) };
    t.url.catch(() => thumbs.delete(examId));
    thumbs.set(examId, t);
  }
  return t.url;
}

/** Vignette d'une étude dans la colonne de gauche. */
export function Study({ to, examId, current, title, children }: { to: string; examId: string; current: boolean; title: string; children: ReactNode }) {
  const [url, setUrl] = useState('');
  useEffect(() => { let alive = true; thumbUrl(examId).then(u => alive && setUrl(u)).catch(() => undefined); return () => { alive = false; }; }, [examId]);
  return (
    <Link to={to} className={`v-study ${current ? 'on' : ''}`} aria-current={current ? 'page' : undefined}>
      <span className="v-thumb">{url && <img src={url} alt="" />}</span>
      <span><strong>{title}</strong>{children}</span>
    </Link>
  );
}
