import React, { useCallback, useState, useRef, useEffect } from 'react';
import { invoke, isTauri } from '@tauri-apps/api/core';
import { useDropzone } from 'react-dropzone';
import { motion, AnimatePresence } from 'framer-motion';
import { ModelPicker } from './ModelPicker';
import { ConnectionIcon } from './ConnectionIcon';
import { appendMultiImageFiles, createBoundedPreview, imageIntakeRoute, identifyImageFiles } from './multiImageFiles';
import { GenieLinkPanel, type GenieLinkPanelHandle } from './GenieLinkPanel';
import { useMediaLibraryStore } from '../store/useMediaLibraryStore';
import { useProjectStore } from '../store/useProjectStore';
import { MEDIA_LIBRARY_DRAG_TYPE, parseMediaDragIds, listenForMediaDragReset } from './mediaLibraryInteractions';

interface DropZoneProps {
  onImageDropped: (file: File, previewUrl: string) => void;
  onMultipleImages: (files: File[], modelId?: string) => void;
  onPromptSubmit?: (prompt: string, modelId?: string, viewMode?: string, enableViewOptimizer?: boolean) => void;
  isGeneratingConcept?: boolean;
  isIntro?: boolean;
  selectedModelId?: string;
  initialStagedFiles?: File[];
  onStagedFilesChange?: (files: File[]) => void;
  batchSelected?: boolean;
  onOpenBatch?: () => void;
  onClearBatch?: () => void;
}

const ACCEPTED_TYPES = { 'image/*': ['.png', '.jpg', '.jpeg', '.webp'] };

const PROMPT_IDEAS = [
  "Panda with a hat, miniature figurine, stylized clay 3D render",
  "Cartoon animated sea turtle, emerald shell, Pixar 3D aesthetic",
  "Cyberpunk robotic cat, glowing neon visor, hard-surface 3D asset",
  "Low-poly medieval castle on a floating island, game prop",
  "Majestic crystal dragon statue perched on obsidian rock, 3D sculpture",
  "Vintage brass pocket compass with intricate engravings, antique prop",
  "Chunky astronaut dog with bubble helmet, colorful vinyl toy 3D model",
  "Magic fantasy potion bottle with glowing spiral elixir, golden filigree",
  "Futuristic speeder bike with hovering thrusters, clean industrial design",
  "Cozy mossy treehouse with tiny glowing lanterns, detailed diorama",
];

async function fileToPngBlob(file: File): Promise<Blob> {
  if (file.type === 'image/png') return file;
  if (typeof createImageBitmap === 'function' && typeof document !== 'undefined') {
    try {
      const bitmap = await createImageBitmap(file);
      const canvas = document.createElement('canvas');
      canvas.width = bitmap.width;
      canvas.height = bitmap.height;
      const ctx = canvas.getContext('2d');
      ctx?.drawImage(bitmap, 0, 0);
      return await new Promise<Blob>(resolve => {
        canvas.toBlob(blob => resolve(blob || file), 'image/png');
      });
    } catch {
      return file;
    }
  }
  return file;
}

export const DropZone: React.FC<DropZoneProps> = ({
  onImageDropped,
  onMultipleImages,
  onPromptSubmit,
  isGeneratingConcept = false,
  isIntro = false,
  selectedModelId: propModelId,
  initialStagedFiles,
  onStagedFilesChange,
  batchSelected = false,
  onOpenBatch,
  onClearBatch,
}) => {
  const [prompt, setPrompt] = useState('');
  const [activeActionMenu, setActiveActionMenu] = useState<'add' | 'plug' | null>(null);
  const phonePanelRef = useRef<GenieLinkPanelHandle>(null);
  const addMenuRef = useRef<HTMLDivElement>(null);
  const connectionsButtonRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!activeActionMenu) return;
    const dismiss = (event: PointerEvent) => { if (!addMenuRef.current?.contains(event.target as Node)) setActiveActionMenu(null); };
    const escape = (event: KeyboardEvent) => { if (event.key === 'Escape') setActiveActionMenu(null); };
    document.addEventListener('pointerdown', dismiss); document.addEventListener('keydown', escape);
    return () => { document.removeEventListener('pointerdown', dismiss); document.removeEventListener('keydown', escape); };
  }, [activeActionMenu]);

  useEffect(() => {
    const store = useProjectStore.getState();
    if (!store.projectFilePath && !store.isCustomName) {
      const trimmed = prompt.trim();
      if (trimmed) {
        const safeName = trimmed.replace(/[<>:"/\\|?*\x00-\x1f]/g, ' ').replace(/\s+/g, ' ').slice(0, 60).replace(/[ .]+$/, '');
        const target = safeName || 'Untitled project';
        if (store.projectName !== target) {
          store.setProjectName(target, false);
        }
      } else if (store.projectName !== 'Untitled project') {
        store.setProjectName('Untitled project', false);
      }
    }
  }, [prompt]);

  const [selectedModelId, setSelectedModelId] = useState<string>(() => propModelId || (typeof localStorage !== 'undefined' ? localStorage.getItem('genie3d:selected_model') : null) || 'flux2-klein-4b');
  const [enable3DOptimizer, setEnable3DOptimizer] = useState<boolean>(() => {
    const saved = typeof localStorage !== 'undefined' ? localStorage.getItem('genie3d:reconstruction_view_optimizer') : null;
    return saved !== null ? saved === 'true' : true;
  });
  const [viewMode, setViewMode] = useState<string>(() => {
    return (typeof localStorage !== 'undefined' ? localStorage.getItem('genie3d:reconstruction_view_mode') : null) || 'auto';
  });

  const handleSelectViewMode = useCallback((mode: string) => {
    setViewMode(mode);
    setEnable3DOptimizer(true);
    try {
      localStorage.setItem('genie3d:reconstruction_view_optimizer', 'true');
      localStorage.setItem('genie3d:reconstruction_view_mode', mode);
    } catch {}
  }, []);

  useEffect(() => {
    if (propModelId) {
      setSelectedModelId(propModelId);
      setMultiViewModelId(propModelId);
    }
  }, [propModelId]);

  const handleSelectModel = useCallback((modelId: string) => {
    setSelectedModelId(modelId);
    try {
      localStorage.setItem('genie3d:selected_model', modelId);
    } catch {}
  }, []);

  const [multiViewModelId, setMultiViewModelId] = useState<string>(() => {
    return (typeof localStorage !== 'undefined' ? localStorage.getItem('genie3d:multiview_model') : null) || 'da3-base';
  });

  const handleSelectMultiViewModel = useCallback((modelId: string) => {
    setMultiViewModelId(modelId);
    try {
      localStorage.setItem('genie3d:multiview_model', modelId);
    } catch {}
  }, []);

  const [isFocused, setIsFocused] = useState(false);
  const [ideaIndex, setIdeaIndex] = useState(0);
  const [isHovering, setIsHovering] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const [stagedFiles, setStagedFiles] = useState<File[]>(() => initialStagedFiles || []);
  const stagedFilesRef = useRef(stagedFiles);
  stagedFilesRef.current = stagedFiles;

  useEffect(() => {
    if (initialStagedFiles && initialStagedFiles !== stagedFilesRef.current) {
      const isSame = initialStagedFiles.length === stagedFilesRef.current.length &&
        initialStagedFiles.every((f, i) => f === stagedFilesRef.current[i]);
      if (!isSame) {
        setStagedFiles(initialStagedFiles);
      }
    }
  }, [initialStagedFiles]);

  const isInitialMount = useRef(true);
  const lastNotifiedFiles = useRef<File[] | undefined>(initialStagedFiles);

  useEffect(() => {
    if (isInitialMount.current) {
      isInitialMount.current = false;
      return;
    }
    if (lastNotifiedFiles.current === stagedFiles) return;
    lastNotifiedFiles.current = stagedFiles;
    onStagedFilesChange?.(stagedFiles);
  }, [stagedFiles, onStagedFilesChange]);
  const [stagedPreviews, setStagedPreviews] = useState<string[]>([]);
  const [selectedImageIndices, setSelectedImageIndices] = useState<number[]>([]);
  const [pendingIntake, setPendingIntake] = useState(0);
  const [intakeError, setIntakeError] = useState('');
  const [pasteMenu, setPasteMenu] = useState<{ x: number; y: number } | null>(null);
  useEffect(() => {
    if (!pasteMenu) return;
    const dismiss = () => setPasteMenu(null);
    const escape = (event: KeyboardEvent) => { if (event.key === 'Escape') dismiss(); };
    window.addEventListener('pointerdown', dismiss);
    window.addEventListener('keydown', escape);
    return () => { window.removeEventListener('pointerdown', dismiss); window.removeEventListener('keydown', escape); };
  }, [pasteMenu]);

  const [typedText, setTypedText] = useState('');
  const [isDeleting, setIsDeleting] = useState(false);

  // Typewriter animation: types out suggestion letter by letter, holds, then backspaces in reverse
  useEffect(() => {
    if (batchSelected || !isFocused || prompt.trim().length > 0 || isGeneratingConcept) {
      setTypedText('');
      setIsDeleting(false);
      return;
    }

    const currentIdea = PROMPT_IDEAS[ideaIndex];
    let timer: ReturnType<typeof setTimeout>;

    if (!isDeleting) {
      if (typedText.length < currentIdea.length) {
        timer = setTimeout(() => {
          setTypedText(currentIdea.slice(0, typedText.length + 1));
        }, 34);
      } else {
        // Full suggestion typed: hold for 2.6s so user can read and press Tab
        timer = setTimeout(() => {
          setIsDeleting(true);
        }, 2600);
      }
    } else {
      if (typedText.length > 0) {
        timer = setTimeout(() => {
          setTypedText(currentIdea.slice(0, typedText.length - 1));
        }, 16);
      } else {
        // Finished backspacing: brief pause, then advance to next idea
        timer = setTimeout(() => {
          setIsDeleting(false);
          setIdeaIndex(prev => (prev + 1) % PROMPT_IDEAS.length);
        }, 300);
      }
    }

    return () => clearTimeout(timer);
  }, [batchSelected, isFocused, prompt, typedText, isDeleting, ideaIndex, isGeneratingConcept]);

  const handleProcessFile = useCallback(
    (file: File) => {
      const url = URL.createObjectURL(file);
      setTimeout(() => {
        onImageDropped(file, url);
      }, 50);
    },
    [onImageDropped]
  );

  const stageImages = useCallback(async (incoming: File[]) => {
    if (!incoming.length || isGeneratingConcept) return;
    // A dropped file is one camera view. Disconnected subject parts are not
    // evidence of additional views; never silently split a user's picture.
    setPendingIntake(count => count + 1);
    setIntakeError('');
    try {
      const identified = await identifyImageFiles(incoming);
      setStagedFiles(current => appendMultiImageFiles(current, identified).files);
      // Staging is temporary. App's explicit Continue handlers retain the
      // chosen files; removing a staged mistake must not create library media.
    } catch (error) {
      setIntakeError(`Could not read image: ${String(error)}`);
    } finally {
      setPendingIntake(count => count - 1);
    }
  }, [isGeneratingConcept]);

  useEffect(() => {
    const handleLoadMedia = (e: Event) => {
      const customEvent = e as CustomEvent<{ files: File[] }>;
      if (customEvent.detail?.files?.length) {
        void stageImages(customEvent.detail.files);
      }
    };
    window.addEventListener('genie:load-media', handleLoadMedia);
    return () => window.removeEventListener('genie:load-media', handleLoadMedia);
  }, [stageImages]);

  const handleCopy = async () => {
    setPasteMenu(null);
    const isImageMode = typeof stagedFiles !== 'undefined' && Array.isArray(stagedFiles) && stagedFiles.length > 0;
    if (isImageMode) {
      const indices = typeof selectedImageIndices !== 'undefined' && selectedImageIndices.length > 0
        ? selectedImageIndices
        : stagedFiles.map((_, i) => i);
      const targetFile = stagedFiles[indices[0]];
      if (!targetFile) return;
      try {
        if (typeof ClipboardItem !== 'undefined' && navigator.clipboard?.write) {
          const pngBlob = await fileToPngBlob(targetFile);
          await navigator.clipboard.write([
            new ClipboardItem({ 'image/png': pngBlob })
          ]);
        } else if (navigator.clipboard?.writeText) {
          await navigator.clipboard.writeText(targetFile.name);
        }
      } catch (error) {
        if (typeof setIntakeError === 'function') {
          setIntakeError(`Could not copy image: ${String(error)}`);
        }
      }
      return;
    }

    const textarea = typeof textareaRef !== 'undefined' ? textareaRef.current : null;
    let textToCopy = prompt;
    if (textarea && textarea.selectionStart !== textarea.selectionEnd) {
      textToCopy = textarea.value.substring(textarea.selectionStart, textarea.selectionEnd);
    }
    if (!textToCopy) return;
    try {
      await navigator.clipboard.writeText(textToCopy);
    } catch {
      if (textarea) {
        textarea.focus();
        document.execCommand('copy');
      }
    }
  };

  const handleCut = async () => {
    setPasteMenu(null);
    const isImageMode = typeof stagedFiles !== 'undefined' && Array.isArray(stagedFiles) && stagedFiles.length > 0;
    if (isImageMode) {
      if (typeof handleCopy === 'function') await handleCopy();
      const indices = typeof selectedImageIndices !== 'undefined' && selectedImageIndices.length > 0
        ? selectedImageIndices
        : stagedFiles.map((_, i) => i);
      if (typeof setStagedFiles === 'function') {
        setStagedFiles(current => current.filter((_, i) => !indices.includes(i)));
      }
      if (typeof setStagedPreviews === 'function') {
        setStagedPreviews(current => current.filter((_, i) => !indices.includes(i)));
      }
      if (typeof setSelectedImageIndices === 'function') {
        setSelectedImageIndices([]);
      }
      return;
    }

    const textarea = typeof textareaRef !== 'undefined' ? textareaRef.current : null;
    if (!prompt) return;
    if (textarea && textarea.selectionStart !== textarea.selectionEnd) {
      const start = textarea.selectionStart;
      const end = textarea.selectionEnd;
      const textToCut = textarea.value.substring(start, end);
      try {
        await navigator.clipboard.writeText(textToCut);
      } catch {
        textarea.focus();
        document.execCommand('cut');
        return;
      }
      const nextPrompt = prompt.slice(0, start) + prompt.slice(end);
      setPrompt(nextPrompt);
      if (typeof requestAnimationFrame === 'function') {
        requestAnimationFrame(() => {
          if (textareaRef.current) {
            textareaRef.current.focus();
            textareaRef.current.setSelectionRange(start, start);
          }
        });
      }
    } else {
      try {
        await navigator.clipboard.writeText(prompt);
      } catch {
        if (textarea) {
          textarea.focus();
          textarea.select();
          document.execCommand('cut');
          return;
        }
      }
      setPrompt('');
      if (typeof requestAnimationFrame === 'function') {
        requestAnimationFrame(() => textareaRef.current?.focus());
      }
    }
  };

  const handleSelectAll = () => {
    setPasteMenu(null);
    const isImageMode = typeof stagedFiles !== 'undefined' && Array.isArray(stagedFiles) && stagedFiles.length > 0;
    if (isImageMode) {
      if (typeof setSelectedImageIndices === 'function') {
        setSelectedImageIndices(stagedFiles.map((_, i) => i));
      }
      return;
    }
    if (typeof textareaRef !== 'undefined' && textareaRef.current) {
      textareaRef.current.focus();
      textareaRef.current.select();
    }
  };

  const pasteFromMouse = async () => {
    setPasteMenu(null);
    try {
      if (typeof isTauri === 'function' && isTauri()) {
        const content = await invoke<{ image: string | null; text: string | null }>('read_native_clipboard');
        if (content.image) {
          const bytes = Uint8Array.from(atob(content.image), char => char.charCodeAt(0));
          await stageImages([new File([bytes], 'clipboard.png', { type: 'image/png' })]);
        } else if (content.text) {
          const textarea = textareaRef.current;
          const start = textarea?.selectionStart;
          const end = textarea?.selectionEnd;
          const text = content.text;
          setPrompt(current => start != null && end != null
            ? current.slice(0, start) + text + current.slice(end)
            : current ? `${current} ${text}` : text);
          requestAnimationFrame(() => textareaRef.current?.focus());
        }
        return;
      }
      if (navigator.clipboard?.read) {
        try {
          const items = await navigator.clipboard.read();
          const files: File[] = [];
          for (const item of items) {
            const type = item.types.find(t => t.startsWith('image/'));
            if (type) {
              files.push(new File([await item.getType(type)], 'clipboard.png', { type }));
            } else if (item.types.includes('text/plain') && typeof setPrompt === 'function') {
              const text = await (await item.getType('text/plain')).text();
              setPrompt(current => {
                const textarea = typeof textareaRef !== 'undefined' ? textareaRef.current : null;
                if (textarea && textarea.selectionStart != null && textarea.selectionEnd != null) {
                  const start = textarea.selectionStart;
                  const end = textarea.selectionEnd;
                  return current.slice(0, start) + text + current.slice(end);
                }
                return current ? `${current} ${text}` : text;
              });
              if (typeof requestAnimationFrame === 'function' && typeof textareaRef !== 'undefined') {
                requestAnimationFrame(() => textareaRef.current?.focus());
              }
            }
          }
          if (files.length) {
            await stageImages(files);
            return;
          }
          if (items.length) return;
        } catch {
          // If navigator.clipboard.read() fails, fall through to readText
        }
      }
      if (navigator.clipboard?.readText && typeof setPrompt === 'function') {
        const text = await navigator.clipboard.readText();
        if (text) {
          setPrompt(current => {
            const textarea = typeof textareaRef !== 'undefined' ? textareaRef.current : null;
            if (textarea && textarea.selectionStart != null && textarea.selectionEnd != null) {
              const start = textarea.selectionStart;
              const end = textarea.selectionEnd;
              return current.slice(0, start) + text + current.slice(end);
            }
            return current ? `${current} ${text}` : text;
          });
          if (typeof requestAnimationFrame === 'function' && typeof textareaRef !== 'undefined') {
            requestAnimationFrame(() => textareaRef.current?.focus());
          }
        }
      }
    } catch (error) {
      setIntakeError(`Clipboard paste failed: ${String(error)}`);
    }
  };

  useEffect(() => {
    let disposed = false;
    let urls: string[] = [];
    void (async () => {
      const next: string[] = [];
      for (const file of stagedFiles) {
        if (disposed) break;
        try { next.push(await createBoundedPreview(file, 160)); }
        catch { next.push(''); }
      }
      urls = next.filter(Boolean);
      if (disposed) urls.forEach(url => URL.revokeObjectURL(url));
      else setStagedPreviews(next);
    })();
    return () => {
      disposed = true;
      urls.forEach(url => URL.revokeObjectURL(url));
    };
  }, [stagedFiles]);

  useEffect(() => {
    const handlePaste = (event: ClipboardEvent) => {
      const images = Array.from(event.clipboardData?.files || []).filter(file => file.type.startsWith('image/'));
      if (!images.length) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      stageImages(images);
    };
    window.addEventListener('paste', handlePaste);
    return () => window.removeEventListener('paste', handlePaste);
  }, [stageImages]);

  const handleContinueImages = useCallback(() => {
    if (pendingIntake) return;
    const route = imageIntakeRoute(stagedFiles.length);
    if (route === 'single') {
      const file = stagedFiles[0];
      setStagedFiles([]);
      setStagedPreviews([]);
      setSelectedImageIndices([]);
      handleProcessFile(file);
    } else if (route === 'multiview') {
      onMultipleImages(stagedFiles, multiViewModelId);
    }
  }, [handleProcessFile, onMultipleImages, stagedFiles, pendingIntake, multiViewModelId]);

  const onDrop = useCallback(
    (accepted: File[]) => {
      void stageImages(accepted);
    },
    [stageImages]
  );

  const handleMediaLibraryDrop = useCallback((event: React.DragEvent<HTMLElement>) => {
    const encodedIds = event.dataTransfer.getData(MEDIA_LIBRARY_DRAG_TYPE);
    if (!encodedIds) return;
    event.preventDefault();
    event.stopPropagation();
    setIsLibraryDragActive(false);
    if (isGeneratingConcept) return;
    const ids = parseMediaDragIds(encodedIds);
    if (!ids.length) return;
    void useMediaLibraryStore.getState().filesForIds(ids)
      .then(files => stageImages(files))
      .catch(error => setIntakeError(error instanceof Error ? error.message : String(error)));
  }, [stageImages, isGeneratingConcept]);

  const [isLibraryDragActive, setIsLibraryDragActive] = useState(false);
  const mediaSelectionResetVersion = useMediaLibraryStore(state => state.selectionResetVersion);
  useEffect(() => { setIsLibraryDragActive(false); }, [mediaSelectionResetVersion]);
  useEffect(() => listenForMediaDragReset(window, () => setIsLibraryDragActive(false)), []);
  const handleLibraryDragOver = (event: React.DragEvent<HTMLElement>) => {
    if (!Array.from(event.dataTransfer.types).includes(MEDIA_LIBRARY_DRAG_TYPE)) return;
    event.preventDefault();
    event.stopPropagation();
    event.dataTransfer.dropEffect = isGeneratingConcept ? 'none' : 'copy';
    setIsLibraryDragActive(!isGeneratingConcept);
  };

  const { getRootProps, getInputProps, isDragActive: isFileDragActive } = useDropzone({
    onDrop,
    accept: ACCEPTED_TYPES,
    multiple: true,
    noClick: true, // Allow clicking inside text area without opening file dialog
    disabled: isGeneratingConcept,
  });
  const isDragActive = isFileDragActive || isLibraryDragActive;

  const handleManualFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      void stageImages(Array.from(e.target.files));
      e.target.value = '';
    }
  };

  const handleSubmitPrompt = useCallback(() => {
    const cleanPrompt = prompt.trim();
    if (!cleanPrompt || isGeneratingConcept) return;
    onPromptSubmit?.(cleanPrompt, selectedModelId, viewMode, enable3DOptimizer);
  }, [prompt, onPromptSubmit, isGeneratingConcept, selectedModelId, viewMode, enable3DOptimizer]);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmitPrompt();
    } else if (e.key === 'Tab' && !prompt.trim() && !batchSelected) {
      e.preventDefault();
      setPrompt(PROMPT_IDEAS[ideaIndex]);
    }
  };

  const containerRef = useRef<HTMLDivElement>(null);
  const glowGridRef = useRef<HTMLDivElement>(null);

  const handleMouseMove = useCallback((e: React.MouseEvent<HTMLDivElement>) => {
    if (!containerRef.current || !glowGridRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    containerRef.current.style.setProperty('--mouse-x', `${x}px`);
    containerRef.current.style.setProperty('--mouse-y', `${y}px`);
    glowGridRef.current.style.opacity = '1';
  }, []);

  const handleMouseLeave = useCallback(() => {
    if (glowGridRef.current) {
      glowGridRef.current.style.opacity = '0';
    }
  }, []);

  const hasText = prompt.trim().length > 0;
  const hasStagedImages = stagedFiles.length > 0;
  const hasImageIntake = hasStagedImages;
  const hasAction = hasText || hasStagedImages || isGeneratingConcept;

  return (
    <div
      ref={containerRef}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      onDragEnter={handleLibraryDragOver}
      onDragOver={handleLibraryDragOver}
      onDrop={handleMediaLibraryDrop}
      style={{
        width: '100%',
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '24px',
        position: 'relative',
        overflow: 'hidden',
      }}
    >
      {/* Base subtle background grid with Tron pulse on startup */}
      <motion.div
        initial={isIntro ? { opacity: 0.16 } : { opacity: 0.035 }}
        animate={{ opacity: 0.035 }}
        transition={{ duration: 1.2, ease: 'easeOut' }}
        style={{
          position: 'absolute',
          inset: 0,
          backgroundImage: 'linear-gradient(var(--blue-500) 1px, transparent 1px), linear-gradient(90deg, var(--blue-500) 1px, transparent 1px)',
          backgroundSize: '48px 48px',
          pointerEvents: 'none',
        }}
      />

      {/* Interactive mouse hover wireframe grid glow layer (wireframe only, zero bg tint) */}
      <div
        ref={glowGridRef}
        style={{
          position: 'absolute',
          inset: 0,
          pointerEvents: 'none',
          opacity: 0,
          transition: 'opacity 0.35s ease',
          WebkitMaskImage: 'radial-gradient(200px circle at var(--mouse-x, -500px) var(--mouse-y, -500px), black 0%, rgba(0,0,0,0.6) 45%, transparent 75%)',
          maskImage: 'radial-gradient(200px circle at var(--mouse-x, -500px) var(--mouse-y, -500px), black 0%, rgba(0,0,0,0.6) 45%, transparent 75%)',
          backgroundImage: 'linear-gradient(rgba(96, 165, 250, 0.16) 1.2px, transparent 1.2px), linear-gradient(90deg, rgba(96, 165, 250, 0.16) 1.2px, transparent 1.2px)',
          backgroundSize: '48px 48px',
          filter: 'drop-shadow(0 0 2px rgba(96, 165, 250, 0.2))',
        }}
      />

      {/* Hidden file input for plus button */}
      <input
        ref={fileInputRef}
        type="file"
        accept=".png,.jpg,.jpeg,.webp"
        style={{ display: 'none' }}
        onChange={handleManualFileSelect}
      />

      {/* App title: starts dead-center during intro and glides up with fluid motion */}
      <motion.div
        initial={isIntro ? { y: 115 } : { y: 0 }}
        animate={{ y: 0 }}
        transition={{
          duration: 0.55,
          delay: isIntro ? 0.42 : 0,
          ease: [0.16, 1, 0.3, 1], // Fluid Apple/Tron deceleration curve
        }}
        style={{ marginBottom: 36, textAlign: 'center', position: 'relative', zIndex: 1 }}
      >
        <motion.div
          animate={isIntro ? {
            filter: [
              'drop-shadow(0 0 35px rgba(96,165,250,0.9)) drop-shadow(0 0 70px rgba(167,139,250,0.6))',
              'drop-shadow(0 0 18px rgba(96,165,250,0.5)) drop-shadow(0 0 36px rgba(167,139,250,0.3))',
              'drop-shadow(0 0 8px rgba(96,165,250,0.25))',
            ],
            scale: [0.98, 1.02, 1],
          } : {}}
          transition={{ duration: 0.85, ease: 'easeOut' }}
          style={{
            fontSize: 48, fontWeight: 800, letterSpacing: '-2px', lineHeight: 1,
            background: 'linear-gradient(135deg, #60A5FA 0%, #A78BFA 50%, #60A5FA 100%)',
            backgroundSize: '200%',
            WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent',
            backgroundClip: 'text',
            animation: 'shimmer 3s linear infinite',
          }}
        >
          Genie 3D
        </motion.div>
      </motion.div>

      {/* ── Modern Omnibox ── */}
      <motion.div
        {...(getRootProps() as any)}
        onDragEnterCapture={handleLibraryDragOver}
        onDragOverCapture={handleLibraryDragOver}
        onDragLeaveCapture={event => {
          if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
            setIsLibraryDragActive(false);
          }
        }}
        onDropCapture={handleMediaLibraryDrop}
        onContextMenu={event => {
          if ((event.target as HTMLElement).closest('button, [role="button"], input[type="file"]')) return;
          event.preventDefault();
          event.stopPropagation();
          const menuWidth = 175;
          const menuHeight = 150;
          const x = Math.max(10, Math.min(event.clientX, window.innerWidth - menuWidth - 10));
          const y = Math.max(10, Math.min(event.clientY, window.innerHeight - menuHeight - 10));
          setPasteMenu({ x, y });
        }}
        initial={isIntro ? { opacity: 0, scale: 0.94, y: 16 } : { opacity: 1, scale: 1, y: 0 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        transition={{
          duration: 0.45,
          delay: isIntro ? 0.85 : 0.15,
          ease: [0.16, 1, 0.3, 1],
        }}
        onMouseEnter={() => setIsHovering(true)}
        onMouseLeave={() => setIsHovering(false)}
        style={{
          width: '100%',
          maxWidth: 640,
          minHeight: 148,
          borderRadius: 22,
          position: 'relative',
          border: isDragActive
            ? '1.5px dashed var(--blue-400)'
            : 'none',
          boxShadow: isDragActive
            ? '0 0 35px rgba(59, 130, 246, 0.35)'
            : isFocused
            ? '0 0 28px rgba(167, 139, 250, 0.25), 0 0 12px rgba(96, 165, 250, 0.2), 0 12px 32px rgba(0, 0, 0, 0.45)'
            : isHovering
            ? '0 0 20px rgba(167, 139, 250, 0.18), 0 0 8px rgba(96, 165, 250, 0.15), 0 8px 24px rgba(0, 0, 0, 0.35)'
            : '0 0 14px rgba(96, 165, 250, 0.08), 0 8px 24px rgba(0, 0, 0, 0.3)',
          display: 'flex',
          flexDirection: 'column',
          padding: '16px 18px',
          gap: 10,
          transition: 'all 0.22s cubic-bezier(0.4, 0, 0.2, 1)',
          zIndex: 50,
        }}
      >
        {/* Keep glass off the content ancestor so nested popups can blur the scene behind it. */}
        <div aria-hidden="true" style={{
          position: 'absolute',
          inset: 0,
          borderRadius: 'inherit',
          pointerEvents: 'none',
          zIndex: -1,
          background: isDragActive
            ? 'rgba(59, 130, 246, 0.08)'
            : isFocused
            ? 'rgba(14, 14, 26, 0.85)'
            : 'rgba(14, 14, 26, 0.62)',
          backdropFilter: 'blur(20px) saturate(1.4)',
          WebkitBackdropFilter: 'blur(20px) saturate(1.4)',
          transition: 'background 0.22s cubic-bezier(0.4, 0, 0.2, 1)',
        }} />
        {/* Animated Gradient Border matching Genie 3D title */}
        {!isDragActive && (
          <svg
            style={{
              position: 'absolute',
              inset: 0,
              width: '100%',
              height: '100%',
              borderRadius: 22,
              pointerEvents: 'none',
              overflow: 'visible',
              zIndex: 1,
              opacity: isFocused ? 1 : isHovering ? 0.9 : 0.75,
              transition: 'opacity 0.22s ease',
            }}
          >
            <defs>
              <linearGradient
                id="omniboxGradient"
                x1="-100%"
                y1="-100%"
                x2="100%"
                y2="100%"
                spreadMethod="repeat"
              >
                <stop offset="0%" stopColor="#60A5FA" />
                <stop offset="25%" stopColor="#A78BFA" />
                <stop offset="50%" stopColor="#60A5FA" />
                <stop offset="75%" stopColor="#A78BFA" />
                <stop offset="100%" stopColor="#60A5FA" />
                <animate
                  attributeName="x1"
                  from="-100%"
                  to="100%"
                  dur="3s"
                  repeatCount="indefinite"
                />
                <animate
                  attributeName="x2"
                  from="100%"
                  to="300%"
                  dur="3s"
                  repeatCount="indefinite"
                />
                <animate
                  attributeName="y1"
                  from="-100%"
                  to="100%"
                  dur="3s"
                  repeatCount="indefinite"
                />
                <animate
                  attributeName="y2"
                  from="100%"
                  to="300%"
                  dur="3s"
                  repeatCount="indefinite"
                />
              </linearGradient>
            </defs>
            <rect
              x="0.75"
              y="0.75"
              style={{
                width: 'calc(100% - 1.5px)',
                height: 'calc(100% - 1.5px)',
              }}
              rx="21.25"
              ry="21.25"
              fill="none"
              stroke="url(#omniboxGradient)"
              strokeWidth="1.5"
            />
          </svg>
        )}
        <input {...getInputProps()} />

        {/* Drag Overlay */}
        <AnimatePresence>
          {isDragActive && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              style={{
                position: 'absolute',
                inset: 0,
                borderRadius: 22,
                background: 'rgba(10, 16, 32, 0.88)',
                backdropFilter: 'blur(8px)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: 12,
                zIndex: 20,
                pointerEvents: 'none',
              }}
            >
              <span style={{ fontSize: 24 }}>✨</span>
              <span style={{ fontSize: 17, fontWeight: 600, color: 'var(--blue-400)' }}>
                Release to add image{stagedFiles.length ? 's' : ''}
              </span>
            </motion.div>
          )}
        </AnimatePresence>

        {hasImageIntake && (
          <div style={{ display: 'flex', gap: 8, overflowX: 'auto', paddingBottom: 2, position: 'relative', zIndex: 2 }}>
              {stagedFiles.map((file, index) => {
                const isSelected = selectedImageIndices.includes(index);
                return (
                  <div
                    key={`${file.name}-${file.size}-${file.lastModified}`}
                    onClick={() => {
                      setSelectedImageIndices(prev =>
                        prev.includes(index) ? prev.filter(i => i !== index) : [...prev, index]
                      );
                    }}
                    onContextMenu={e => {
                      e.preventDefault();
                      e.stopPropagation();
                      setSelectedImageIndices([index]);
                      const menuWidth = 175;
                      const menuHeight = 150;
                      const x = Math.max(10, Math.min(e.clientX, window.innerWidth - menuWidth - 10));
                      const y = Math.max(10, Math.min(e.clientY, window.innerHeight - menuHeight - 10));
                      setPasteMenu({ x, y });
                    }}
                    style={{
                      width: 72,
                      height: 72,
                      borderRadius: 10,
                      overflow: 'hidden',
                      position: 'relative',
                      flex: '0 0 auto',
                      background: 'rgba(255,255,255,0.04)',
                      border: isSelected ? '2px solid var(--blue-400)' : '1px solid var(--border)',
                      boxShadow: isSelected ? '0 0 14px rgba(59, 130, 246, 0.6)' : 'none',
                      cursor: 'pointer',
                      transition: 'border-color 0.15s ease, box-shadow 0.15s ease',
                    }}
                  >
                    {stagedPreviews[index]
                      ? <img src={stagedPreviews[index]} alt={file.name} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                      : <div aria-label={`Preparing ${file.name}`} style={{ width: '100%', height: '100%', background: 'rgba(255,255,255,.04)' }} />}
                    <button
                      type="button"
                      aria-label={`Remove ${file.name}`}
                      disabled={isGeneratingConcept}
                      onClick={e => {
                        e.stopPropagation();
                        setStagedPreviews([]);
                        setSelectedImageIndices(prev => prev.filter(i => i !== index));
                        setStagedFiles(previous => previous.filter((_, itemIndex) => itemIndex !== index));
                      }}
                      style={{
                        position: 'absolute', top: 3, right: 3, width: 20, height: 20, borderRadius: '50%',
                        border: '1px solid rgba(255,255,255,0.22)', background: 'rgba(5,5,10,0.78)', color: '#fff',
                        display: 'grid', placeItems: 'center', padding: 0, cursor: 'pointer', lineHeight: 1,
                      }}
                    >×</button>
                  </div>
                );
              })}
          </div>
        )}

        {/* Textarea Input Area - Vertically Centered */}
        <div style={{ flex: 1, display: hasImageIntake ? 'none' : 'flex', flexDirection: 'column', justifyContent: 'center', minHeight: 48 }}>
          <div style={{ position: 'relative', width: '100%' }}>
            <textarea
              ref={textareaRef}
              value={prompt}
              onChange={e => setPrompt(e.target.value)}
              onFocus={() => setIsFocused(true)}
              onBlur={() => setIsFocused(false)}
              onKeyDown={handleKeyDown}
              disabled={isGeneratingConcept}
              placeholder={
                isGeneratingConcept
                  ? "Synthesizing isolated 2D concept with diffusion…"
                  : batchSelected
                  ? "One picture, one model.\nChoose images or a folder in Batch processing…"
                  : isFocused
                  ? ""
                  : "Drop a photo or type a prompt to create a 3D mesh…"
              }
              rows={2}
              style={{
                width: '100%',
                display: 'block',
                background: 'transparent',
                border: 'none',
                outline: 'none',
                color: 'var(--text-primary)',
                fontFamily: 'inherit',
                fontSize: 15,
                lineHeight: 1.45,
                resize: 'none',
                padding: 0,
                margin: 0,
                opacity: isGeneratingConcept ? 0.6 : 1,
                position: 'relative',
                zIndex: 2,
              }}
            />

            {/* Typewriter Animated Suggestion with Tab Key Badge */}
            {!batchSelected && isFocused && !hasText && !isGeneratingConcept && (
              <div
                style={{
                  position: 'absolute',
                  top: 0,
                  left: 0,
                  right: 0,
                  pointerEvents: 'none',
                  userSelect: 'none',
                  fontSize: 15,
                  lineHeight: 1.45,
                  fontFamily: 'inherit',
                  color: 'rgba(148, 163, 184, 0.65)',
                  zIndex: 1,
                  whiteSpace: 'pre-wrap',
                  wordBreak: 'break-word',
                }}
              >
                <span>{typedText}</span>
                {/* Muted Keycap Tab Badge */}
                {typedText.length > 0 && (
                  <span
                    onClick={() => setPrompt(PROMPT_IDEAS[ideaIndex])}
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      padding: '1px 6px',
                      borderRadius: 4,
                      background: 'rgba(255, 255, 255, 0.07)',
                      border: '1px solid rgba(255, 255, 255, 0.14)',
                      boxShadow: '0 1px 2px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.08)',
                      fontSize: 10.5,
                      fontWeight: 600,
                      letterSpacing: '0.03em',
                      color: 'var(--text-muted)',
                      pointerEvents: 'auto',
                      cursor: 'pointer',
                      verticalAlign: '1px',
                      marginLeft: 6,
                      lineHeight: '14px',
                      transition: 'all 0.15s ease',
                    }}
                    onMouseEnter={e => {
                      e.currentTarget.style.background = 'rgba(59, 130, 246, 0.16)';
                      e.currentTarget.style.borderColor = 'rgba(96, 165, 250, 0.35)';
                      e.currentTarget.style.color = 'var(--text-primary)';
                    }}
                    onMouseLeave={e => {
                      e.currentTarget.style.background = 'rgba(255, 255, 255, 0.07)';
                      e.currentTarget.style.borderColor = 'rgba(255, 255, 255, 0.14)';
                      e.currentTarget.style.color = 'var(--text-muted)';
                    }}
                    title="Press Tab or click to insert this prompt idea"
                  >
                    Tab
                  </span>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Bottom Action Bar */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          marginTop: 'auto',
          position: 'relative',
          zIndex: 50, // Higher than the SVG gradient border (zIndex: 15) so tooltips render completely on top
        }}>
          {/* Shared appearance and motion keep the composer actions consistent. */}
          <div ref={addMenuRef} style={{ display: 'flex', alignItems: 'center', gap: 4, position: 'relative' }}>
            {(['add', 'plug'] as const).map(action => {
              const isOpen = activeActionMenu === action;
              const isBatchPill = action === 'plug' && batchSelected;
              const label = action === 'add' ? 'Add images' : 'Connections';
              const options: { label: string; multiple?: boolean; phone?: boolean; batch?: boolean; icon: React.ComponentProps<typeof ConnectionIcon>['variant'] }[] = action === 'add'
                ? [
                    { label: 'Pick an image', multiple: false, icon: 'image' },
                    { label: 'Send from phone', phone: true, icon: 'phone' },
                  ]
                : [
                    { label: 'Batch processing', batch: true, icon: 'batch' },
                    { label: 'Multiple image generation', multiple: true, icon: 'images' },
                    { label: 'Placeholder 3', icon: 'layers' },
                  ];
              return (
                <div key={action} style={{
                  position: 'relative',
                  display: 'flex',
                  alignItems: 'center',
                  flexShrink: 0,
                  borderRadius: 999,
                  background: isBatchPill ? 'rgba(59, 130, 246, 0.12)' : undefined,
                  boxShadow: isBatchPill ? 'inset 0 0 0 1px rgba(96, 165, 250, 0.35)' : undefined,
                }}>
                  {isOpen && (
                    <div
                      role="menu"
                      aria-label={label}
                      style={{
                        position: 'absolute',
                        left: 0,
                        bottom: 44,
                        minWidth: 210,
                        padding: 4,
                        borderRadius: 8,
                        background: 'var(--popup-glass-background)',
                        backdropFilter: 'var(--popup-glass-filter)',
                        WebkitBackdropFilter: 'var(--popup-glass-filter)',
                        border: 'var(--popup-glass-border)',
                        boxShadow: 'var(--popup-glass-shadow)',
                        zIndex: 1000,
                        display: 'flex',
                        flexDirection: 'column',
                        gap: 2,
                      }}
                    >
                      {options.map((option) => (
                        <button
                          key={option.label}
                          type="button"
                          role={option.batch ? 'menuitemcheckbox' : 'menuitem'}
                          aria-checked={option.batch ? batchSelected : undefined}
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: 9,
                            width: '100%',
                            height: 32,
                            padding: '0 12px',
                            background: option.batch && batchSelected ? 'rgba(59, 130, 246, 0.12)' : 'transparent',
                            border: 'none',
                            borderRadius: 5,
                            color: 'var(--text-primary)',
                            fontSize: 13,
                            fontWeight: 500,
                            cursor: 'pointer',
                            textAlign: 'left',
                            whiteSpace: 'nowrap',
                            outline: 'none',
                            transition: 'background 0.12s ease, color 0.12s ease',
                            boxSizing: 'border-box',
                          }}
                          onMouseEnter={(e) => {
                            e.currentTarget.style.background = 'rgba(59, 130, 246, 0.12)';
                            e.currentTarget.style.color = '#FFFFFF';
                          }}
                          onMouseLeave={(e) => {
                            e.currentTarget.style.background = option.batch && batchSelected ? 'rgba(59, 130, 246, 0.12)' : 'transparent';
                            e.currentTarget.style.color = 'var(--text-primary)';
                          }}
                          onClick={() => {
                            setActiveActionMenu(null);
                            if (option.batch) {
                              // The menu item unmounts; give the dialog a lasting focus return target.
                              connectionsButtonRef.current?.focus();
                              onOpenBatch?.();
                              return;
                            }
                            if (action === 'plug' && option.multiple === undefined) return;
                            if (option.phone) {
                              phonePanelRef.current?.open();
                            } else if (fileInputRef.current) {
                              fileInputRef.current.multiple = Boolean(option.multiple);
                              fileInputRef.current.click();
                            }
                          }}
                        >
                          <ConnectionIcon variant={option.icon} />
                          {option.label}
                          {option.batch && batchSelected && <span aria-hidden="true" style={{ marginLeft: 'auto', paddingLeft: 16, color: '#93C5FD' }}>✓</span>}
                        </button>
                      ))}
                    </div>
                  )}
                  <button
                    ref={action === 'plug' ? connectionsButtonRef : undefined}
                    type="button"
                    aria-label={isBatchPill ? 'Open Batch processing' : label}
                    aria-haspopup={isBatchPill ? 'dialog' : 'menu'}
                    aria-expanded={isBatchPill ? undefined : isOpen}
                    onClick={() => {
                      if (isBatchPill) {
                        setActiveActionMenu(null);
                        onOpenBatch?.();
                      } else {
                        setActiveActionMenu(previous => previous === action ? null : action);
                      }
                    }}
                    data-tooltip={isBatchPill ? 'Open Batch processing' : action === 'add' ? 'Choose image' : 'Connections'}
                    data-tooltip-align="left"
                    style={{
                      position: 'relative',
                      zIndex: 60,
                      width: isBatchPill ? 'auto' : 36,
                      height: 36,
                      borderRadius: isBatchPill ? 0 : '50%',
                      background: !isBatchPill && isOpen ? 'rgba(100, 116, 139, 0.25)' : 'transparent',
                      border: isBatchPill ? 'none' : `1px solid ${isOpen ? 'rgba(148, 163, 184, 0.28)' : 'transparent'}`,
                      outline: 'none',
                      boxShadow: !isBatchPill && isOpen ? '0 0 10px rgba(59, 130, 246, 0.15)' : 'none',
                      color: isOpen || isBatchPill ? '#93C5FD' : 'var(--text-muted)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      cursor: 'pointer',
                      transition: isBatchPill ? 'none' : 'all 0.2s cubic-bezier(0.4, 0, 0.2, 1)',
                      transform: isBatchPill ? 'none' : undefined,
                      padding: isBatchPill ? '0 5px 0 10px' : 0,
                      gap: 7,
                      whiteSpace: 'nowrap',
                      fontSize: 13,
                      fontWeight: 500,
                    }}
                    onMouseEnter={isBatchPill ? undefined : e => {
                      e.currentTarget.style.color = '#93C5FD';
                      e.currentTarget.style.background = 'rgba(100, 116, 139, 0.22)';
                      e.currentTarget.style.borderColor = 'rgba(148, 163, 184, 0.28)';
                      e.currentTarget.style.boxShadow = '0 0 10px rgba(59, 130, 246, 0.15)';
                      e.currentTarget.style.transform = 'scale(1.05)';
                    }}
                    onMouseLeave={isBatchPill ? undefined : e => {
                      if (!isOpen) {
                        e.currentTarget.style.color = isBatchPill ? '#93C5FD' : 'var(--text-muted)';
                        e.currentTarget.style.background = 'transparent';
                        e.currentTarget.style.borderColor = 'transparent';
                        e.currentTarget.style.boxShadow = 'none';
                      }
                      e.currentTarget.style.transform = 'scale(1)';
                    }}
                  >
                    {action === 'add' ? (
                      <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
                        <line x1="12" y1="5" x2="12" y2="19" />
                        <line x1="5" y1="12" x2="19" y2="12" />
                      </svg>
                    ) : isBatchPill ? <ConnectionIcon variant="batch" /> : (
                      <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
                        <path d="M8 3v5m8-5v5M6 8h12v3a6 6 0 0 1-12 0V8Zm6 9v4" />
                      </svg>
                    )}
                    {isBatchPill && <span>Batch processing</span>}
                  </button>
                  {isBatchPill && (
                    <button
                      key="batch-clear-selection"
                      type="button"
                      aria-label="Clear Batch processing selection"
                      onClick={() => {
                        setActiveActionMenu(null);
                        connectionsButtonRef.current?.focus();
                        onClearBatch?.();
                      }}
                      style={{
                        height: 36,
                        width: 30,
                        display: 'grid',
                        placeItems: 'center',
                        padding: 0,
                        borderWidth: 0,
                        borderStyle: 'none',
                        borderColor: 'transparent',
                        borderRadius: 0,
                        background: 'transparent',
                        color: '#93C5FD',
                        cursor: 'pointer',
                      }}
                    >
                      <svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round"><path d="m5 5 14 14M5 19 19 5" /></svg>
                    </button>
                  )}
                </div>
              );
            })}
          </div>

          {/* Right: Consolidated Model Selector (with Instructions > View) + Circular CTA button */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, position: 'relative', zIndex: 60 }}>
            <ModelPicker
              intakeMode={stagedFiles.length >= 2 ? 'multi' : 'single'}
              selectedModelId={stagedFiles.length >= 2 ? multiViewModelId : selectedModelId}
              onSelectModel={stagedFiles.length >= 2 ? handleSelectMultiViewModel : handleSelectModel}
              viewMode={viewMode}
              onSelectViewMode={handleSelectViewMode}
              disabled={isGeneratingConcept}
            />

            <button
              type="button"
              onClick={hasImageIntake ? handleContinueImages : handleSubmitPrompt}
              disabled={!hasAction || isGeneratingConcept || pendingIntake > 0}
              data-tooltip={
                isGeneratingConcept
                  ? "Generating concept…"
                  : stagedFiles.length === 1
                  ? "Continue with standard Hunyuan"
                  : stagedFiles.length > 1
                  ? "Reconstruct from unordered photos"
                  : hasText
                  ? "Generate concept (Enter)"
                  : "Enter prompt or upload image"
              }
              data-tooltip-align="right"
              style={{
                position: 'relative',
                zIndex: 60,
                width: 36,
                height: 36,
                borderRadius: '50%',
                background: hasAction
                  ? 'linear-gradient(135deg, var(--blue-500), var(--violet-500))'
                  : 'rgba(255, 255, 255, 0.05)',
                border: hasAction ? 'none' : '1px solid rgba(255, 255, 255, 0.08)',
                color: hasAction ? '#fff' : 'var(--text-dim)',
                boxShadow: hasAction ? 'var(--glow-blue)' : 'none',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: isGeneratingConcept ? 'wait' : hasText || hasStagedImages ? 'pointer' : 'default',
                opacity: hasAction ? 1 : 0.38,
                transition: 'all 0.22s cubic-bezier(0.4, 0, 0.2, 1)',
                padding: 0,
              }}
              onMouseEnter={e => {
                if ((hasText || hasStagedImages) && !isGeneratingConcept) {
                  e.currentTarget.style.transform = 'translateY(-1px) scale(1.06)';
                  e.currentTarget.style.boxShadow = '0 0 20px rgba(59, 130, 246, 0.8), 0 0 45px rgba(59, 130, 246, 0.4)';
                }
              }}
              onMouseLeave={e => {
                if ((hasText || hasStagedImages) && !isGeneratingConcept) {
                  e.currentTarget.style.transform = 'translateY(0) scale(1)';
                  e.currentTarget.style.boxShadow = 'var(--glow-blue)';
                }
              }}
            >
              {isGeneratingConcept ? (
                <motion.span
                  animate={{ rotate: 360 }}
                  transition={{ repeat: Infinity, duration: 1, ease: 'linear' }}
                  style={{ display: 'inline-block', lineHeight: 1, fontSize: 16 }}
                >
                  ⟳
                </motion.span>
              ) : (
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                  <line x1="5" y1="12" x2="19" y2="12" />
                  <polyline points="12 5 19 12 12 19" />
                </svg>
              )}
            </button>
          </div>
        </div>
      </motion.div>

      {intakeError && <div role="alert" style={{ marginTop: 12, color: 'var(--red-400)', fontSize: 12 }}>{intakeError}</div>}
      <div style={{ marginTop: 24, position: 'relative' }}>
        <GenieLinkPanel
          ref={phonePanelRef}
          disabled={isGeneratingConcept}
          onImagesReceived={stageImages}
        />
      </div>
      {pasteMenu && (
        <div
          role="menu"
          aria-label="Omnibox edit menu"
          onPointerDown={event => event.stopPropagation()}
          onMouseDown={event => event.preventDefault()}
          style={{
            position: 'fixed',
            left: pasteMenu.x,
            top: pasteMenu.y,
            zIndex: 10000,
            padding: 4,
            width: 175,
            borderRadius: 8,
            background: 'var(--bg-panel)',
            border: '1px solid var(--border)',
            boxShadow: '0 12px 32px rgba(0, 0, 0, 0.7), 0 2px 8px rgba(0, 0, 0, 0.4)',
            backdropFilter: 'blur(16px)',
            WebkitBackdropFilter: 'blur(16px)',
            display: 'flex',
            flexDirection: 'column',
            gap: 2,
            userSelect: 'none',
          }}
        >
          {[
            { label: 'Cut', shortcut: 'Ctrl+X', enabled: !isGeneratingConcept && (prompt.trim().length > 0 || stagedFiles.length > 0), action: () => void handleCut() },
            { label: 'Copy', shortcut: 'Ctrl+C', enabled: !isGeneratingConcept && (prompt.trim().length > 0 || stagedFiles.length > 0), action: () => void handleCopy() },
            { label: 'Paste', shortcut: 'Ctrl+V', enabled: !isGeneratingConcept, action: () => void pasteFromMouse() },
            { label: 'Select All', shortcut: 'Ctrl+A', enabled: !isGeneratingConcept && (prompt.trim().length > 0 || stagedFiles.length > 0), action: handleSelectAll },
          ].map(({ label, shortcut, enabled, action }) => (
            <button
              key={label}
              type="button"
              role="menuitem"
              disabled={!enabled}
              onClick={action}
              onMouseEnter={e => {
                if (enabled) {
                  e.currentTarget.style.background = 'rgba(59, 130, 246, 0.15)';
                  e.currentTarget.style.color = '#FFFFFF';
                }
              }}
              onMouseLeave={e => {
                e.currentTarget.style.background = 'transparent';
                e.currentTarget.style.color = enabled ? 'var(--text-primary)' : 'var(--text-dim)';
              }}
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                width: '100%',
                height: 32,
                padding: '0 10px',
                background: 'transparent',
                border: 'none',
                borderRadius: 6,
                color: enabled ? 'var(--text-primary)' : 'var(--text-dim)',
                fontSize: 13,
                fontWeight: 500,
                cursor: enabled ? 'pointer' : 'default',
                opacity: enabled ? 1 : 0.38,
                outline: 'none',
                transition: 'background 0.12s ease, color 0.12s ease',
                boxSizing: 'border-box',
              }}
            >
              <span>{label}</span>
              <span style={{ color: 'var(--text-dim)', fontSize: 11.5, letterSpacing: '0.02em', opacity: 0.85 }}>
                {shortcut}
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
};
