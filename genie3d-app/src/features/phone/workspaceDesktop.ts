import type { WorkspaceAssetReply, WorkspaceCommand, WorkspaceReply, WorkspaceSnapshot, WorkspaceDownload, WorkspaceView } from './workspaceProtocol.ts';
export interface WorkspaceOwner { screen?: string; priority?: number; authority?: object; view: WorkspaceView; edit?: (field: string, value: unknown) => void | Promise<void>; act?: (id: string, value: unknown) => void | Promise<void> }
// One live desktop stage owner. No alternate copy of the generation pipeline.
export class CompanionWorkspace {
  private download?: { meta: WorkspaceDownload; blob: Blob; valid: () => boolean; expires: number };
  async prepareDownload(blob: Blob, name: string, valid: () => boolean) {
    if (!blob.size || blob.size > 32 * 1024 * 1024) throw new Error('Phone GLB downloads support up to 32 MiB. Save this larger result on desktop.');
    const bytes = new Uint8Array(await crypto.subtle.digest('SHA-256', await blob.arrayBuffer()));
    if (!valid()) throw new Error('The desktop result changed. Review it before preparing another download.');
    const meta = { id: crypto.randomUUID(), name: name.replace(/[<>:"/\\|?*\x00-\x1f]/g, '_').slice(0, 128), size: blob.size, sha256: Array.from(bytes, value => value.toString(16).padStart(2, '0')).join('') };
    this.download = { meta, blob, valid, expires: Date.now() + 300000 }; this.revision++;
  }
  private projectOpen?: (path: string) => Promise<void>;
  setProjectOpen(handler: (path: string) => Promise<void>) { this.projectOpen = handler; return () => { if (this.projectOpen === handler) this.projectOpen = undefined; }; }
  async openProject(path: string) { if (!this.projectOpen) throw new Error('Desktop project navigation is unavailable.'); await this.projectOpen(path); }
  private resultNavigation?: (id?: string) => Promise<void>;
  setResultNavigation(handler: (id?: string) => Promise<void>) { this.resultNavigation = handler; return () => { if (this.resultNavigation === handler) this.resultNavigation = undefined; }; }
  async navigateResult(id?: string) { if (!this.resultNavigation) throw new Error('Wait for the desktop viewer to finish loading.'); await this.resultNavigation(id); }
  private epoch = crypto.randomUUID();
  private revision = 0;
  private owner: WorkspaceOwner | null = null;
  private owners = new Map<symbol, WorkspaceOwner>();
  private defaultOwner = Symbol('default');
  private context: { job?: WorkspaceSnapshot['job']; notice?: string; view?: string } = {};
  setContext(value: { job?: WorkspaceSnapshot['job']; notice?: string; view?: string }) { if (JSON.stringify(value) !== JSON.stringify(this.context)) { this.context = value; this.revision++; this.reconcileOwner(); } }
  private authority?: object;
  private reviewedAuthority?: object;
  private signature = '';
  private reviewSignature = '';
  private busy = false;
  private unconfirmedSubmission = false;
  private unknownSubmission = false;
  beginSubmission() { if (this.busy) this.unconfirmedSubmission = true; }
  confirmSubmission() { this.unconfirmedSubmission = false; }
  clearSubmissionGuard() { this.unknownSubmission = false; this.unconfirmedSubmission = false; this.revision++; }
  private generationAction(id: string, view: WorkspaceView) { return id === 'generate' || id === 'reroll' || id === 'start' || (id === 'continue' && !view.inputs.length); }
  private reviewed = '';
  assertReviewed() { if (this.busy && this.reviewed !== this.reviewSignature || (this.busy && this.reviewedAuthority !== this.authority)) throw new Error('Desktop inputs or settings changed before submission. Refresh and review again.'); }
  private operations = new Map<string, { fingerprint: string; result: Promise<WorkspaceReply>; settled: boolean }>();
  private operationMessages = new Map<string, string>();
  // Long actions must not occupy the ordered DataChannel request queue: heartbeats,
  // authoritative reads and cancellation remain available while desktop work runs.
  async dispatch(device: string, command: WorkspaceCommand): Promise<WorkspaceReply | WorkspaceAssetReply> {
    const work = this.command(device, command);
    if (command.type !== 'workspace_action') return work;
    const entry = this.operations.get(`${device}:${command.operationId}`);
    if (!entry || entry.settled) return work;
    void work.catch(() => {}); // The recorded operation outcome is surfaced by the next workspace read.
    return { ...this.reply(device), pending: true };
  }
  private assets = new Map<string, () => Promise<Blob>>();
  private previews = new Map<string, { source: Blob | string; read: () => Promise<Blob> }>();
  preview(id: string, source: Blob | string) {
    if (this.previews.get(id)?.source !== source) {
      let cached: Promise<Blob> | undefined;
      const read = () => cached ??= workspaceThumbnail(source).catch(error => { cached = undefined; throw error; });
      this.previews.set(id, { source, read });
      if (this.previews.size > 120) this.previews.delete(this.previews.keys().next().value!);
      this.asset(id, read);
    }
    return id;
  }
  private files = new WeakMap<Blob, string>();
  private received = new Map<string, { id: string; name: string; file: File; device: string }>();
  private stageReceived?: (file: File) => Promise<void> | void;
  fileId(file: Blob): string { let id = this.files.get(file); if (!id) { id = crypto.randomUUID(); this.files.set(file, id); } return id; }
  asset(id: string, read: () => Promise<Blob>) { this.assets.set(id, read); if (this.assets.size > 160) this.assets.delete(this.assets.keys().next().value!); return id; }
  receive(device: string, transfer: string, file: File) { this.revision++; this.received.set(`${device}:${transfer}`, { id: transfer, name: file.name, file, device }); while (this.received.size > 40 || [...this.received.values()].reduce((size, photo) => size + photo.file.size, 0) > 64 * 1024 * 1024) this.received.delete(this.received.keys().next().value!); }
  setIntake(handler: (file: File) => Promise<void> | void) { this.stageReceived = handler; return () => { if (this.stageReceived === handler) this.stageReceived = undefined; }; }
  publish(owner: WorkspaceOwner, key = this.defaultOwner) { this.owners.set(key, owner); this.reconcileOwner(); }
  clear(key: symbol) { if (this.owners.delete(key)) this.reconcileOwner(); }
  private reconcileOwner() {
    let owner: WorkspaceOwner | null = null;
    for (const candidate of this.owners.values()) {
      if (candidate.screen && this.context.view && candidate.screen !== this.context.view) continue;
      if (!owner || (candidate.priority ?? 0) >= (owner.priority ?? 0)) owner = candidate;
    }
    const signature = owner ? JSON.stringify(owner.view) : '';
    if (signature !== this.signature || owner?.authority !== this.authority) { this.signature = signature; this.revision++; }
    this.reviewSignature = owner ? JSON.stringify({ project: owner.view.project, mode: owner.view.mode, stage: owner.view.stage, prompt: owner.view.prompt, inputs: owner.view.inputs.map(input => [input.id, input.selected, input.preview, input.order]), fields: owner.view.fields.map(field => [field.id, field.value]) }) : '';
    this.authority = owner?.authority; this.owner = owner;
  }
  snapshot(): WorkspaceSnapshot {
    const view = this.owner?.view ?? { project: '', mode: '', stage: 'Unavailable', prompt: '', inputs: [], fields: [], actions: [], notice: 'Open a supported workspace on the desktop.' };
    const actions = view.actions.map(action => this.unknownSubmission && this.generationAction(action.id, view) ? { ...action, enabled: false, reason: 'Submission status unknown. Check the desktop before starting another job.' } : action);
    return structuredClone({ ...view, actions, download: this.download && this.download.expires > Date.now() && this.download.valid() ? this.download.meta : undefined, job: view.job || this.context.job, notice: [view.notice, this.context.notice].filter(Boolean).join(' '), protocol: 1, revision: `${this.epoch}:${this.revision}`, busy: this.busy });
  }
  async command(device: string, command: WorkspaceCommand): Promise<WorkspaceReply | WorkspaceAssetReply> {
    if (command.type === 'workspace_get') return this.reply(device);
    if (command.type === 'workspace_download') {
      const file = this.download;
      if (!file || command.asset !== file.meta.id || file.expires <= Date.now() || !file.valid()) throw new Error('Download expired or desktop result changed. Prepare it again.');
      if (!Number.isSafeInteger(command.offset) || command.offset! < 0 || command.offset! >= file.blob.size) throw new Error('Invalid download offset.');
      const bytes = new Uint8Array(await file.blob.slice(command.offset, command.offset! + 24576).arrayBuffer());
      let binary = ''; for (const byte of bytes) binary += String.fromCharCode(byte);
      return { asset: { bytes: btoa(binary), offset: command.offset!, total: file.blob.size, mime: 'model/gltf-binary' } };
    }
    if (command.type === 'workspace_asset') {
      const asset = command.asset && this.assets.get(command.asset);
      if (!asset || !Number.isSafeInteger(command.offset) || command.offset! < 0) throw new Error('Preview is no longer available. Refresh the workspace.');
      const blob = await asset();
      if (blob.size > 256 * 1024) throw new Error('Preview exceeds the mobile size limit.');
      const offset = command.offset!;
      if (offset > blob.size) throw new Error('Invalid preview offset.');
      const bytes = new Uint8Array(await blob.slice(offset, offset + 12288).arrayBuffer());
      let binary = ''; for (const byte of bytes) binary += String.fromCharCode(byte);
      return { asset: { bytes: btoa(binary), offset, total: blob.size, mime: blob.type } };
    }
    const operation = command.operationId;
    if (!operation || !/^[a-zA-Z0-9-]{16,80}$/.test(operation)) throw new Error('A unique workspace operation is required.');
    const key = `${device}:${operation}`, fingerprint = JSON.stringify(command);
    const previous = this.operations.get(key);
    if (previous) { if (previous.fingerprint !== fingerprint) throw new Error('Operation ID was reused for different changes.'); return previous.result; }
    if (this.operations.size >= 512) this.operations.delete(this.operations.keys().next().value!); // Evicted retries still carry a consumed revision and cannot execute again.
    if (command.revision !== this.snapshot().revision || this.busy) return { ...this.reply(device), conflict: true, message: 'The desktop workspace changed. Review the refreshed state before continuing.' };
    if (command.type === 'workspace_action') {
      const view = this.owner?.view;
      const selected = view?.inputs.filter(input => input.selected).map(input => input.id);
      if (JSON.stringify(selected) !== JSON.stringify(command.selectedIds)) return { ...this.reply(device), conflict: true, message: 'Selected inputs changed. Review them again.' };
      const action = view?.actions.find(action => action.id === command.action);
      if (!action?.enabled || !this.owner?.act) throw new Error(action?.reason || 'This action is unavailable.');
      if (this.unknownSubmission && this.generationAction(action.id, view!)) throw new Error('Submission status unknown. Check desktop before starting another generation.');
    }
    // Reserve BEFORE invoking the owner or awaiting. Another phone cannot overwrite this edit/start.
    this.busy = true; this.reviewed = this.reviewSignature; this.reviewedAuthority = this.authority; this.revision++;
    const result = Promise.resolve().then(async () => {
      this.assertReviewed();
      const owner = this.owner;
      if (!owner) throw new Error('The desktop workspace is not available.');
      if (command.type === 'workspace_edit') {
        if (command.field === 'stage_received') {
          const photo = this.received.get(`${device}:${String(command.value)}`);
          if (!photo || !this.stageReceived || owner.view.stage !== 'Input') throw new Error('Return the desktop to its input workspace before staging this photo.');
          await this.stageReceived(photo.file);
        } else {
          const field = owner.view.fields.find(field => field.id === command.field);
          if (command.field !== 'prompt' && !field) throw new Error('This setting is not editable in this stage.');
          if (field) {
            if (typeof command.value === 'string' && command.value.length > 4000) throw new Error('Use text up to 4,000 characters.');
            if (field.readOnly) throw new Error('This setting is read only.');
            if (typeof command.value !== typeof field.value || (typeof command.value === 'number' && (!Number.isFinite(command.value) || command.value < (field.min ?? -Infinity) || command.value > (field.max ?? Infinity)))) throw new Error('Setting is outside the desktop limits.');
            if (typeof command.value === 'number' && field.step && Math.abs((command.value - (field.min ?? 0)) / field.step - Math.round((command.value - (field.min ?? 0)) / field.step)) > 0.00001) throw new Error('Choose a supported setting increment.');
            if (field.options && !field.options.some(option => option.id === command.value)) throw new Error('Choose an available desktop option.');
          }
          if (command.field === 'prompt' && (typeof command.value !== 'string' || command.value.length > 4000)) throw new Error('Use a prompt up to 4,000 characters.');
          if (!owner.edit) throw new Error('This workspace is read only.');
          await owner.edit(command.field!, command.value);
        }
      } else if (command.type === 'workspace_action') {
        const selected = owner.view.inputs.filter(input => input.selected).map(input => input.id);
        if (JSON.stringify(selected) !== JSON.stringify(command.selectedIds)) return { ...this.reply(device), conflict: true, message: 'Selected inputs changed. Review them again.' };
        const action = owner.view.actions.find(action => action.id === command.action);
        if (action && this.unknownSubmission && this.generationAction(action.id, owner.view)) throw new Error('Submission status unknown. Check desktop and open a new workspace before another generation.');
        if (!action?.enabled || !owner.act) throw new Error(action?.reason || 'This action is unavailable.');
        await owner.act(action.id, command.value);
      } else throw new Error('Unsupported workspace operation.');
      await new Promise(resolve => setTimeout(resolve, 0));
      return this.reply(device);
    }).finally(() => { if (this.unconfirmedSubmission) { this.unknownSubmission = true; this.unconfirmedSubmission = false; this.revision++; } this.busy = false; this.reviewed = ''; this.revision++; }).then(reply => ({ ...reply, workspace: { ...this.reply(device).workspace, busy: false } }));
    const entry = { fingerprint, result, settled: false };
    this.operations.set(key, entry);
    void result.then(() => { entry.settled = true; this.operationMessages.delete(device); }, error => { entry.settled = true; this.operationMessages.set(device, error instanceof Error ? error.message : 'Desktop operation failed.'); this.revision++; });
    return result;
  }
  private reply(device: string): WorkspaceReply {
    const workspace = this.snapshot();
    const outcome = this.operationMessages.get(device);
    if (outcome) workspace.notice = [workspace.notice, outcome].filter(Boolean).join(' ');
    const photos = [...this.received.values()].filter(photo => photo.device === device);
    for (const photo of photos) if (workspace.stage === 'Input' && !workspace.inputs.some(input => input.id === this.fileId(photo.file))) workspace.inputs.push({ id: photo.id, name: photo.name, selected: false, role: 'received', order: workspace.inputs.length, preview: this.preview(photo.id, photo.file) });
    if (new TextEncoder().encode(JSON.stringify(workspace)).length > 32768) throw new Error('This workspace exceeds the mobile message limit. Review fewer items on desktop.');
    return { workspace };
  }
}
export const companionWorkspace = new CompanionWorkspace();

// Only thumbnails cross the workspace channel, never arbitrary filesystem URLs.
export async function workspaceThumbnail(source: Blob | string): Promise<Blob> {
  const blob = typeof source === 'string' ? await fetch(source).then(response => { if (!response.ok) throw new Error('Preview unavailable.'); return response.blob(); }) : source;
  const image = await createImageBitmap(blob);
  try {
    const scale = Math.min(1, 480 / Math.max(image.width, image.height));
    const canvas = document.createElement('canvas'); canvas.width = Math.max(1, Math.round(image.width * scale)); canvas.height = Math.max(1, Math.round(image.height * scale));
    const context = canvas.getContext('2d'); if (!context) throw new Error('Preview unavailable.');
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    return await new Promise<Blob>((resolve, reject) => canvas.toBlob(value => value ? resolve(value) : reject(new Error('Preview unavailable.')), 'image/webp', 0.75));
  } finally { image.close(); }
}

export function workspaceHistory<T extends { id: string }>(items: T[], selected: string | null, limit = 40): T[] {
  const visible = new Set(items.slice(-(limit - 1)).map(item => item.id));
  if (selected) visible.add(selected);
  return items.filter(item => visible.has(item.id));
}
