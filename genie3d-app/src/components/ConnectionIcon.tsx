interface ConnectionIconProps {
  variant: 'batch' | 'cube' | 'layers';
}

export function ConnectionIcon({ variant }: ConnectionIconProps) {
  return (
    <svg aria-hidden="true" width="18" height="18" viewBox="0 0 32 32" fill="none"
      stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"
      style={{ flexShrink: 0 }}>
      {variant === 'batch' ? <>
        <path d="m10 7 7-2 6 3-8 2-5-3Z M10 7v8l5 3 8-2V8 M15 10v8" />
        <path d="m10 13-6 3v8l8 2 4-3v-5 M4 16l8 2.5 2-1 M12 18.5V26" />
        <path d="m23 14 5 4v8l-8 2-4-5 M28 18l-8 2-2-2.75 M20 20v8" />
      </> : variant === 'cube' ? <>
        <path d="m5 10 11-5 11 5v12l-11 5-11-5V10Z M5 10l11 5 11-5 M16 15v12" />
      </> : <>
        <path d="m4 10 12-6 12 6-12 6-12-6Z M4 16l12 6 12-6 M4 22l12 6 12-6" />
      </>}
    </svg>
  );
}
