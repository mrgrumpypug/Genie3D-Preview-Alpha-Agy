import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import type { RefObject } from 'react';
import { createPortal } from 'react-dom';
import { motion, usePresence } from 'framer-motion';
import { invoke, isTauri } from '@tauri-apps/api/core';
import { listen } from '@tauri-apps/api/event';
import { getCurrentWindow } from '@tauri-apps/api/window';
import { menuKeys, menuPanels, menuPanelStyle } from './ModelMenuPanels';
import { actionGate, panelWidths, rectOf, serialMenuStarts } from './modelMenuProtocol';
import type { MenuAction, MenuMessage, MenuPanel, MenuRect, MenuSnapshot } from './modelMenuProtocol';

type Anchor = { rect: MenuRect; caller: string; keyboard: boolean; focusToken?: string };
type Session = { id: string; native: boolean; caller: string; sequence: { current: number } };
const order: MenuPanel[] = ['model', 'instructions', 'view'];
const beginMenuSession = serialMenuStarts();

export function containedMenuPosition(panel: MenuPanel, anchor: MenuRect, width: number, height: number,
  viewport: { width: number; height: number }, placement: 'top' | 'bottom', alignRight: boolean) {
  let left = panel === 'model' ? (alignRight ? anchor.right - width : anchor.left) : anchor.right + 4;
  let top = panel === 'model' ? (placement === 'top' ? anchor.top - height - 8 : anchor.bottom + 8) : anchor.top;
  if (panel !== 'model' && left + width > viewport.width - 8) left = anchor.left - width - 4;
  if (panel === 'model' && (top < 8 || top + height > viewport.height - 8)) {
    const opposite = placement === 'top' ? anchor.bottom + 8 : anchor.top - height - 8;
    if (opposite >= 8 && opposite + height <= viewport.height - 8) top = opposite;
  }
  return { left: Math.max(8, Math.min(left, viewport.width - width - 8)),
    top: Math.max(8, Math.min(top, viewport.height - height - 8)) };
}

function HostedPanel({ panel, anchor, session, snapshot, forceNative, placement, alignRight, active, onMode, onPending, onFailure, onAction }: {
  panel: MenuPanel; anchor: Anchor; session: Session; snapshot: MenuSnapshot; forceNative: boolean;
  placement: 'top' | 'bottom'; alignRight: boolean;
  active: boolean;
  onFailure: (error: unknown) => void;
  onPending: (panel: MenuPanel, pending: boolean) => void;
  onMode: (panel: MenuPanel, native: boolean) => void; onAction: (action: MenuAction, caller: string) => void;
}) {
  const element = useRef<HTMLDivElement>(null);
  const [host, setHost] = useState<'pending' | 'contained' | 'native'>('pending');
  const [position, setPosition] = useState({ left: 0, top: 0 });
  const serialized = JSON.stringify(snapshot);
  const actionRef = useRef(onAction);
  const modeRef = useRef(onMode);
  const pendingRef = useRef(onPending);
  const failureRef = useRef(onFailure);
  const focusedAnchor = useRef<Anchor | null>(null);
  useLayoutEffect(() => { actionRef.current = onAction; modeRef.current = onMode; pendingRef.current = onPending; failureRef.current = onFailure; });
  const width = panelWidths[panel];
  // Measure the real shared content before choosing containment. No viewport
  // clamping is allowed to turn a required native escape into a false fit.
  useLayoutEffect(() => {
    let cancelled = false;
    pendingRef.current(panel, true);
    const height = (element.current?.scrollHeight ?? 44) + 2;
    const contained = () => {
      if (cancelled) return;
      setPosition(containedMenuPosition(panel, anchor.rect, width, height,
        { width: window.innerWidth, height: window.innerHeight }, placement, alignRight));
      setHost('contained'); modeRef.current(panel, false);
      if (anchor.keyboard && focusedAnchor.current !== anchor) { focusedAnchor.current = anchor; requestAnimationFrame(() => element.current?.querySelector<HTMLElement>('[role^="menuitem"]:not(:disabled)')?.focus()); }
    };
    if (!session.native) { contained(); pendingRef.current(panel, false); }
    else void invoke<boolean>('model_menu_present', {
      session: session.id, sequence: ++session.sequence.current, panel, anchor: anchor.rect, caller: anchor.caller, width, height,
      placement, alignRight, forceNative, keyboard: anchor.keyboard, focusRequest: anchor.focusToken, snapshot: JSON.parse(serialized),
    }).then(native => {
      if (cancelled) return;
      if (!native) contained();
      else { setHost('native'); modeRef.current(panel, true); }
    }).catch(error => { if (!cancelled) { console.error(`Model menu ${panel} native fallback:`, error); failureRef.current(error); } }).finally(() => { if (!cancelled) pendingRef.current(panel, false); });
    return () => { cancelled = true; pendingRef.current(panel, false); };
  }, [session, panel, anchor, width, serialized, forceNative, placement, alignRight]);
  const Panel = menuPanels[panel];
  return createPortal(<motion.div ref={element} role="menu" aria-label={panel === 'model' ? 'Model' : panel === 'view' ? 'View' : 'Instructions'}
    aria-hidden={!active || host !== 'contained'}
    data-model-submenu={panel} data-menu-session={session.id} data-native-measure={host === 'native' || undefined}
    className="popup-glass-surface omnibox-popup"
    initial={{ opacity: 0, y: panel === 'model' ? (placement === 'top' ? 6 : -6) : 0, scale: .98 }}
    animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: placement === 'top' ? 4 : -4, scale: .98 }} transition={{ duration: .16, ease: 'easeOut' }}
    onMouseEnter={() => actionRef.current({ type: 'enter', panel }, session.caller)}
    onMouseLeave={() => actionRef.current({ type: 'leave', panel }, session.caller)}
    onKeyDown={event => menuKeys(event, () => actionRef.current({ type: 'back', panel, keyboard: true }, session.caller))}
    style={{ ...menuPanelStyle, position: 'fixed', zIndex: 20000 + order.indexOf(panel), width,
      ...position, visibility: host === 'contained' ? 'visible' : 'hidden', pointerEvents: active && host === 'contained' ? 'auto' : 'none',
      maxWidth: host === 'contained' ? 'calc(100vw - 16px)' : undefined,
      maxHeight: host === 'contained' ? 'calc(100dvh - 16px)' : 'none' }}>
    <Panel snapshot={snapshot} onAction={action => actionRef.current(action, session.caller)} />
  </motion.div>, document.body);
}

export function ModelMenuCascade({ anchor, snapshot, placement, align, onClose, onAction }: {
  anchor: RefObject<HTMLDivElement | null>; snapshot: MenuSnapshot; placement: 'top' | 'bottom'; align?: 'left' | 'right';
  onClose: () => void; onAction: (action: MenuAction) => void;
}) {
  const [isPresent, safeToRemove] = usePresence();
  const [session, setSession] = useState<Session | null>(null);
  const [anchors, setAnchors] = useState<Partial<Record<MenuPanel, Anchor>>>({});
  const [native, setNative] = useState<Partial<Record<MenuPanel, boolean>>>({});
  const closeRef = useRef(onClose);
  const callbackRef = useRef(onAction);
  useLayoutEffect(() => { closeRef.current = onClose; callbackRef.current = onAction; });
  const dispatchRef = useRef<(action: MenuAction, caller: string) => void>(() => {});
  const terminalTaken = useRef(false);
  const pendingPanels = useRef(new Set<MenuPanel>());
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const cancelGrace = () => { clearTimeout(timer.current); timer.current = undefined; };
  useEffect(() => {
    if (isPresent) return;
    clearTimeout(timer.current);
    if (session?.native) void invoke('model_menu_end', { session: session.id }).catch(console.error);
    // Hidden measurement portals must never hold native resources/listeners
    // alive while AnimatePresence waits for an invisible exit animation.
    const exit = setTimeout(() => safeToRemove?.(), 160);
    return () => clearTimeout(exit);
  }, [isPresent, safeToRemove, session]);
  useEffect(() => {
    let disposed = false;
    const id = crypto.randomUUID();
    let unlisten: (() => void) | undefined;
    const gate = actionGate(id);
    const caller = isTauri() ? getCurrentWindow().label : 'browser';
    const start = async () => {
      let supported = false;
      if (isTauri()) {
        unlisten = await listen<MenuMessage>('model-menu:action', event => {
          if (gate(event.payload)) dispatchRef.current(event.payload.action, event.payload.caller);
        });
        if (disposed) { unlisten(); return; }
        // StrictMode and fast reopen may overlap async startup. Finish the
        // previous begin before starting a newer session for this document.
        supported = await beginMenuSession(() => disposed ? Promise.resolve(false) : invoke<boolean>('model_menu_begin', { session: id }));
      }
      if (disposed) { if (supported) await invoke('model_menu_end', { session: id }); unlisten?.(); return; }
      setSession({ id, native: supported, caller, sequence: { current: 0 } });
      if (anchor.current) setAnchors({ model: { rect: rectOf(anchor.current), caller, keyboard: document.activeElement === anchor.current.querySelector('button'), focusToken: id } });
    };
    void start().catch(error => {
      console.error('Model menu owner readiness:', error);
      if (!disposed) {
        setSession({ id, native: false, caller, sequence: { current: 0 } });
        if (anchor.current) setAnchors({ model: { rect: rectOf(anchor.current), caller, keyboard: false } });
      }
    });
    const outside = (event: MouseEvent) => {
      const target = event.target as Element;
      if (!anchor.current?.contains(target) && !target.closest?.('[data-model-submenu]')) closeRef.current();
    };
    const dismiss = () => closeRef.current();
    const visibility = () => { if (document.hidden) dismiss(); };
    const blur = () => { if (!isTauri()) dismiss(); };
    const keyboard = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && !(event.target as Element).closest?.('[data-model-submenu]')) {
        event.preventDefault(); event.stopPropagation();
        dispatchRef.current({ type: 'back', panel: 'model', keyboard: true }, caller);
      }
    };
    document.addEventListener('mousedown', outside);
    document.addEventListener('visibilitychange', visibility);
    window.addEventListener('blur', blur);
    window.addEventListener('keydown', keyboard);
    window.addEventListener('resize', dismiss);
    window.addEventListener('pagehide', dismiss);
    window.addEventListener('popstate', dismiss);
    window.addEventListener('hashchange', dismiss);
    return () => {
      disposed = true; clearTimeout(timer.current); unlisten?.();
      document.removeEventListener('mousedown', outside); document.removeEventListener('visibilitychange', visibility);
      window.removeEventListener('blur', blur); window.removeEventListener('resize', dismiss);
      window.removeEventListener('keydown', keyboard);
      window.removeEventListener('pagehide', dismiss); window.removeEventListener('popstate', dismiss); window.removeEventListener('hashchange', dismiss);
      if (isTauri()) void invoke('model_menu_end', { session: id }).catch(console.error);
    };
  }, [anchor]);

  const hideFrom = (panel: MenuPanel) => {
    if (session?.native) void invoke('model_menu_hide', { session: session.id, panel }).catch(console.error);
  };
  const focusTrigger = (panel: MenuPanel) => {
    const parent = panel === 'view' ? 'instructions' : 'model';
    if (native[parent] && session) void invoke('model_menu_focus', { session: session.id, panel: parent, trigger: panel }).catch(console.error);
    else requestAnimationFrame(() => document.querySelector<HTMLElement>(`[data-menu-session="${session?.id}"][data-model-submenu="${parent}"] [data-menu-trigger="${panel}"]`)?.focus());
  };
  const dispatch = (action: MenuAction, caller: string) => {
    if (!isPresent) return;
    if (action.type === 'enter') { cancelGrace(); return; }
    if (action.type === 'leave') { cancelGrace(); const expire = () => { if (pendingPanels.current.size) timer.current = setTimeout(expire, 350); else { hideFrom('instructions'); setAnchors(value => ({ model: value.model })); } }; timer.current = setTimeout(expire, 350); return; }
    cancelGrace();
    if (action.type === 'open' && action.anchor && action.panel !== 'model') {
      const next: Anchor = { rect: action.anchor, caller, keyboard: !!action.keyboard, focusToken: action.keyboard ? crypto.randomUUID() : undefined };
      setAnchors(value => {
        const old = value[action.panel];
        if (old && JSON.stringify(old) === JSON.stringify(next)) return value;
        return action.panel === 'instructions' ? { model: value.model, instructions: next } : { ...value, view: next };
      });
      return;
    }
    if (action.type === 'trim') { hideFrom('instructions'); setAnchors(value => ({ model: value.model })); return; }
    if (action.type === 'back') {
      const deepest = anchors.view ? 'view' : anchors.instructions ? 'instructions' : 'model';
      if (deepest === 'model') { if (session?.native) void invoke('model_menu_focus_owner', { session: session.id }).catch(console.error); closeRef.current(); anchor.current?.querySelector('button')?.focus(); }
      else { hideFrom(deepest); setAnchors(value => deepest === 'view' ? { model: value.model, instructions: value.instructions } : { model: value.model }); focusTrigger(deepest); }
      return;
    }
    // Rust uses a scoped back/model message for owner deactivation/geometry.
    if (action.type === 'model' && action.id === undefined) { closeRef.current(); return; }
    if (terminalTaken.current) return;
    terminalTaken.current = true;
    callbackRef.current(action);
  };
  useLayoutEffect(() => { dispatchRef.current = dispatch; });
  const currentSnapshot = { ...snapshot, instructionsOpen: !!anchors.instructions, viewOpen: !!anchors.view };
  return <>{session && order.map(panel => anchors[panel] && <HostedPanel key={panel} panel={panel} anchor={anchors[panel]!}
    active={isPresent}
    session={session} snapshot={currentSnapshot} placement={placement} alignRight={align === 'right' || (!align && placement === 'top')}
    forceNative={panel === 'view' ? !!native.instructions : panel === 'instructions' ? !!native.model : false}
    onFailure={error => {
      if (session.native) void invoke('model_menu_end', { session: session.id }).catch(console.error);
      if (/stale|closed|superseded/.test(String(error))) { closeRef.current(); return; }
      setSession({ ...session, native: false }); setNative({}); setAnchors(value => ({ model: value.model }));
    }}
    onPending={(kind, pending) => { if (pending) pendingPanels.current.add(kind); else pendingPanels.current.delete(kind); }}
    onMode={(kind, value) => setNative(previous => previous[kind] === value ? previous : { ...previous, [kind]: value })}
    onAction={(action, caller) => dispatchRef.current(action, caller)} />)}</>;
}
