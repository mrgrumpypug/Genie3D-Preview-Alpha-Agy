import { ExpandViewIcon } from '../icons/ToolIcons';
import { createPortal } from 'react-dom';
import React, { useState, useRef, useEffect, useMemo, useCallback, useId } from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import {
  useProjectLibraryStore,
  type ProjectItem,
} from '../../store/useProjectLibraryStore';
import { useProjectStore } from '../../store/useProjectStore';
import { useMediaLibraryStore, type MediaItem } from '../../store/useMediaLibraryStore';
import { createMediaSelectionGesture } from '../mediaSelectionGesture';
import type { SelectionBox } from '../mediaSelectionGesture';
import { MEDIA_LIBRARY_DRAG_TYPE, mediaDragIds, nextMediaSelection } from '../mediaLibraryInteractions';

function SidebarFolderContent({ id, open, children }: {
  id: string;
  open: boolean;
  children: React.ReactNode;
}) {
  const reducedMotion = useReducedMotion();
  return (
    <motion.div
      id={id}
      initial={false}
      animate={{ height: open ? 'auto' : 0, opacity: open ? 1 : 0 }}
      transition={{ duration: reducedMotion ? 0 : 0.18, ease: 'easeInOut' }}
      style={{ overflow: 'hidden', flexShrink: 0 }}
      inert={!open}
      aria-hidden={!open}
    >
      <div className="sidebar-submenu">{children}</div>
    </motion.div>
  );
}

export function ProjectNameTicker({ name, className = '' }: { name: string; className?: string }) {
  const containerRef = useRef<HTMLSpanElement>(null);
  const textRef = useRef<HTMLSpanElement>(null);
  const [overflow, setOverflow] = useState(0);

  const measure = useCallback(() => {
    if (!containerRef.current || !textRef.current) return;
    const cWidth = containerRef.current.clientWidth;
    const sWidth = textRef.current.scrollWidth;
    const diff = sWidth - cWidth;
    setOverflow(diff > 2 ? diff + 8 : 0);
  }, []);

  useEffect(() => {
    measure();
    let ro: ResizeObserver | null = null;
    if (typeof ResizeObserver !== 'undefined' && containerRef.current) {
      ro = new ResizeObserver(measure);
      ro.observe(containerRef.current);
    }
    return () => ro?.disconnect();
  }, [name, measure]);

  const isOverflowing = overflow > 0;
  const duration = Math.max(3.8, Math.min(8.5, (overflow / 28) + 2.6));

  return (
    <span
      ref={containerRef}
      onMouseEnter={measure}
      className={`project-list-name ${isOverflowing ? 'is-overflowing' : ''} ${className}`}
      style={isOverflowing ? ({
        '--ticker-distance': `${overflow}px`,
        '--ticker-duration': `${duration.toFixed(2)}s`,
      } as React.CSSProperties) : undefined}
    >
      <span ref={textRef} className="project-name-ticker-text">
        {name}
      </span>
    </span>
  );
}

function FolderSubject({ project }: { project: ProjectItem }) {
  const [failed, setFailed] = useState(false);
  const src = `http://127.0.0.1:8765/project/library/thumbnail?path=${encodeURIComponent(project.path)}&revision=${project.modifiedAt}`;
  useEffect(() => setFailed(false), [src]);
  return failed ? <div className="folder-empty-placeholder" aria-label="No saved subject preview">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.4">
      <polygon points="12 2 2 7 12 12 22 7 12 2" /><polyline points="2 17 12 22 22 17" /><polyline points="2 12 12 17 22 12" />
    </svg>
  </div> : <img src={src} alt={project.name} className="folder-thumbnail-img" loading="lazy" decoding="async" draggable={false} onError={() => setFailed(true)} />;
}

export interface ProjectHubContentProps {
  /** True when rendering inside the on-hover sneak peek overlay */
  isPreview?: boolean;
  /** Callback when user clicks 'New project' */
  onStartNew?: () => void;
  /** Callback when user selects a project */
  onSelectProject?: (name: string) => void;
}

export const ProjectHubContent: React.FC<ProjectHubContentProps> = ({
  isPreview = false,
  onStartNew,
  onSelectProject,
}) => {
  const {
    projects,
    trashItems,
    trashCount,
    viewMode,
    sortOption,
    searchQuery,
    setViewMode,
    setSortOption,
    setSearchQuery,
    refresh, renameProject, deleteProject, restoreTrash, emptyTrash, error: libraryError,
  } = useProjectLibraryStore();

  const activeProjectName = useProjectStore((s) => s.projectName);
  const activePath = useProjectStore((s) => s.projectFilePath);
  const projectFolder = useProjectStore((s) => s.projectPath);
  const meshVersionsCount = useProjectStore((s) => s.meshVersionsCount);
  const recoveredSession = useProjectStore((s) => s.recoveredSession);
  const checkAutosaveRecovery = useProjectStore((s) => s.checkAutosaveRecovery);
  const restoreAutosavedSession = useProjectStore((s) => s.restoreAutosavedSession);
  const discardAutosavedSession = useProjectStore((s) => s.discardAutosavedSession);
  const [isSortMenuOpen, setIsSortMenuOpen] = useState(false);
  const sortMenuRef = useRef<HTMLDivElement>(null);
  const sortBtnRef = useRef<HTMLButtonElement>(null);
  const [menu, setMenu] = useState<string | null>(null);
  const [menuPosition, setMenuPosition] = useState({ top: 0, left: 0 });
  const [mediaViewMode, setMediaViewMode] = useState<'list' | 'grid'>('list');
  const [mediaExpanded, setMediaExpanded] = useState(false);
  const mediaDialogRef = useRef<HTMLDivElement>(null);
  const expandMediaButtonRef = useRef<HTMLButtonElement>(null);
  const [mediaMenu, setMediaMenu] = useState<string | null>(null);
  const [mediaMenuPosition, setMediaMenuPosition] = useState({ top: 0, left: 0 });
  const [action, setAction] = useState<{ kind: 'rename' | 'delete'; project: ProjectItem } | null>(null);
  const [name, setName] = useState('');
  const [busy, setBusy] = useState(false);
  const [expandedSection, setExpandedSection] = useState<'media' | 'trash' | null>(null);
  const showMediaLibrary = expandedSection === 'media';
  const showRecentlyDeleted = expandedSection === 'trash';
  const toggleSection = (section: NonNullable<typeof expandedSection>) => {
    setExpandedSection(current => current === section ? null : section);
  };
  const submenuId = useId();
  const mediaFileInputRef = useRef<HTMLInputElement>(null);
  const mediaSelectionAnchorRef = useRef<string | null>(null);

  const {
    items: mediaItems,
    selectedIds: mediaSelectedIds,
    selectionResetVersion: mediaSelectionResetVersion,
    refresh: refreshMedia,
    setSelection: setMediaSelection,
    clearSelection: clearMediaSelection,
    deleteItem: deleteMediaItem,
    loadSelectedIntoOmnibox,
    loadItemIntoOmnibox,
    importFiles: importMediaFiles,
  } = useMediaLibraryStore();

  useEffect(() => { void refreshMedia(); }, [refreshMedia]);

  const handleMediaSelection = (
    itemId: string,
    event: Pick<React.MouseEvent | React.KeyboardEvent, 'ctrlKey' | 'metaKey' | 'shiftKey'>,
  ) => {
    const result = nextMediaSelection(
      mediaItems.map(item => item.id),
      mediaSelectedIds,
      itemId,
      mediaSelectionAnchorRef.current,
      { toggle: event.ctrlKey || event.metaKey, range: event.shiftKey },
    );
    mediaSelectionAnchorRef.current = result.anchorId;
    setMediaSelection(result.selectedIds);
  };

  const mediaScrollRef = useRef<HTMLDivElement>(null);
  const hubSelectionRef = useRef<HTMLDivElement>(null);
  const [canScrollMediaDown, setCanScrollMediaDown] = useState(false);
  const [canScrollMediaUp, setCanScrollMediaUp] = useState(false);

  const updateMediaScrollState = useCallback(() => {
    const el = mediaScrollRef.current;
    if (!el) return;
    const hasOverflow = el.scrollHeight > el.clientHeight + 1;
    const canDown = hasOverflow && el.scrollTop + el.clientHeight < el.scrollHeight - 4;
    const canUp = hasOverflow && el.scrollTop > 4;
    setCanScrollMediaDown(prev => prev !== canDown ? canDown : prev);
    setCanScrollMediaUp(prev => prev !== canUp ? canUp : prev);
  }, []);

  useEffect(() => {
    updateMediaScrollState();
    const el = mediaScrollRef.current;
    if (!el || typeof ResizeObserver === 'undefined') return;
    const observer = new ResizeObserver(() => updateMediaScrollState());
    observer.observe(el);
    return () => observer.disconnect();
  }, [updateMediaScrollState, mediaItems.length, mediaViewMode, showMediaLibrary, mediaExpanded]);

  const mediaFadeClass = canScrollMediaUp && canScrollMediaDown
    ? 'has-fade-both'
    : canScrollMediaDown
      ? 'has-fade-bottom'
      : canScrollMediaUp
        ? 'has-fade-top'
        : '';

  const suppressMediaClickRef = useRef(false);
  const [marquee, setMarquee] = useState<SelectionBox | null>(null);
  const mediaGesture = useMemo(() => createMediaSelectionGesture({
    getSurface: () => mediaExpanded ? mediaDialogRef.current : hubSelectionRef.current,
    getScrollSurface: () => mediaScrollRef.current,
    getSelectedIds: () => useMediaLibraryStore.getState().selectedIds,
    setSelection: setMediaSelection,
    setBox: setMarquee,
    setAnchor: id => { mediaSelectionAnchorRef.current = id; },
  }), [setMediaSelection, mediaExpanded]);
  useEffect(() => () => mediaGesture.dispose(), [mediaGesture, mediaExpanded, mediaViewMode, showMediaLibrary]);
  useEffect(() => {
    mediaGesture.cancel();
    suppressMediaClickRef.current = false;
  }, [mediaGesture, mediaSelectionResetVersion]);

  useEffect(() => {
    if (!mediaExpanded) return;
    const previous = document.activeElement as HTMLElement | null;
    const dialog = mediaDialogRef.current;
    dialog?.focus();
    const keydown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') { setMediaExpanded(false); return; }
      if (event.key !== 'Tab' || !dialog) return;
      const focusable = [...dialog.querySelectorAll<HTMLElement>('button, [tabindex="0"]')];
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && (document.activeElement === first || document.activeElement === dialog)) {
        event.preventDefault(); last?.focus();
      } else if (!event.shiftKey && (document.activeElement === last || document.activeElement === dialog)) {
        event.preventDefault(); first?.focus();
      }
    };
    window.addEventListener('keydown', keydown);
    return () => { window.removeEventListener('keydown', keydown); (expandMediaButtonRef.current ?? previous)?.focus(); };
  }, [mediaExpanded]);

  const [toast, setToast] = useState<{ message: string; actionLabel?: string; onAction?: () => void } | null>(null);
  const toastTimerRef = useRef<number | null>(null);

  const showToast = (message: string, actionLabel?: string, onAction?: () => void) => {
    if (toastTimerRef.current) window.clearTimeout(toastTimerRef.current);
    setToast({ message, actionLabel, onAction });
    toastTimerRef.current = window.setTimeout(() => setToast(null), 3800);
  };

  useEffect(() => { void refresh(projectFolder); }, [projectFolder, refresh]);
  useEffect(() => { void checkAutosaveRecovery(); }, [checkAutosaveRecovery]);
  useEffect(() => {
    const onFocus = () => { void refresh(projectFolder); };
    window.addEventListener('focus', onFocus);
    return () => window.removeEventListener('focus', onFocus);
  }, [projectFolder, refresh]);
  useEffect(() => {
    const close = (event: PointerEvent) => {
      if (!(event.target as Element).closest('.project-actions, .project-options')) {
        setMenu(null);
        setMediaMenu(null);
      }
    };
    const escape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setMenu(null);
        setMediaMenu(null);
        if (!busy) setAction(null);
      }
    };
    window.addEventListener('pointerdown', close);
    window.addEventListener('keydown', escape);
    return () => {
      window.removeEventListener('pointerdown', close);
      window.removeEventListener('keydown', escape);
    };
  }, [busy]);
  const applyAction = async () => {
    if (!action || busy) return;
    setBusy(true);
    try {
      const current = useProjectStore.getState();
      if (current.isSaving) throw new Error('Wait for the project to finish saving.');
      if (action.kind === 'rename') {
        const updated = await renameProject(action.project, name);
        if (current.projectFilePath.toLowerCase() === action.project.path.toLowerCase()) {
          useProjectStore.setState({ projectFilePath: updated.path });
          current.setProjectName(updated.name);
        }
      } else {
        const deletedProject = action.project;
        const trashPath = await deleteProject(deletedProject);
        if (current.projectFilePath.toLowerCase() === deletedProject.path.toLowerCase()) window.dispatchEvent(new Event('genie:project-deleted'));
        showToast(`Moved "${deletedProject.name}" to Recently Deleted`, 'Undo', async () => {
          try {
            const restored = await restoreTrash({
              id: trashPath.toLowerCase(),
              path: trashPath,
              name: deletedProject.name,
              rawName: deletedProject.name,
              deletedAt: Date.now(),
              size: 0,
            });
            showToast(`Restored "${restored.name}"`);
          } catch {
            showToast('Failed to restore project');
          }
        });
      }
      setAction(null);
    } catch (error) { showToast(error instanceof Error ? error.message : String(error)); }
    finally { setBusy(false); }
  };
  const actions = (project: ProjectItem, isGrid = false) => <div className={`project-actions ${isGrid ? 'is-grid-actions' : ''} ${menu === project.id ? 'is-open' : ''}`} onClick={event => event.stopPropagation()} onKeyDown={event => event.stopPropagation()}>
    <button type="button" className={`project-more ${isGrid ? 'is-kebab' : ''}`} aria-label={`Options for ${project.name}`} aria-expanded={menu === project.id}
      onClick={event => {
        const rect = event.currentTarget.getBoundingClientRect();
        setMenuPosition({ top: Math.min(rect.bottom + 3, window.innerHeight - 95), left: Math.max(8, rect.right - 166) });
        setMenu(menu === project.id ? null : project.id);
      }}>
      {isGrid ? (
        <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor">
          <circle cx="12" cy="5" r="2.2" />
          <circle cx="12" cy="12" r="2.2" />
          <circle cx="12" cy="19" r="2.2" />
        </svg>
      ) : (
        '⋯'
      )}
    </button>
    {menu === project.id && createPortal(<div className="project-options" role="menu" style={{ position: 'fixed', ...menuPosition, right: 'auto', zIndex: 12000 }}>
      {(['rename', 'delete'] as const).map(kind => <button type="button" role="menuitem" key={kind} onClick={() => {
        setMenu(null); setName(project.name); setAction({ kind, project });
      }}>{kind === 'rename' ? 'Rename project' : 'Delete project'}</button>)}
    </div>, document.body)}
  </div>;

  const mediaActions = (item: MediaItem, isGrid = false) => (
    <div
      className={`project-actions ${isGrid ? 'is-grid-actions' : ''} ${mediaMenu === item.id ? 'is-open' : ''}`}
      onClick={(event) => event.stopPropagation()}
      onMouseDown={(event) => event.stopPropagation()}
      onKeyDown={(event) => event.stopPropagation()}
    >
      <button
        type="button"
        className={`project-more ${isGrid ? 'is-kebab' : ''}`}
        aria-label={`Options for ${item.name}`}
        aria-expanded={mediaMenu === item.id}
        onMouseDown={(event) => event.stopPropagation()}
        onClick={(event) => {
          const rect = event.currentTarget.getBoundingClientRect();
          setMediaMenuPosition({
            top: Math.min(rect.bottom + 3, window.innerHeight - 95),
            left: Math.max(8, rect.right - 166),
          });
          setMediaMenu(mediaMenu === item.id ? null : item.id);
        }}
      >
        {isGrid ? (
          <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor">
            <circle cx="12" cy="5" r="2.2" />
            <circle cx="12" cy="12" r="2.2" />
            <circle cx="12" cy="19" r="2.2" />
          </svg>
        ) : (
          '⋯'
        )}
      </button>
      {mediaMenu === item.id && createPortal(
        <div className="project-options" role="menu" style={{ position: 'fixed', ...mediaMenuPosition, right: 'auto', zIndex: 12000 }}>
          <button
            type="button"
            role="menuitem"
            onClick={() => {
              setMediaMenu(null);
              void loadItemIntoOmnibox(item)
                .then(() => showToast(`Loaded "${item.name}" into Omnibox`))
                .catch((error) => showToast(error instanceof Error ? error.message : String(error)));
            }}
          >
            Stage in Omnibox
          </button>
          <button
            type="button"
            role="menuitem"
            style={{ color: '#F87171' }}
            onClick={() => {
              setMediaMenu(null);
              void deleteMediaItem(item.name)
                .then(() => showToast(`Removed "${item.name}" from library`))
                .catch(error => showToast(error instanceof Error ? error.message : String(error)));
            }}
          >
            Delete from library
          </button>
        </div>,
        document.body
      )}
    </div>
  );

  useEffect(() => {
    if (!libraryError) return;
    const retry = window.setInterval(() => { void refresh(projectFolder); }, 5000);
    return () => window.clearInterval(retry);
  }, [libraryError, projectFolder, refresh]);

  // Close sort menu on click outside
  useEffect(() => {
    if (!isSortMenuOpen) return;
    const handleClickOutside = (e: MouseEvent) => {
      const target = e.target as Node;
      if (
        sortMenuRef.current &&
        !sortMenuRef.current.contains(target) &&
        sortBtnRef.current &&
        !sortBtnRef.current.contains(target)
      ) {
        setIsSortMenuOpen(false);
      }
    };
    window.addEventListener('mousedown', handleClickOutside);
    return () => window.removeEventListener('mousedown', handleClickOutside);
  }, [isSortMenuOpen]);

  // Filter and sort projects
  const displayedProjects = useMemo(() => {
    let result = [...projects];

    // Filter by search query
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase().trim();
      result = result.filter((p) => p.name.toLowerCase().includes(query));
    }

    // Sort
    switch (sortOption) {
      case 'name-asc':
        result.sort((a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: 'base' }));
        break;
      case 'name-desc':
        result.sort((a, b) => b.name.localeCompare(a.name, undefined, { sensitivity: 'base' }));
        break;
      case 'oldest':
        result.sort((a, b) => a.modifiedAt - b.modifiedAt);
        break;
      case 'recent':
      default:
        result.sort((a, b) => b.modifiedAt - a.modifiedAt);
        break;
    }

    return result;
  }, [projects, searchQuery, sortOption]);

  const handleNewProjectClick = () => {
    if (onStartNew) {
      onStartNew();
      return;
    }
    const project = useProjectStore.getState();
    const doNew = () => {
      project.clearProjectSession();
    };
    if (project.isDirty) {
      project.openCloseGuard('Start a new project?', doNew);
    } else {
      doNew();
    }
  };

  const handleProjectClick = (project: ProjectItem) => {
    if (activePath.toLowerCase() === project.path.toLowerCase()) return;
    window.dispatchEvent(new CustomEvent('genie:open-saved-project', { detail: project.path }));
    onSelectProject?.(project.name);
  };

  const formatCleanName = (name: string) => {
    return name.replace(/_/g, ' ');
  };

  const mediaPanel = <>
          <div className={`media-toolbar ${mediaSelectedIds.length ? 'has-selection' : ''}`}>
          <div className="sidebar-submenu-toolbar">
            <input ref={mediaFileInputRef} type="file" multiple accept=".png,.jpg,.jpeg,.webp" hidden
              onChange={async (event) => {
                const files = Array.from(event.target.files ?? []);
                event.target.value = '';
                if (!files.length) return;
                try {
                  await importMediaFiles(files);
                  showToast(`Imported ${files.length} images to library`);
                } catch (error) { showToast(error instanceof Error ? error.message : String(error)); }
              }} />
            <button type="button" onClick={() => mediaFileInputRef.current?.click()}>+ Import images</button>

            <div className="projects-view-controls">
              <button
                type="button"
                onClick={() => setMediaViewMode('list')}
                className={`view-control-btn ${mediaViewMode === 'list' ? 'is-active' : ''}`}
                title="List view"
                data-tooltip="List view"
                aria-label="List view"
              >
                <svg
                  width="13"
                  height="13"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <line x1="4" y1="6" x2="20" y2="6" />
                  <line x1="4" y1="12" x2="20" y2="12" />
                  <line x1="4" y1="18" x2="20" y2="18" />
                </svg>
              </button>
              <button
                type="button"
                onClick={() => setMediaViewMode('grid')}
                className={`view-control-btn ${mediaViewMode === 'grid' ? 'is-active' : ''}`}
                title="Grid view"
                data-tooltip="Grid view"
                aria-label="Grid view"
              >
                <svg
                  width="13"
                  height="13"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <rect x="3" y="3" width="7" height="7" rx="1.5" />
                  <rect x="14" y="3" width="7" height="7" rx="1.5" />
                  <rect x="3" y="14" width="7" height="7" rx="1.5" />
                  <rect x="14" y="14" width="7" height="7" rx="1.5" />
                </svg>
              </button>
              <button ref={expandMediaButtonRef} type="button" className="view-control-btn" title={mediaExpanded ? 'Close expanded library' : 'Expand media library'} aria-label={mediaExpanded ? 'Close expanded library' : 'Expand media library'} onClick={() => setMediaExpanded(value => !value)}><ExpandViewIcon size={14} /></button>
            </div>
          </div>
            <div className="media-selection-slot">
            {mediaSelectedIds.length > 0 && (
              <div className="sidebar-media-selection"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  padding: '4px 4px 4px 12px',
                  background: 'rgba(59, 130, 246, 0.12)',
                  border: '1px solid rgba(59, 130, 246, 0.28)',
                  borderRadius: 9999,
                  marginBottom: 6,
                  flexShrink: 0,
                  boxSizing: 'border-box',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, minWidth: 0 }}>
                  <span style={{ fontSize: 11, fontWeight: 600, color: '#93C5FD', whiteSpace: 'nowrap' }}>
                    {mediaSelectedIds.length} selected
                  </span>
                  <span style={{ color: 'rgba(148, 163, 184, 0.4)', fontSize: 10, userSelect: 'none' }}>•</span>
                  <button
                    type="button"
                    onClick={() => { mediaGesture.cancel(); clearMediaSelection(); }}
                    style={{
                      background: 'none',
                      border: 'none',
                      color: '#94A3B8',
                      fontSize: 11,
                      cursor: 'pointer',
                      padding: '2px 4px',
                      lineHeight: 1,
                      transition: 'color 0.12s ease',
                    }}
                    onMouseEnter={(e) => (e.currentTarget.style.color = '#F1F5F9')}
                    onMouseLeave={(e) => (e.currentTarget.style.color = '#94A3B8')}
                  >
                    Clear
                  </button>
                </div>
                <button
                  type="button"
                  title="Stage in Omnibox"
                  aria-label="Stage in Omnibox"
                  onClick={() => {
                    void loadSelectedIntoOmnibox()
                      .then(count => { setMediaExpanded(false); showToast(`Loaded ${count} photo${count === 1 ? '' : 's'} into Omnibox`); })
                      .catch(error => showToast(error instanceof Error ? error.message : String(error)));
                  }}
                  style={{
                    width: 24,
                    height: 24,
                    borderRadius: '50%',
                    background: '#2563EB',
                    border: 'none',
                    color: '#FFFFFF',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    flexShrink: 0,
                    padding: 0,
                    boxShadow: '0 2px 6px rgba(37, 99, 235, 0.35)',
                    transition: 'all 0.15s ease',
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.background = '#1D4ED8';
                    e.currentTarget.style.transform = 'scale(1.08)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.background = '#2563EB';
                    e.currentTarget.style.transform = 'scale(1)';
                  }}
                >
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <line x1="5" y1="12" x2="19" y2="12" />
                    <polyline points="12 5 19 12 12 19" />
                  </svg>
                </button>
              </div>
            )}
            </div>
            </div>
            <div
              ref={mediaScrollRef}
              className={`sidebar-submenu-scroll-area media-selection-surface ${mediaSelectedIds.length ? 'has-media-selection' : ''} ${mediaFadeClass}`.trim()}
              onScroll={updateMediaScrollState}
            >
              {mediaItems.length === 0 ? (
                <div className="drawer-empty-search" style={{ lineHeight: 1.5 }}>
                  Media library is empty<br />
                  <span style={{ fontSize: 11, color: '#64748B' }}>
                    Sent phone photos and imported files stay here automatically.
                  </span>
                </div>
              ) : mediaViewMode === 'list' ? (
              <div
                role="listbox"
                aria-label="Library images"
                aria-multiselectable="true"
                className="project-list-container"
              >
                {mediaItems.map((item) => {
                  const isSelected = mediaSelectedIds.includes(item.id);
                  return (
                    <div
                      key={item.id}
                      className={`project-list-row sidebar-media-row sidebar-media-item ${isSelected ? 'is-active' : ''}`}
                      role="option"
                      aria-selected={isSelected}
                      tabIndex={0}
                      draggable={isSelected}
                      data-media-id={item.id}
                      data-allow-drag="true"
                      onClick={(event) => {
                        if (suppressMediaClickRef.current) {
                          suppressMediaClickRef.current = false;
                          return;
                        }
                        handleMediaSelection(item.id, event);
                      }}
                      onDragStart={(event) => {
                        if (mediaGesture.isSelecting()) { event.preventDefault(); event.stopPropagation(); return; }
                        suppressMediaClickRef.current = true;
                        const orderedIds = mediaItems.map(mediaItem => mediaItem.id);
                        const ids = mediaDragIds(orderedIds, mediaSelectedIds, item.id);
                        event.dataTransfer.effectAllowed = 'copy';
                        event.dataTransfer.setData(MEDIA_LIBRARY_DRAG_TYPE, JSON.stringify(ids));
                        event.dataTransfer.setData('text/plain', ids.length === 1 ? item.name : `${ids.length} Genie 3D images`);
                      }}
                      onDragEnd={() => { suppressMediaClickRef.current = false; }}
                      onKeyDown={(event) => {
                        if (event.key === 'Enter' || event.key === ' ') {
                          event.preventDefault();
                          handleMediaSelection(item.id, event);
                        }
                      }}
                      onDoubleClick={(e) => {
                        e.stopPropagation();
                        void loadItemIntoOmnibox(item)
                          .then(() => showToast(`Loaded "${item.name}" into Omnibox`))
                          .catch(error => showToast(error instanceof Error ? error.message : String(error)));
                      }}
                      title={item.name}
                    >
                      <span role="checkbox" tabIndex={0} aria-checked={isSelected} aria-label={`Select ${item.name}`} className={`media-check ${isSelected ? 'is-checked' : ''}`}
                        draggable={false}
                        onDragStart={event => { event.preventDefault(); event.stopPropagation(); }}
                        onClick={event => { event.stopPropagation(); handleMediaSelection(item.id, { ctrlKey: true, metaKey: false, shiftKey: false }); }}
                        onDoubleClick={event => event.stopPropagation()}
                        onKeyDown={event => { event.stopPropagation(); if (event.key === ' ' || event.key === 'Enter') { event.preventDefault(); handleMediaSelection(item.id, { ctrlKey: true, metaKey: false, shiftKey: false }); } }}>
                        {isSelected && <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3"><path d="m5 12 4 4L19 6" /></svg>}
                      </span>
                      <div className="sidebar-media-thumbnail">
                        <img
                          src={item.url}
                          alt={item.name}
                          crossOrigin="anonymous"
                          loading="lazy"
                          draggable={false}
                        />
                      </div>

                      <div className="sidebar-media-info">
                        <span className="sidebar-media-name">{item.name}</span>
                        <span className="sidebar-media-meta">
                          {(item.size / 1024).toFixed(0)} KB
                        </span>
                      </div>

                      {mediaActions(item, false)}
                    </div>
                  );
                })}
              </div>
            ) : (
              <div
                role="listbox"
                aria-label="Library images"
                aria-multiselectable="true"
                className="sidebar-media-grid"
              >
                {mediaItems.map((item) => {
                  const isSelected = mediaSelectedIds.includes(item.id);
                  return (
                    <div
                      key={item.id}
                      className={`sidebar-media-grid-tile sidebar-media-item ${isSelected ? 'is-active' : ''}`}
                      role="option"
                      aria-selected={isSelected}
                      tabIndex={0}
                      draggable={isSelected}
                      data-media-id={item.id}
                      data-allow-drag="true"
                      onClick={(event) => {
                        if (suppressMediaClickRef.current) {
                          suppressMediaClickRef.current = false;
                          return;
                        }
                        handleMediaSelection(item.id, event);
                      }}
                      onDragStart={(event) => {
                        if (mediaGesture.isSelecting()) { event.preventDefault(); event.stopPropagation(); return; }
                        suppressMediaClickRef.current = true;
                        const orderedIds = mediaItems.map(mediaItem => mediaItem.id);
                        const ids = mediaDragIds(orderedIds, mediaSelectedIds, item.id);
                        event.dataTransfer.effectAllowed = 'copy';
                        event.dataTransfer.setData(MEDIA_LIBRARY_DRAG_TYPE, JSON.stringify(ids));
                        event.dataTransfer.setData('text/plain', ids.length === 1 ? item.name : `${ids.length} Genie 3D images`);
                      }}
                      onDragEnd={() => { suppressMediaClickRef.current = false; }}
                      onKeyDown={(event) => {
                        if (event.key === 'Enter' || event.key === ' ') {
                          event.preventDefault();
                          handleMediaSelection(item.id, event);
                        }
                      }}
                      onDoubleClick={(e) => {
                        e.stopPropagation();
                        void loadItemIntoOmnibox(item)
                          .then(() => showToast(`Loaded "${item.name}" into Omnibox`))
                          .catch(error => showToast(error instanceof Error ? error.message : String(error)));
                      }}
                      title={item.name}
                    >
                      <span role="checkbox" tabIndex={0} aria-checked={isSelected} aria-label={`Select ${item.name}`} className={`media-check ${isSelected ? 'is-checked' : ''}`}
                        draggable={false}
                        onDragStart={event => { event.preventDefault(); event.stopPropagation(); }}
                        onClick={event => { event.stopPropagation(); handleMediaSelection(item.id, { ctrlKey: true, metaKey: false, shiftKey: false }); }}
                        onDoubleClick={event => event.stopPropagation()}
                        onKeyDown={event => { event.stopPropagation(); if (event.key === ' ' || event.key === 'Enter') { event.preventDefault(); handleMediaSelection(item.id, { ctrlKey: true, metaKey: false, shiftKey: false }); } }}>
                        {isSelected && <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3"><path d="m5 12 4 4L19 6" /></svg>}
                      </span>
                      {mediaActions(item, true)}
                      <div className="sidebar-media-grid-thumb">
                        <img
                          src={item.url}
                          alt={item.name}
                          crossOrigin="anonymous"
                          loading="lazy"
                          draggable={false}
                        />
                      </div>
                      <div className="sidebar-media-grid-title">{item.name}</div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

  </>;

  return (
    <div
      ref={hubSelectionRef}
      className={`project-hub-content ${showMediaLibrary ? 'has-media-library' : ''} ${isPreview ? 'is-preview' : ''}`}
      onPointerDown={event => { if (showMediaLibrary && !mediaExpanded) mediaGesture.start(event); }}
      onClickCapture={event => { if (!mediaExpanded) mediaGesture.consumeClick(event); }}
      onLostPointerCapture={event => { if (event.target === event.currentTarget) mediaGesture.cancel(); }}
      style={{
        display: 'flex',
        flexDirection: 'column',
        width: 'var(--drawer-width, 280px)',
        height: '100%',
        boxSizing: 'border-box',
        padding: '16px 14px',
        overflow: 'hidden',
        userSelect: 'none',
      }}
    >
      {!mediaExpanded && marquee && <div className="media-marquee" style={marquee} />}
      {/* ── Top Area: Search Control ──────────────────────────── */}
      <div className="drawer-search-container">
        <svg
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          style={{ flexShrink: 0 }}
        >
          <circle cx="11" cy="11" r="8" />
          <line x1="21" y1="21" x2="16.65" y2="16.65" />
        </svg>

        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Search"
          className="drawer-search-input"
          aria-label="Search projects"
          spellCheck={false}
        />

        {searchQuery && (
          <button
            type="button"
            onClick={() => setSearchQuery('')}
            style={{
              background: 'transparent',
              border: 'none',
              padding: 0,
              cursor: 'pointer',
              color: '#94A3B8',
              display: 'flex',
              alignItems: 'center',
              lineHeight: 1,
            }}
            title="Clear search"
          >
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        )}
      </div>

      {/* ── Top Area: New Project Action ──────────────────────── */}
      <button
        type="button"
        onClick={() => {
          setExpandedSection(null);
          handleNewProjectClick();
        }}
        className="drawer-new-project-btn"
        style={{ marginBottom: 4 }}
        title="Start a new project (Ctrl+N)"
      >
        <svg
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          style={{ flexShrink: 0 }}
        >
          <line x1="12" y1="5" x2="12" y2="19" />
          <line x1="5" y1="12" x2="19" y2="12" />
        </svg>
        <span>New project</span>
      </button>

      <div className="project-hub-scroll-area sidebar-navigation">
      <button type="button" className="sidebar-section-toggle" aria-expanded={showMediaLibrary}
        aria-controls={`${submenuId}-media`} onClick={() => toggleSection('media')}>
        <svg className="sidebar-disclosure" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <polyline points="9 5 16 12 9 19" />
        </svg>
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="2" /><circle cx="8.5" cy="8.5" r="1.5" /><polyline points="21 15 16 10 5 21" /></svg>
        <span className="sidebar-section-label">Media Library</span>
        <span className="sidebar-section-count">{mediaItems.length}</span>
      </button>
      <SidebarFolderContent id={`${submenuId}-media`} open={showMediaLibrary}>
        {mediaExpanded ? createPortal(
          <div className="media-library-backdrop" onPointerDown={event => { if (event.target === event.currentTarget) setMediaExpanded(false); }}>
            <div ref={mediaDialogRef} className="media-library-dialog" role="dialog" aria-modal="true" aria-label="Media library" tabIndex={-1}
              onPointerDown={mediaGesture.start} onClickCapture={mediaGesture.consumeClick}
              onLostPointerCapture={event => { if (event.target === event.currentTarget) mediaGesture.cancel(); }}>
              {marquee && <div className="media-marquee" style={marquee} />}
              <header><h2>Media Library</h2><button type="button" aria-label="Close media library" onClick={() => setMediaExpanded(false)}>×</button></header>
              {mediaPanel}
            </div>
          </div>, document.body
        ) : mediaPanel}
      </SidebarFolderContent>
      <button type="button" className="sidebar-section-toggle" aria-expanded={showRecentlyDeleted}
        aria-controls={`${submenuId}-trash`} onClick={() => toggleSection('trash')}>
        <svg className="sidebar-disclosure" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <polyline points="9 5 16 12 9 19" />
        </svg>
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true"><polyline points="3 6 5 6 21 6" /><path d="M19 6v14H5V6m3 0V3h8v3" /></svg>
        <span className="sidebar-section-label">Recently deleted</span>
        <span className="sidebar-section-count">{trashCount}</span>
      </button>
      <SidebarFolderContent id={`${submenuId}-trash`} open={showRecentlyDeleted}>
          {trashCount > 0 && <div className="sidebar-submenu-toolbar">
            <button type="button" className="is-destructive" onClick={async () => {
              try {
                await emptyTrash(projectFolder);
                showToast('Emptied Recently Deleted');
              } catch (error) { showToast(error instanceof Error ? error.message : String(error)); }
            }}>Empty recently deleted</button>
          </div>}
          <div className="sidebar-submenu-scroll-area">
            {trashItems.length === 0 ? (
              <div className="drawer-empty-search">Recently deleted is empty</div>
            ) : (
              <div className="project-list-container">
                {trashItems.map((item) => (
                  <div
                    key={item.id}
                    className="project-list-row"
                    style={{ justifyContent: 'space-between', alignItems: 'center' }}
                  >
                    <div style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden', paddingRight: 6, flex: 1, minWidth: 0 }}>
                      <ProjectNameTicker name={item.name} />
                      <span style={{ fontSize: 10, color: '#64748B' }}>
                        {new Date(item.deletedAt).toLocaleDateString([], { month: 'short', day: 'numeric' })}
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={async (e) => {
                        e.stopPropagation();
                        const restored = await restoreTrash(item);
                        showToast(`Restored "${restored.name}"`);
                      }}
                      style={{
                        background: 'rgba(59, 130, 246, 0.15)',
                        border: '1px solid rgba(59, 130, 246, 0.35)',
                        color: '#60A5FA',
                        borderRadius: 5,
                        padding: '3px 8px',
                        fontSize: 11,
                        fontWeight: 600,
                        cursor: 'pointer',
                        flexShrink: 0,
                      }}
                    >
                      Restore
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
      </SidebarFolderContent>
      <div className="projects-header-row">
            <span className="projects-heading">Projects</span>

            {/* Organization Controls */}
            <div className="projects-view-controls">
              {/* Sort Button */}
              <button
                ref={sortBtnRef}
                type="button"
                onClick={() => setIsSortMenuOpen((prev) => !prev)}
                className={`view-control-btn ${isSortMenuOpen ? 'is-active' : ''}`}
                title="Sort projects"
                data-tooltip="Sort projects"
                aria-label="Sort projects"
              >
                <svg
                  width="13"
                  height="13"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <line x1="4" y1="6" x2="16" y2="6" />
                  <line x1="4" y1="12" x2="12" y2="12" />
                  <line x1="4" y1="18" x2="8" y2="18" />
                  <polyline points="15 15 18 18 21 15" />
                  <line x1="18" y1="9" x2="18" y2="18" />
                </svg>
              </button>

              {/* List View Toggle (Default) */}
              <button
                type="button"
                onClick={() => setViewMode('list')}
                className={`view-control-btn ${viewMode === 'list' ? 'is-active' : ''}`}
                title="List view"
                data-tooltip="List view"
                aria-label="List view"
              >
                <svg
                  width="13"
                  height="13"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <line x1="4" y1="6" x2="20" y2="6" />
                  <line x1="4" y1="12" x2="20" y2="12" />
                  <line x1="4" y1="18" x2="20" y2="18" />
                </svg>
              </button>

              {/* Grid View Toggle */}
              <button
                type="button"
                onClick={() => setViewMode('grid')}
                className={`view-control-btn ${viewMode === 'grid' ? 'is-active' : ''}`}
                title="Grid view"
                data-tooltip="Grid view"
                aria-label="Grid view"
              >
                <svg
                  width="13"
                  height="13"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <rect x="3" y="3" width="7" height="7" rx="1.5" />
                  <rect x="14" y="3" width="7" height="7" rx="1.5" />
                  <rect x="3" y="14" width="7" height="7" rx="1.5" />
                  <rect x="14" y="14" width="7" height="7" rx="1.5" />
                </svg>
              </button>

              {/* Sort Contextual Dropdown */}
              {isSortMenuOpen && (
                <div ref={sortMenuRef} className="sort-dropdown-menu">
                  <div
                    className={`sort-dropdown-item ${sortOption === 'name-asc' ? 'is-selected' : ''}`}
                    onClick={() => {
                      setSortOption('name-asc');
                      setIsSortMenuOpen(false);
                    }}
                  >
                    <span>Name — A → Z</span>
                    {sortOption === 'name-asc' && <span className="sort-check">✓</span>}
                  </div>
                  <div
                    className={`sort-dropdown-item ${sortOption === 'name-desc' ? 'is-selected' : ''}`}
                    onClick={() => {
                      setSortOption('name-desc');
                      setIsSortMenuOpen(false);
                    }}
                  >
                    <span>Name — Z → A</span>
                    {sortOption === 'name-desc' && <span className="sort-check">✓</span>}
                  </div>
                  <div
                    className={`sort-dropdown-item ${sortOption === 'recent' ? 'is-selected' : ''}`}
                    onClick={() => {
                      setSortOption('recent');
                      setIsSortMenuOpen(false);
                    }}
                  >
                    <span>Recently modified</span>
                    {sortOption === 'recent' && <span className="sort-check">✓</span>}
                  </div>
                  <div
                    className={`sort-dropdown-item ${sortOption === 'oldest' ? 'is-selected' : ''}`}
                    onClick={() => {
                      setSortOption('oldest');
                      setIsSortMenuOpen(false);
                    }}
                  >
                    <span>Oldest modified</span>
                    {sortOption === 'oldest' && <span className="sort-check">✓</span>}
                  </div>
                </div>
              )}
            </div>
      </div>
      {recoveredSession && !showRecentlyDeleted && (
        <div
          style={{
            margin: '0 0 10px 0',
            padding: '8px 10px',
            background: 'rgba(30, 58, 138, 0.25)',
            border: '1px solid rgba(59, 130, 246, 0.4)',
            borderRadius: 7,
            display: 'flex',
            flexDirection: 'column',
            gap: 6,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span style={{ fontSize: 11, fontWeight: 600, color: '#93C5FD' }}>Unsaved session found</span>
            <button
              type="button"
              onClick={() => void discardAutosavedSession()}
              style={{ background: 'none', border: 'none', color: '#64748B', cursor: 'pointer', padding: 0 }}
              title="Dismiss recovery"
            >
              ✕
            </button>
          </div>
          <div style={{ fontSize: 11, color: '#CBD5E1', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {recoveredSession.name} · {new Date(recoveredSession.modifiedAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          </div>
          <div style={{ display: 'flex', gap: 6 }}>
            <button
              type="button"
              onClick={() => void restoreAutosavedSession()}
              style={{
                flex: 1,
                padding: '4px 6px',
                fontSize: 11,
                fontWeight: 600,
                color: '#FFFFFF',
                background: '#2563EB',
                border: 'none',
                borderRadius: 5,
                cursor: 'pointer',
              }}
            >
              Restore
            </button>
            <button
              type="button"
              onClick={() => void discardAutosavedSession()}
              style={{
                padding: '4px 6px',
                fontSize: 11,
                color: '#94A3B8',
                background: 'rgba(255, 255, 255, 0.06)',
                border: 'none',
                borderRadius: 5,
                cursor: 'pointer',
              }}
            >
              Discard
            </button>
          </div>
        </div>
      )}

      {libraryError && <div role="status" style={{ fontSize: 11, padding: '4px 6px', color: '#F87171' }}>{libraryError}</div>}
      {action && <div className="project-action-dialog" role="dialog" aria-label={action.kind === 'rename' ? 'Rename project' : 'Delete project'}>
        <strong>{action.kind === 'rename' ? 'Rename project' : `Delete “${action.project.name}”?`}</strong>
        {action.kind === 'rename' ? <input autoFocus aria-label="Project name" value={name} maxLength={120} onChange={event => setName(event.target.value)} onKeyDown={event => { if (event.key === 'Enter') void applyAction(); }} />
          : <p>The saved file moves to .trash in its project folder. You can restore it from there.{activePath.toLowerCase() === action.project.path.toLowerCase() ? ' This closes the current project and discards unsaved edits.' : ''}</p>}
        <div style={{ display: 'flex', gap: 8 }}>
          <button type="button" disabled={busy} onClick={() => setAction(null)}>Cancel</button>
          <button type="button" disabled={busy || (action.kind === 'rename' && !name.trim())} onClick={applyAction}>{busy ? 'Working…' : action.kind === 'rename' ? 'Rename' : 'Move to trash'}</button>
        </div>
      </div>}
        {displayedProjects.length === 0 && (!meshVersionsCount || activePath) ? (
          <div className="drawer-empty-search">{searchQuery ? 'No projects found' : 'No saved projects yet'}</div>
        ) : viewMode === 'list' ? (
          /* ── List View (Default ChatGPT Style) ── */
          <div className="project-list-container">
            {/* Active in-memory unsaved project item */}
            {!activePath && meshVersionsCount > 0 && !searchQuery && (
              <div
                className="project-list-row is-active"
                onClick={() => onSelectProject?.(activeProjectName || 'Untitled project')}
                title="Current active unsaved project"
                role="button"
                tabIndex={0}
                style={{ marginBottom: 4 }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, flex: 1, minWidth: 0 }}>
                  <ProjectNameTicker name={activeProjectName || 'Untitled project'} />
                  <span style={{ fontSize: 9, padding: '1px 5px', borderRadius: 4, background: 'rgba(59, 130, 246, 0.2)', color: '#60A5FA', border: '1px solid rgba(59, 130, 246, 0.3)', fontWeight: 600, flexShrink: 0 }}>
                    Unsaved
                  </span>
                </div>
              </div>
            )}
            {displayedProjects.map((project) => {
              const cleanName = formatCleanName(project.name);
              const isActive = activePath.toLowerCase() === project.path.toLowerCase();
              return (
                <div
                  key={project.id}
                  onClick={() => handleProjectClick(project)}
                  onKeyDown={event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); handleProjectClick(project); } }}
                  className={`project-list-row ${isActive ? 'is-active' : ''}`}
                  title={cleanName}
                  role="button"
                  tabIndex={0}
                >
                  <ProjectNameTicker name={cleanName} />{actions(project)}
                </div>
              );
            })}
          </div>
        ) : (
          /* ── Grid View (2-Column Futuristic Outline Folder Tiles) ── */
          <div className="project-grid-container">
            {displayedProjects.map((project) => {
              const cleanName = formatCleanName(project.name);
              const isActive = activePath.toLowerCase() === project.path.toLowerCase();
              return (
                <div
                  key={project.id}
                  onClick={() => handleProjectClick(project)}
                  onKeyDown={event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); handleProjectClick(project); } }}
                  className={`project-grid-tile ${isActive ? 'is-active' : ''}`}
                  title={cleanName}
                  role="button"
                  tabIndex={0}
                >
                  {actions(project, true)}
                  <div className="futuristic-folder-container">
                    {/* Outline Folder Tab */}
                    <div className="folder-tab" />

                    {/* Outline Folder Body Framing the 2D Thumbnail */}
                    <div className="folder-body">
                      <FolderSubject project={project} />
                    </div>
                  </div>

                  {/* Clean Project Name Underneath */}
                  <div className="project-grid-title">{cleanName}</div>
                </div>
              );
            })}
          </div>
        )}
      </div>
      {/* Floating Toast Notification */}
      {toast && (
        <div
          role="status"
          style={{
            position: 'absolute',
            bottom: 12,
            left: 12,
            right: 12,
            background: 'rgba(15, 23, 42, 0.96)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(59, 130, 246, 0.45)',
            boxShadow: '0 8px 24px rgba(0, 0, 0, 0.6)',
            borderRadius: 8,
            padding: '8px 12px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 10,
            zIndex: 1000,
          }}
        >
          <span style={{ fontSize: 12, color: '#F8FAFC', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {toast.message}
          </span>
          {toast.actionLabel && (
            <button
              type="button"
              onClick={() => {
                toast.onAction?.();
                setToast(null);
              }}
              style={{
                background: 'none',
                border: 'none',
                color: '#60A5FA',
                fontWeight: 600,
                fontSize: 12,
                cursor: 'pointer',
                padding: '2px 4px',
                flexShrink: 0,
              }}
            >
              {toast.actionLabel}
            </button>
          )}
        </div>
      )}
    </div>
  );
};
