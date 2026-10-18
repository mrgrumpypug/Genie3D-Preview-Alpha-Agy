# Genie3D Optimizer Layer: architecture audit and engineering proposal

Date: 2026-09-13. Status: analysis complete; implementation proposed, not authorized or performed.

Evidence: inspected active React/FastAPI code, the configured local Hunyuan source, and its 2.1 YAML. Configuration paths match the inspected trees. No application launch, checkpoint load, GPU inference, quality benchmark, or user-image inspection was performed. Small synthetic CPU probes exercised isolated source functions without importing application/model modules. Findings below describe this checkout, not every upstream Hunyuan release.

Follow-up design constraint: source resolution and approved alpha must survive navigation, future project save/reopen, and independent frontal-detail projection. The shape canvas is disposable and must never become the master asset. See [projection and project preservation addendum](PROJECTION_PRESERVATION.md), which supersedes the earlier suggestion that canonical source/mask separation is merely optional for the eventual application architecture.

## 1. Current architecture

The optimizer responsibility already exists, partly in Genie3D and partly in Hunyuan. The problem is duplicated ownership and alteration of the approved selection.

```text
Imported File + object URL (unchanged original bytes in React state)
  → browser Image at natural dimensions
  → default automatic segmentation / optional tiered segmentation
  → full-resolution RGBA cutout canvas + manual edits
  → Confirm: full-resolution PNG Blob
  → multipart /generate → job_input.png on disk
  → Pillow RGBA decode
  → Genie format_image_for_hunyuan:
       regularize alpha → bbox crop → Lanczos, longest side 450
       → alpha clamp → masked paste into centered 512² RGBA
  → Hunyuan prepare_image → ImageProcessorV2:
       nonzero-alpha crop AGAIN → INTER_AREA recenter to ~85% occupancy
       → white RGB composite → 512² cubic RGB / nearest mask
       → CPU image [1,3,512,512] + mask [1,1,512,512], range [-1,1]
  → SingleImageEncoder → DinoImageEncoder:
       RGB to [0,1] → model device/dtype
       → bilinear antialiased 518² → CenterCrop 518 → normalization
       → DINOv2 RGB tensor [1,3,518,518]; separate mask unused
  → image conditioning tokens → flow-matching DiT → VAE/surface extraction → mesh
```

Source map and behavior:

| Responsibility | Actual implementation |
| --- | --- |
| Import/storage | `genie3d-app/src/components/DropZone.tsx`, `handleProcessFile` (line 76); object URL, no import resize. `App.tsx`, `handleImageDropped` (228), retains `imageFile` and `imageUrl`. Listed extensions PNG/JPEG/WebP; no explicit pixel-count normalization in these handlers. |
| Browser decode | `SegmentView.tsx`, `loadBgImage` (around 1035), uses `new Image()` and caches `bgImgRef`; canvases use natural width/height. Display/CSS zoom does not set inference resolution. |
| Default segmentation | `SegmentView.runAutoSegment` (1084) posts original File to `/segment_sam2`; the route name does not imply SAM is the default engine. `server.py:262` → package `remove_background` → `engine_registry.segment_image`; default `birefnet_general`. Engine/fallback choices can change the automatic result. |
| Existing transparency | Default auto path samples every fourth pixel; if more than 3% of samples have alpha <128, it copies the original image into the selection canvas and skips automatic segmentation. This is a heuristic, not recognition of every alpha-bearing image. |
| Default mask prediction | `segmentation/engines/birefnet_engine.py`, `BiRefNetEngine`: RGB → torchvision Resize(1024,1024), default bilinear → tensor/normalize → model device → probability map back to CPU → OpenCV linear resize to original width/height → cutoff 24 to binary uint8. Mask topology cleanup and optional opening/blur follow in registry. |
| Optional tiered path | `useTieredSegmentation.ts` and `segmentation/tiered_pipeline.py`; opt-in localStorage flag defaults false (`useDevStore.ts:99`). Tier 0 worker heuristics; Tier 1 longest-side 256 Pillow bilinear proxy, predicted mask upscaled by OpenCV linear for full-size preview; Tier 2 padded ROI segmentation, optional further refinement. Result is placed in a full-size mask and returned as full-size RGBA PNG, not permanently cropped source. This path does not use the default auto transparency shortcut. |
| Automatic mask application | `engine_registry.py:291`: merge original decoded R/G/B with uint8 L mask as alpha. `remove_background` encodes PNG; route returns base64; browser decodes into canvas. Backend bbox is metadata; default output retains original dimensions. |
| Manual editing | `SegmentView.tsx:12`, `applyMaskFromBase64`: replace/source-over add/destination-out subtract. `applyMagicWand`: RGB flood fill, alpha 255/0. `applyInteractiveMaskMerge`: returned SAM region intensity >128, restores source RGB and sets alpha 255 on add, zero on subtract. Local brush (1517) paints a source-image pattern or erases; rasterized edges may be soft. Lasso calls localized backend segmentation; interactive SAM uses a cached image session. |
| Final representation | `SegmentView.handleConfirm:1540` draws the RGBA cutout canvas into a fresh natural-size canvas, exports PNG. It does not rebuild a separate mask against original RGB at confirmation. If `segmentDone` is false it can export the background image instead; full opacity is therefore not proof of mask approval. |
| Upload/job boundary | `App.handleSegmentConfirm:275` posts `segmented.png`; `server.generate:514` writes received bytes verbatim to a job input file and submits the thread. No second PNG encoder runs in this route. |
| Existing adapter | `gen_runner.format_image_for_hunyuan:188`, invoked at 378 with **512, 0.88, 16**. Function defaults 0.85/40 are not the active call values. `GenerationJob.run` passes the resulting Pillow image directly to `pipeline(image=formatted_image)` at 404. |
| Local Hunyuan binding | `gen_runner.get_pipeline:114` selects 2.1 checkpoint; `Hunyuan3D/hy3dgen/shapegen/pipelines.py:120` maps YAML `hy3dshape` targets to local `hy3dgen.shapegen`. `utils.smart_load_model` resolves local weights/config. |

Dimensions/channels/orientation: backend default segmentation explicitly decodes to RGB, discarding any input alpha before prediction. Grayscale/palette input becomes RGB there; browser cutouts are ordinary 8-bit canvas RGBA. Generation decodes exported PNG as RGBA. The traced import/segmentation paths do not explicitly reconcile EXIF orientation or perform ICC-to-sRGB conversion; browser decode/canvas behavior and Pillow RGB conversion are different processing boundaries. An oriented JPEG can therefore create a coordinate/dimension mismatch risk, and wide-gamut input can differ between preview and backend. This is a risk from missing explicit policy, not a reproduced browser failure. Canvas export does not preserve original file metadata or hidden transparent RGB as an archival asset.

The original File is not overwritten by selection. However, the working selection is a **colored RGBA cutout**, not an independent authoritative L mask; canvas premultiplication and compositing can alter edge RGB and lose RGB under zero alpha. Original source remains in UI state, while the backend generation job receives only the cutout. There is no demonstrated durable source+mask project persistence in this path. The optional direct prompt-only API branch synthesizes and segments an image without this user-selection flow and must remain a separate case.

## 2. Current problems

1. **Approved geometry changes after confirmation.** Formatter calls `regularize_mask`: alpha >16 binarization; cavity fill up to contour area 50,000 pixels; removal of components below both 500 pixels and 15% of the largest; 5×5 elliptical opening; 3×3 blur. After Lanczos it zeros alpha <64. These operations can undo erased holes, remove selected components, erode wires and attenuate fur. They repeat selection-time cleanup regardless of the user's editing choices. Fixed source-pixel thresholds also make behavior resolution-dependent.
2. **Soft edges are attenuated twice.** `canvas.paste(resized_clean, offset, resized_clean)` blends RGBA channels against transparent black using alpha as mask. Probe: `(200,100,50,128)` becomes `(100,50,25,64)`. Hunyuan subsequently multiplies RGB by alpha again during white composition. This can darken/desaturate edges. Use an unmasked RGBA copy or correct alpha composition; do not “fix” it by thresholding more aggressively. Pillow documents that masked paste mixes channels, including alpha: [Pillow Image.paste](https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.paste).
3. **Framing and resampling repeat.** Genie first scales to 450 pixels (int(512×0.88)), then Hunyuan re-extracts alpha bounds and targets 435 pixels (int(512×0.85)). The 88% framing is not the final framing. OpenCV cubic 512→512 is then called, followed by encoder 512→518. Repeated filtering can change fine details without creating information.
4. **Hunyuan crop excludes maxima.** `preprocessors.ImageProcessorV2.recenter` obtains inclusive nonzero maxima but slices `min:max` and computes `max-min`. Last occupied row/column are omitted. Single-row/column masks fail; empty masks fail at min/max reduction. Extremely narrow objects can also round the short dimension to zero. Synthetic colored-last-row probe confirmed omission.
5. **Unconditional debug I/O.** `gen_runner.py:381` saves raw, formatted and white-composited images twice each: six PNG encodes/writes per job. The raw pair can be very large. The white debug image is labeled exact DINO input but is upstream of Hunyuan reframing and encoder resizing/normalization; that label is incorrect.
6. **Expensive full-size intermediates.** Browser export, base64 RGBA segmentation response, backend decode, several NumPy/Pillow copies, connected-components arrays, and raw debug saves scale with source pixels. One 24-megapixel RGBA plane alone is 96 MB decimal; several coexist. Crop early in the model-specific preparation, after validating the authoritative mask.
7. **Source/mask contract gaps.** Transparency heuristic can rerun segmentation on nearly opaque PNGs; frontend sends an `alpha_threshold` field that `/segment_sam2` does not declare. These are selection-boundary issues, not justification to add segmentation after approval.

No post-approval segmentation neural network is invoked on the normal imported-image shape path. The log saying “bypassing internal rembg/BiRefNet” is merely conditional logging: `has_alpha` does not control preprocessing, and the called shape pipeline has no background-removal invocation. There is no confirmed repeated source-image CPU↔GPU round trip inside shape preprocessing. Segmentation necessarily uploads its input and returns the mask; DINO uploads the prepared RGB once. Do not claim savings from operations that are absent.

## 3. Hunyuan input behavior

Authoritative local files: `Hunyuan3D/hy3dgen/shapegen/preprocessors.py`, `pipelines.py`, `models/conditioner.py`, and `Hunyuan3D-weights/tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1/config.yaml`.

`ImageProcessorV2` is configured with size 512 and border_ratio 0.15. For the Pillow branch, RGBA becomes a NumPy array. Nonzero alpha determines bbox; bounding-box center, not alpha centroid, sets placement. Aspect ratio is approximately preserved subject to integer rounding. A square of the incoming longest side is allocated (currently already 512). The cropped RGBA is resized with OpenCV INTER_AREA, including for enlargement, and pasted into its center. RGB is then `foreground * alpha + 255 * (1-alpha)`, clipped to uint8. It performs RGB INTER_CUBIC and mask INTER_NEAREST resizing to 512². CPU tensors are float32, channel-first and normalized to [-1,1]. The PIL branch does not reorder RGB/BGR; the unused filename branch uses OpenCV decode and a BGR→RGB conversion.

`prepare_image` always invokes `self.image_processor`, then concatenates its tensor outputs. Passing a tensor or a specially named kwarg to `pipeline(...)` is **not** an established bypass in this implementation. The processor attribute is the existing extension point.

`SingleImageEncoder` forwards image and mask to `DinoImageEncoder`. Its inherited `ImageEncoder.forward` accepts mask but never reads it. RGB is remapped to [0,1], moved to the DINO device/dtype (pipeline default float16), then transformed with torchvision bilinear antialiased Resize(518), CenterCrop(518), and ImageNet mean/std normalization: mean [0.485,0.456,0.406], std [0.229,0.224,0.225]. These tensor operations occur on the model device, normally GPU; CPU fallback is intended by runner device selection, but not runtime-tested. On a square 512 input, resize remains square and center crop discards no additional region.

The neural image encoder receives **three normalized RGB channels, 518×518**, not RGBA. Config uses patch size 14, hidden size 1024 and CLS token: 37×37 patches plus CLS = **1,370 conditioning tokens**. The DiT consumes these embeddings, not raw alpha or RGB pixels. Its config fixes 4,096 latent tokens. Input-photo dimensions do not increase either token count.

## 4. Resolution findings

| Resolution domain | Meaning and implication |
| --- | --- |
| Source | Imported W×H, retained for editing; a 6,000-pixel photo can contain a tiny subject. Source width alone is a poor quality threshold. |
| Subject crop | Bounds of all selected alpha; useful detail depends on bbox dimensions, sharpness, and feature width. This is the correct scale for resampling decisions. |
| Normalized canvas | Current 512²; ~435-pixel longest subject dimension after Hunyuan's 15% total border. |
| Encoder | Fixed 518²; effective subject extent about 440 pixels after 512→518 interpolation. Encoder resolution is not evidence of 518 pixels of original detail. |

Crop longest side substantially below ~435 requires enlargement to occupy the normal frame; this does not restore missing detail. A ~435-pixel crop can already supply about one native sample per target long-axis pixel. Larger crops can improve antialiasing and the source quality of those samples, but do not expand encoder capacity. This is a sampling rationale, not a universal mesh-quality cutoff; short dimensions and thin features matter independently.

Do not add a separate “small image upscale” before the ordinary framing resize. Normalize directly from source crop to the model canvas once; skip the resample if dimensions already match. Do not shrink the whole source before finding the subject. A fixed 1K/2K/4K source cap has no model-derived justification here. A future decoder memory limit is a resource constraint, not a quality setting.

The user's observations are technically plausible only in part. Tiny source images lack detail, and source-scale morphology can erase proportionally more structure. Large inputs increase decode, PNG, copying, and mask cleanup cost; repeated filtering and changed segmentation can worsen conditioning. But the shape encoder and DiT dimensions/steps are fixed, so small images have no architectural reason to require more denoising iterations. Warm/cold loading, prewarm/segmentation contention, stochastic seeds, output mesh complexity and optional postprocessing can confound end-to-end timing. Current `pipeline(...)` call supplies no fixed generator. Compare fixed masks, seeds, settings and warm/cold states separately before assigning causality.

## 5. Mask / alpha / background findings

| Candidate | Suitability for this implementation |
| --- | --- |
| A: original RGB + separate mask | Best canonical editable data pair. Not the stock pipeline's public image contract; combine at the processor boundary, or use a narrowly defined processor input later. |
| B: transparent RGBA | Best minimal existing transport contract. Alpha drives framing and white composition, but is not an encoder channel. Preserve soft alpha and proper RGB semantics. |
| C: white-composited RGB | Correct eventual background, but only after mask-aware framing. Passing it to the stock processor loses silhouette bbox and treats the entire opaque rectangle as foreground, adding/reinterpreting borders. |
| D: neutral gray | A controlled experiment, not the default: differs from the actual white preprocessing. No local evidence it improves geometry. |
| E: other constant | Same issue as gray; no reason to introduce color selection, black padding, or adaptive backgrounds by default. |
| F: original background | Wastes visual attention/detail on unselected content, loses authoritative framing if alpha is absent, and differs from this masked flow. Retain in source assets, not as default encoder background. |

Keep RGBA through the browser/API boundary; composite once over white inside the shape processor. Preserve holes as white-background regions; do not fill them automatically. A silhouette mask is not a physically accurate transparency matte, so soft glass/hair pixels require careful interpretation; no background color can recover unknown geometry or remove source-background contamination already mixed into edge RGB.

No internal remover needs to be disabled on the audited shape path: it is already absent. Preserve that behavior. For direct prompt/unselected inputs, keep segmentation explicitly before approval or within that separate API path. Do not infer “approved” solely from alpha extrema.

## 6. Proposed optimizer layer

**Use a small Hunyuan 2.1 processor at the existing `pipeline.image_processor` boundary. Replace duplicated preparation; do not stack a third layer onto it.** Initially it can accept the same Pillow RGBA object and return the same `{'image': tensor, 'mask': tensor}` contract as ImageProcessorV2. No new service, GPU model, generic registry or public workflow is required.

Proposed path:

```text
Existing selection and approval → unchanged full-size RGBA upload
 → decode → Hunyuan21InputProcessor (once)
     validate → all-alpha bbox with exclusive maxima +1
     → conservative crop → one resize → square framing → white composition
     → existing 512² tensor contract
 → existing DINO 518² transform → existing shape pipeline
```

Processor responsibilities:

1. Validate size and alpha; reject empty selection explicitly. Preserve single-pixel rows/columns with positive dimensions. Never silently substitute the original full image for an empty mask.
2. Compute bbox from **all alpha >0**, including disconnected components and soft edges. Do not threshold, fill, open, blur, remove islands, or choose only the largest component after approval.
3. Use inclusive support converted to exclusive right/bottom (`max+1`). Keep a transparent support margin for the resampling kernel, without importing unselected background RGB. Edge-bound source requires virtual transparent padding, not extrapolated geometry. Crop must contain every selected pixel.
4. Center bbox geometrically and fit aspect-preservingly to ~85% longest-axis occupancy. Mass-centering can push long appendages toward frame edges; do not use mask centroid by default. Wide/tall subjects naturally have larger margins on the short axis; no stretch or rotation.
5. Resize coverage and premultiplied foreground together with a nonnegative filter as the conservative initial policy: area reduction, bilinear enlargement. Composite over white without multiplying alpha a second time. Keep the canonical full-resolution mask untouched.
6. Produce the existing 512 RGB/mask tensors. Keep mask output initially for pipeline compatibility even though this DINO ignores it. Metadata may record original/crop/canvas sizes, scale, padding and policy version without saving image data.

This preserves the local model's configured framing and tensor interface while eliminating Genie’s 450→435 filtering and source-mask mutation. The corrected pixels intentionally differ from today's broken edges; test them, do not require bitwise equality with the faulty formatter.

Preserve `formatted_image` consumers carefully: `GenerationJob.run` also passes it to optional texture generation, depth bas-relief, and normal enhancement (one branch calls `.convert('RGB')`, which discards alpha rather than white-compositing). Do not remove that variable globally or force those models to use DINO tensors. Keep their current input path during the shape-only change, then give them separate derived inputs if independently warranted. This is why merely deleting the formatter everywhere is unsafe.

## 7. Performance impact

| Work | Expected impact and limit |
| --- | --- |
| Remove six default debug PNG saves | Clear avoidable encoding/disk work, particularly raw high-resolution images; enable explicit diagnostic export only. Not measured in milliseconds. |
| Remove post-approval morphology/topology | Saves full-resolution threshold, connected-component, contour and morphology passes while preserving user edits. Stronger quality justification than latency justification. |
| One bbox/crop/resize/composite | CPU work remains; bounded output cost plus source-size mask scan/crop. Usually modest compared with neural model load/inference, but huge-source scans/copies are not free. |
| Remove 88%→85% resample | Small latency reduction and fewer edge/detail transformations. Retain DINO's trained/configured transform initially. |
| Optional bytes-to-job instead of disk handoff | `/generate` already has bytes; `Image.open(BytesIO(...))` removes one write/read but not browser PNG encode or Pillow decode. Requires explicit job lifetime/cleanup and checking downstream path consumers. Defer until profiling. |
| Segmentation and GPU lifecycle | Potentially large end-to-end costs, but outside this optimizer and currently before approval. Do not remove required models, locks, eviction, or prewarm based on this audit. |
| DINO/DiT inference | Token counts unchanged, so no substantial denoising speedup promised. Generated mesh extraction/postprocessing cost may still vary. |

The existing frontend HTTP boundary justifies one image serialization. Full-size base64 responses and repeated manual canvas copies are plausible later frontend optimizations, but replacing them would expand scope into selection. Do not add AI super-resolution: extra model loading/inference and invented detail are unsupported here. Moving tiny final-image interpolation to GPU adds transfer/coordination without demonstrated value.

## 8. Architecture impact

| Module | Proposed scope |
| --- | --- |
| `genie3d_api/gen_runner.py` | Required: select the 2.1 processor when constructing that cached pipeline; bypass old formatter for the shape path; gate diagnostics; preserve optional image consumers and 2.0 behavior. |
| `genie3d_api/hunyuan_input.py` (new) | Small pure preparation module and processor compatible with existing ImageProcessorV2 output. Policy tied to inspected config; no generic adapter hierarchy. |
| `tests/test_hunyuan_input.py` (new) | Synthetic source/mask invariants, endpoint pixels, framing, filtering/alpha, tensor contract and config mismatch tests. Import lightweight processor independently from application/model loading. |
| `genie3d_api/server.py` | Optional later: in-memory job input or explicit approved-selection metadata. Not needed for initial shape correction. |
| `genie3d-app/src/components/SegmentView.tsx` | Optional later: explicit mask-only export/canonical source+mask; consistent orientation and transparent-source approval. Existing tools remain intact. |
| `genie3d-app/src/App.tsx`, `DropZone.tsx`, segmentation decode entry points | Only if coordinated source/orientation contract is implemented; not required to introduce processor. |
| Hunyuan vendor source, YAML, model weights, segmentation engines | Keep unchanged initially. Install processor once per appropriate cached pipeline construction, not a per-request monkey patch. |

Existing `get_pipeline(model_version)` is the natural model-specific dispatch. Keep Hunyuan 2.0 stock behavior until its separate config is audited. A future model can supply its own processor through its adapter; wait until a second real implementation demonstrates a need for a shared interface.

Separate representations fit conceptually now: original File, authoritative selection alpha, disposable shape input. A mask-only canonical frontend representation would further improve recoverability but is not prerequisite for the first backend correction. Do not claim original hidden RGB can be reconstructed from the submitted cutout. Durable source/mask project storage is a separate product change.

## 9. Recommended defaults

These are proposed defaults, not measured optima. Values labeled config-derived come from this local 2.1 configuration.

| Setting | Recommendation | Basis |
| --- | --- | --- |
| Minimum useful subject resolution | No hard rejection threshold. About 435 px longest bbox side avoids enlargement into the 512 canvas; smaller images still accepted. Inspect short-axis/feature resolution too. | Derived sampling scale, not quality guarantee. |
| Maximum useful preprocessing resolution | Read original/crop detail, then resample directly to 512² output. No intermediate upscaled or megapixel square canvas; no arbitrary source-size quality cap. | Existing shape input is 512². |
| Target normalized canvas | 512×512 initially; retain encoder 518×518. | Config-derived compatibility. |
| Framing occupancy | 85% on longest bbox dimension (435 px after integer rounding). | Config-derived, not proven optimal. |
| Padding | 15% total longest-axis canvas border, roughly 7.5% per side (~38–39 px at 512); equivalent ~8.8% of subject extent per side. Extra transparent filter-support pixels around source crop as needed. | Framing config + conservative bounds. |
| Upscale | Only within final fitting operation; bilinear, once. No AI/detail synthesis or sharpening. | Experimental low-artifact baseline. |
| Downscale | OpenCV area, once, on premultiplied foreground and coverage. | Existing stack; conservative nonnegative averaging. |
| RGB interpolation alternatives | Lanczos or bicubic may preserve sharper texture but can ring; compare them against area/bilinear before changing default. Nearest is inappropriate for RGB. | Experimental comparison required. |
| Mask interpolation | Canonical mask unchanged. Coverage mask: area down / bilinear up; same geometric transform as premultiplied RGB. Nearest only for discrete label maps or intentional hard binary display, not default soft coverage. | Avoid loss of soft edges and mismatched RGB/alpha. |
| Alpha/background | Preserve approved alpha until a single white composite; no alpha clamp or topology cleanup. | Matches actual white encoder preparation. |
| Background remover | None after approval; audited shape path already omits it. | Confirmed existing behavior. |
| Diagnostics | Off by default; opt-in, job-specific exports of actual prepared inputs. | Removes confirmed redundant I/O. |

RGB and binary labels need different filters, but coverage alpha and premultiplied foreground should use matched filters/coordinates to avoid halos. INTER_NEAREST retains exact discrete values yet can erase subpixel structures during reduction and alias edges. Area handles reduction well; bilinear is stable on enlargement but can soften. Bicubic/Lanczos negative lobes can ring or create small nonzero alpha outside support; validate/clamp coverage range without thresholding it away. GPU interpolation and a direct 518² processor output are later experiments, not initial defaults. Direct 518 could remove the 512→518 stage but changes the established preprocessing contract and needs fixed-seed quality comparison.

## 10. Edge cases

| Case | Required handling |
| --- | --- |
| Extremely small image | Fit once; retain source; no claimed detail recovery. Avoid source-pixel morphology and single-row/column errors. |
| Huge photograph | Find selected bounds before constructing normalized canvas; avoid debug full-size encodes and repeated arrays. Browser/backend full decode cost remains. |
| Very wide/tall object | Fit longest side, preserve aspect; accept unused short-axis space rather than crop or distort. Short dimension at least one output pixel; record when details become subpixel. |
| Thin structures | Include extreme pixels and soft support; no opening/threshold/island pruning. Finite encoder resolution cannot guarantee recoverable geometry for every filament. |
| Holes | Preserve alpha holes exactly in canonical mask; no post-approval filling. Model inference can still fail to reconstruct them. |
| Soft edges, hair/fur | Preserve coverage and premultiplied filtering; no alpha squaring, cutoff or invented sharpening. Source background mixed into RGB is a separate matting problem. |
| Semitransparent or glass object | Preserve approved alpha; distinguish selection coverage from optical opacity. Do not silently convert glass into a filled solid mask or promise geometry recovery. |
| Disconnected regions / multiple components | Union bbox over all selected support; no largest-component shortcut. Sparse separated components can reduce useful per-component encoder pixels; that follows user selection. |
| Subject touches source boundary | Keep boundary pixels, add virtual margin; do not infer missing exterior parts. Hunyuan off-by-one correction is essential. |
| Transparent PNG | Preserve original alpha on explicit selection path; current >3% heuristic misses some images and opt-in tiered path differs. Test near-opaque and soft-only alpha cases. |
| Complex-background JPEG | Segment before approval as today; preserve RGB and mask in matching orientation. White composition after selection only. |
| Empty mask | Explicit validation failure; no NumPy reduction crash, no fallback full-image generation. |
| Fully opaque mask | Valid if user intentionally selected the entire image. Cannot distinguish that from unselected fallback using alpha alone; carry selection state if enforcing approval. |
| EXIF/ICC input | Coordinated canonical decode policy and coordinate tests before changing either frontend or backend alone. Do not rotate only the generation image after mask editing. |

“Never crop selected geometry” is enforceable for source support bounds. Preserving every feature in a finite-resolution tensor or generated mesh is not; regression tests must distinguish those guarantees.

## 11. Implementation plan

1. **Establish evidence and regression fixtures. KEEP** current settings, selection workflow and GPU lifecycle. **ADD** synthetic masks for holes, endpoint rows/columns, single-pixel structures, soft alpha, disconnected components, empty/full masks and source-boundary cases; stage timers for upload/decode/prepare/encode/DiT/extraction. **CHANGE** no production behavior yet. **REMOVE** nothing in this stage. Acceptance: record current failures and baseline prepared images with no private fixtures.
2. **Implement shape-only processor. KEEP** 512 tensor contract, white background, 85% framing, DINO 518 transform, model-version dispatch and existing locks. **ADD** small processor module, validation and correct max+1 bounds. **CHANGE** 2.1 shape path to use it as sole framing owner; use area/bilinear premultiplied sampling. **REMOVE** old formatter's morphology, alpha cutoff, masked-paste attenuation and extra 88% framing from this path. Preserve legacy prepared input for optional consumers until their contracts are independently tested. Acceptance: original inputs unmodified, all source support inside crop, correct white-edge pixels, positive dimensions, fixed tensor shape/range, no extra segmentation invocation.
3. **Remove proven operational waste. KEEP** one existing upload PNG and job-path interface initially. **CHANGE** debug saving to explicit opt-in and truthful postprocessor diagnostics. **ADD** job-specific naming if enabled. **REMOVE** six unconditional debug writes. Acceptance: no debug artifacts on default run; no generation/status/download regression.
4. **Measure geometry and latency before tuning. KEEP** current steps/guidance/octree, seeds and optional features controlled. **ADD** repeated warm/cold timing and fixed-seed image/mask comparisons, including 2.0 and optional texture/depth/normal smoke coverage. **CHANGE** defaults only on evidence; compare 512 vs direct 518, area/bilinear vs Lanczos/bicubic, and framing variants individually. **REMOVE** experimental variants that bring no quality/runtime benefit. Acceptance: silhouette and hole/component review plus available reference-mesh metrics; report median/tail preparation and end-to-end time separately. Runtime tests require the documented operations workflow.
5. **Optional follow-on only if justified. KEEP** original source and approved selection recoverable. **ADD** mask-only canonical representation or bytes-backed jobs if profiling/contracts justify them. **CHANGE** API/frontend together for orientation, selection provenance or in-memory ownership. **REMOVE** disk handoff only after auditing path consumers and defining cleanup; no claim that this removes PNG decode. Do not introduce a generic future-model framework yet.

## Validation evidence

- Configured Hunyuan source/weights paths matched inspected trees, checked without recording private values.
- Synthetic CPU probes with Pillow 12.3.0, OpenCV 5.0.0 and NumPy 2.5.1: masked RGBA paste halved RGB and quartered alpha for alpha 128; regularizer changed a hole center 0→255 and a small component 255→0; local Hunyuan recenter lost the last occupied colored row; empty/single-column masks raised ValueError.
- Probes extracted only relevant function ASTs; the formatter's package import was replaced with its isolated, source-identical regularizer dependency to avoid model/application initialization. These are function-level evidence, not full runtime certification.
- Full application/model tests and performance/mesh-quality benchmarks: not run. No inferred milliseconds or guaranteed reconstruction improvements.
- Documentation integrity result is recorded in the task journal. Application source and model configuration were not modified.
