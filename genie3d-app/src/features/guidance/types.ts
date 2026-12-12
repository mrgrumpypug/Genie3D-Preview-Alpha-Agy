export type GuidanceCardVariant = 'graphic' | 'video';

export type GuidanceCardSize = 'mini' | 'normal' | 'large' | 'maxi';

export type GuidanceHeroRatio = 'compact' | 'standard' | 'square' | 'wide';

export type GuidanceThemeTone = 'cobalt' | 'lavender' | 'ocean' | 'obsidian';

export type GuidanceDismissMode = 'skippable' | 'dont_show_again' | 'timed_serious';

export type GuidanceSurface = 'drop' | 'viewport' | 'batch-review' | 'segment' | 'global';

export type GuidanceAnchorSide = 'top' | 'bottom' | 'left' | 'right';

export type GuidanceGraphicId =
  | 'welcome_pill'
  | 'upload_trio'
  | 'connected_check'
  | 'omnibox_drop'
  | 'modes_switch'
  | 'scratch_cube'
  | 'modeling_rail'
  | 'context_undo'
  | 'export_formats'
  | 'batch_grid'
  | 'serious_shield';

export type GuidancePlacement =
  | {
      kind: 'anchored';
      anchorId: string;
      preferredSide?: GuidanceAnchorSide;
      align?: 'start' | 'center' | 'end';
      offset?: number;
    }
  | {
      kind: 'banner';
      position: 'top' | 'center' | 'bottom';
      backdrop?: boolean;
    };

export interface GuidanceToggleOption {
  id: string;
  label: string;
  description?: string;
  icon?: 'awake' | 'motion' | 'guided' | 'tips';
  checked: boolean;
  onChange: (next: boolean) => void;
}

export interface GuidanceCardSpec {
  id: string;
  surface: GuidanceSurface;
  variant: GuidanceCardVariant;
  size: GuidanceCardSize;
  ratio: GuidanceHeroRatio;
  tone: GuidanceThemeTone;
  dismissMode: GuidanceDismissMode;
  placement: GuidancePlacement;
  graphicId: GuidanceGraphicId;
  /** Optional pre-rendered reference image shown inside the hero header. */
  imageSrc?: string;
  /** Optional looping MP4/WebM URL for `variant: 'video'`; falls back to placeholder graphic when unset. */
  videoSrc?: string;
  /** Seconds the monochrome circular timer runs before primary confirm unlocks for `timed_serious`. */
  timerSeconds?: number;
  eyebrow?: string;
  title: string;
  body: string;
  primaryLabel: string;
  secondaryLabel?: string;
  /** Optional interactive toggle rows (Inspiration #3). */
  toggles?: GuidanceToggleOption[];
  /** Optional tour step metadata ("1 of 8"). */
  stepIndex?: number;
  stepTotal?: number;
  /** Only show this card when the Project Hub sidebar is actually open. */
  requiresSidebarOpen?: boolean;
}
