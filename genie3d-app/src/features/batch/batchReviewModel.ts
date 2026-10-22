import { parseBatchPrompts } from './batchApi';
import type { BatchSettings } from './batchApi';

export const REVIEW_PAGE_SIZE = 48;
export const DEFAULT_BATCH_SETTINGS: BatchSettings = { steps: 40, guidance: 6, octree_res: 256, cadfit: false, generate_texture: false, concept_model: 'flux2-klein-4b' };
export interface ReviewImage { id: string; file: File; included: boolean; preparedFile?: File; selectionStatus?: 'selecting' | 'ready' | 'error'; selectionError?: string }
export interface ReviewPrompt { id: string; prompt: string; count: number }
export interface BatchReviewDraft {
  id: string; kind: 'images' | 'prompts'; name: string;
  images: ReviewImage[]; prompts: ReviewPrompt[]; selectedId: string | null;
  settings: BatchSettings; mode: 'tandem' | 'parallel'; workers: number; manualOverride: boolean;
  groupId: string | null; copyCursor: number;
}
const identity = () => crypto.randomUUID();
export function stageBatchImages(current: File[], incoming: File[]) {
  const key = (file: File) => `${file.webkitRelativePath || file.name}\u0000${file.size}\u0000${file.lastModified}`;
  const known = new Set(current.map(key));
  const valid = incoming.filter(file => /\.(png|jpe?g|webp)$/i.test(file.name) && file.size <= 32 * 1024 * 1024);
  const added = valid.filter(file => { const value = key(file); if (known.has(value)) return false; known.add(value); return true; });
  const overflow = current.length + added.length > 100000;
  return { files: [...current, ...added].slice(0, 100000), error: overflow ? 'Use at most 100,000 images.' : valid.length !== incoming.length ? 'Use PNG, JPEG or WebP images up to 32 MiB.' : '' };
}
export function reviewImages(files: File[]): ReviewImage[] {
  return files.filter(file => /\.(png|jpe?g|webp)$/i.test(file.name) && file.size <= 32 * 1024 * 1024)
    .map(file => ({ id: identity(), file, included: true }));
}
export function reviewPrompts(text: string): ReviewPrompt[] {
  return parseBatchPrompts(text).map(row => ({ ...row, id: identity() }));
}
export function createBatchReview(input: File[] | string): BatchReviewDraft {
  const images = Array.isArray(input) ? reviewImages(input) : [];
  const prompts = typeof input === 'string' ? reviewPrompts(input) : [];
  return { id: identity(), kind: typeof input === 'string' ? 'prompts' : 'images', name: 'Batch project',
    images, prompts, selectedId: images[0]?.id ?? prompts[0]?.id ?? null, settings: { ...DEFAULT_BATCH_SETTINGS },
    mode: 'tandem', workers: 2, manualOverride: false, groupId: null, copyCursor: 0 };
}
export function batchReviewCount(draft: BatchReviewDraft) {
  return draft.kind === 'images' ? draft.images.filter(item => item.included).length : draft.prompts.reduce((sum, item) => sum + item.count, 0);
}
export function validateBatchReview(draft: BatchReviewDraft): string {
  if (!draft.name.trim()) return 'Name this collection before starting.';
  const count = batchReviewCount(draft);
  if (!count) return 'Include an image or add a prompt before starting.';
  if (count > 100000) return 'Use at most 100,000 models per collection.';
  if (draft.prompts.length > 10000) return 'Use at most 10,000 prompts.';
  if (draft.kind === 'prompts' && draft.prompts.some(row => !row.prompt.trim() || row.prompt.length > 4000 || !Number.isInteger(row.count) || row.count < 1 || row.count > 10000)) return 'Each prompt needs text (up to 4,000 characters) and 1–10,000 variations.';
  if (draft.mode === 'parallel' && draft.manualOverride && (!Number.isInteger(draft.workers) || draft.workers < 1 || draft.workers > 8)) return 'Choose 1–8 workers.';
  return '';
}
