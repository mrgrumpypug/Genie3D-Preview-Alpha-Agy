interface ConnectionIconProps {
  variant: 'batch' | 'cube' | 'layers' | 'image' | 'images' | 'phone' | 'cutter';
}

export function ConnectionIcon({ variant }: ConnectionIconProps) {
  return (
    <svg aria-hidden="true" width="18" height="18" viewBox={variant === 'batch' ? '0 0 612 577' : '0 0 32 32'} fill="none"
      stroke="currentColor" strokeWidth={variant === 'batch' ? 26 : 2.2} strokeLinecap="round" strokeLinejoin="round"
      style={{ flexShrink: 0 }}>
      {variant === 'cutter' ? <>
        <path d="M16 5c3-5 9-1 8 3 6 0 8 7 3 10 3 5-2 10-7 7-3 5-10 3-10-2-6 1-9-5-5-9-3-4 1-10 6-8 1-2 3-2 5-1Z" />
        <circle cx="12" cy="12" r="1" /><circle cx="21" cy="17" r="1" /><circle cx="13" cy="21" r="1" />
      </> : variant === 'image' ? <>
        <rect x="4" y="5" width="24" height="22" rx="3" />
        <circle cx="11" cy="12" r="2" />
        <path d="m5 23 7-7 5 5 4-4 6 6" />
      </> : variant === 'images' ? <>
        <path d="M9 6V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2h-1" />
        <rect x="3" y="9" width="20" height="20" rx="2.5" />
        <circle cx="9" cy="15" r="1.5" />
        <path d="m4 25 6-6 4 4 3-3 5 5" />
      </> : variant === 'phone' ? <>
        <rect x="8" y="3" width="16" height="26" rx="3" />
        <path d="M13 7h6 M15 25h2" />
      </> : variant === 'batch' ? <>
        {/* Preserve the reference's six eggs and lid; optically weight the dense linework. */}
        <path d="M179 75C223 42 246 39 295 51C347 63 419 89 463 110C504 129 523 156 541 198C560 240 576 271 541 321" />
        <path d="M195 236C176 198 155 144 143 111C131 81 146 64 166 72C227 88 343 127 413 152C457 168 482 188 499 224C516 259 528 295 538 324C546 346 541 359 530 374" />
        <path strokeWidth="14" d="M212 215C194 177 175 130 162 98C222 116 330 151 399 176C446 193 465 208 480 242C494 272 506 305 514 325" />
        <path d="M158 280C172 245 188 230 209 233C239 235 259 269 266 310M270 313C286 275 308 259 327 264C354 269 374 303 378 336M385 344C400 310 421 290 441 295C471 300 490 333 493 369C498 396 470 408 418 405" />
        <path d="M79 349C79 313 107 270 137 274C167 278 187 315 190 355C192 376 153 390 116 384C88 381 76 371 79 349Z" />
        <path d="M194 382C196 348 221 303 249 306C280 309 301 347 304 384C307 406 277 418 246 417C216 416 189 406 194 382Z" />
        <path d="M307 413C309 379 337 334 364 336C394 338 416 378 418 415C421 437 392 450 361 448C329 447 302 437 307 413Z" />
        <path d="M79 335C49 350 35 369 57 382C88 401 250 449 327 465C390 479 414 465 460 440C499 418 530 390 530 372C530 358 512 349 487 343" />
        <path d="M69 390C82 421 90 458 121 465C144 472 166 463 178 451M173 447C198 459 202 492 231 499C254 505 279 497 291 482M284 478C312 488 314 519 348 526C385 535 401 510 419 485C424 478 430 476 435 474M424 481C444 495 472 489 485 474C498 459 501 436 506 410" />
      </> : variant === 'cube' ? <>
        <path d="m5 10 11-5 11 5v12l-11 5-11-5V10Z M5 10l11 5 11-5 M16 15v12" />
      </> : <>
        <path d="m4 10 12-6 12 6-12 6-12-6Z M4 16l12 6 12-6 M4 22l12 6 12-6" />
      </>}
    </svg>
  );
}
