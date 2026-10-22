import { autoSelectSubject } from '../../components/multiImageSubjectSelection';
import type { ReviewImage } from './batchReviewModel';

async function selectBatchSubject(source: File, signal?: AbortSignal): Promise<File> {
  // Like the worker, preserve an existing PNG cutout instead of removing its
  // background twice. Inspection is bounded and the full bitmap closes here.
  if (source.type === 'image/png') {
    const bitmap = await createImageBitmap(source);
    try {
      const canvas = document.createElement('canvas');
      const scale = Math.min(1, 256 / Math.max(bitmap.width, bitmap.height));
      canvas.width = Math.max(1, Math.round(bitmap.width * scale));
      canvas.height = Math.max(1, Math.round(bitmap.height * scale));
      const context = canvas.getContext('2d');
      if (context) {
        context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
        const pixels = context.getImageData(0, 0, canvas.width, canvas.height).data;
        let transparent = false, visible = false;
        for (let i = 3; i < pixels.length; i += 4) { transparent ||= pixels[i] < 255; visible ||= pixels[i] > 0; }
        if (transparent && visible) return source;
      }
    } finally { bitmap.close(); }
  }
  signal?.throwIfAborted();
  return autoSelectSubject(source, signal);
}

/** One transient cutout at a time; retained Files reference OPFS disk snapshots. */
export class BatchSubjectPreparation {
  private images: ReviewImage[] = [];
  private enabled = false;
  private disposed = false;
  private blocked = false;
  private running: Promise<void> | null = null;
  private pumping = false;
  private finished = new Set<string>();
  private controller = new AbortController();
  private root?: FileSystemDirectoryHandle;
  private directory?: FileSystemDirectoryHandle;
  private id: string;
  private update: (id: string, patch: Partial<ReviewImage>) => void;
  private select: typeof autoSelectSubject;
  private save: (id: string, file: File) => Promise<File>;
  constructor(id: string, update: (id: string, patch: Partial<ReviewImage>) => void,
    select = selectBatchSubject, save?: (id: string, file: File) => Promise<File>) {
    this.id = id; this.update = update; this.select = select;
    this.save = save ?? (async (id, file) => {
      this.root ??= await navigator.storage.getDirectory();
      this.directory ??= await this.root.getDirectoryHandle(`genie-batch-${this.id}`, { create: true });
      const handle = await this.directory.getFileHandle(`${id}.png`, { create: true });
      const writable = await handle.createWritable();
      try { await writable.write(file); await writable.close(); }
      catch (error) { await writable.abort().catch(() => {}); throw error; }
      return handle.getFile();
    });
  }
  sync(images: ReviewImage[], enabled: boolean) {
    this.images = images; this.enabled = enabled;
    if (this.blocked && !images.some(image => image.included && image.selectionError?.includes('Preparation paused'))) this.blocked = false;
    this.kick();
  }
  retry(id: string) {
    this.blocked = false;
    this.finished.delete(id);
    this.images = this.images.map(image => image.id === id ? { ...image, preparedFile: undefined, selectionStatus: undefined, selectionError: undefined } : image);
    this.update(id, { preparedFile: undefined, selectionStatus: undefined, selectionError: undefined });
    this.kick();
  }
  private kick() {
    if (this.pumping || this.disposed || !this.enabled || this.blocked) return;
    this.pumping = true;
    this.running = this.run().finally(() => { this.pumping = false; this.running = null; });
  }
  private async run() {
    while (this.enabled && !this.disposed && !this.blocked) {
      const image = this.images.find(item => item.included && !item.preparedFile && item.selectionStatus !== 'error' && !this.finished.has(item.id));
      if (!image) return;
      this.finished.add(image.id);
      this.update(image.id, { selectionStatus: 'selecting', selectionError: undefined });
      try {
        const selected = await this.select(image.file, this.controller.signal);
        this.controller.signal.throwIfAborted();
        const preparedFile = await this.save(image.id, selected);
        if (!this.disposed) this.update(image.id, { preparedFile, selectionStatus: 'ready' });
      } catch (error) {
        const message = error instanceof Error ? error.message : String(error);
        this.blocked = /\b(409|429|503)\b|out of memory|memory reserve|quota|disk full/i.test(message);
        if (!this.disposed) this.update(image.id, { selectionStatus: 'error', selectionError: this.blocked ? `${message} Preparation paused; free resources, then retry.` : message });
      }
    }
  }
  async dispose() {
    this.disposed = true; this.enabled = false; this.controller.abort();
    await this.running;
    // Only this draft's private directory is removed; original inputs are untouched.
    await this.root?.removeEntry(`genie-batch-${this.id}`, { recursive: true }).catch(() => {});
  }
}
