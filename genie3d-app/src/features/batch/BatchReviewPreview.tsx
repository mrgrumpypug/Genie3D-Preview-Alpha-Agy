import { useEffect, useRef, useState } from 'react';
import { createReviewPreview } from '../../components/multiImageSubjectSelection';

// Thumbnails never decode an entire dataset together. At most two transient
// source bitmaps exist here; createReviewPreview closes each before returning.
const pending: (() => Promise<void>)[] = [];
let active = 0;
function drain() {
  while (active < 2 && pending.length) {
    active++;
    void pending.shift()!().finally(() => { active--; drain(); });
  }
}
export function BatchReviewThumbnail({ file, label }: { file: File; label: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const [url, setUrl] = useState('');
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let disposed = false, started = false, ownedUrl = '';
    setUrl(''); setFailed(false);
    const start = () => {
      if (started || disposed) return;
      started = true;
      pending.push(async () => {
        if (disposed) return;
        try {
          const { url: value } = await createReviewPreview(file, true, 240);
          if (disposed) URL.revokeObjectURL(value);
          else { ownedUrl = value; setUrl(value); }
        } catch { if (!disposed) setFailed(true); }
      });
      drain();
    };
    const observer = typeof IntersectionObserver === 'undefined' ? null : new IntersectionObserver(entries => {
      if (entries.some(entry => entry.isIntersecting)) { start(); observer?.disconnect(); }
    }, { rootMargin: '80px' });
    if (observer && ref.current) observer.observe(ref.current); else start();
    return () => { disposed = true; observer?.disconnect(); if (ownedUrl) URL.revokeObjectURL(ownedUrl); };
  }, [file]);
  return <span ref={ref} className="br-thumb-art">{url ? <img src={url} alt={label} /> : <span aria-label={failed ? 'Preview unavailable' : 'Preparing preview'}>{failed ? '◇' : '…'}</span>}</span>;
}

export function BatchReviewPreview({ file, url, label, waiting = false, subject = false }: { file?: File; url?: string; label: string; waiting?: boolean; subject?: boolean }) {
  const [owned, setOwned] = useState('');
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [failed, setFailed] = useState(false);
  const drag = useRef<{ x: number; y: number; originX: number; originY: number } | null>(null);
  useEffect(() => {
    setZoom(1); setPan({ x: 0, y: 0 }); setFailed(false);
    if (!file) { setOwned(''); return; }
    const value = URL.createObjectURL(file); setOwned(value);
    return () => URL.revokeObjectURL(value);
  }, [file, url]);
  const source = file ? owned : url;
  return <div className="br-preview-shell">
    <div className="br-zoom" role="group" aria-label="Preview zoom">
      <button type="button" aria-label="Zoom out" onClick={() => setZoom(value => Math.max(.25, value - .25))}>−</button>
      <span>{Math.round(zoom * 100)}%</span>
      <button type="button" aria-label="Zoom in" onClick={() => setZoom(value => Math.min(4, value + .25))}>+</button>
      <button type="button" onClick={() => { setZoom(1); setPan({ x: 0, y: 0 }); }}>Fit</button>
      <span className="br-inspect-note">Pan & inspect · {file && !subject ? 'original input' : 'selected subject'}</span>
    </div>
    <div className="br-preview" onPointerDown={event => {
      if (event.button !== 0 || !source) return;
      event.currentTarget.setPointerCapture(event.pointerId);
      drag.current = { x: event.clientX, y: event.clientY, originX: pan.x, originY: pan.y };
    }} onPointerMove={event => {
      if (!drag.current) return;
      setPan({ x: drag.current.originX + event.clientX - drag.current.x, y: drag.current.originY + event.clientY - drag.current.y });
    }} onPointerUp={() => { drag.current = null; }} onPointerCancel={() => { drag.current = null; }}>
      {source && !failed ? <img draggable={false} src={source} alt={label} onError={() => setFailed(true)} style={{ transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})` }} /> : <div className="br-preview-message">{failed && !waiting ? 'Preview unavailable. The item remains in your collection.' : 'Item previews appear here as processing runs.'}</div>}
    </div>
  </div>;
}
