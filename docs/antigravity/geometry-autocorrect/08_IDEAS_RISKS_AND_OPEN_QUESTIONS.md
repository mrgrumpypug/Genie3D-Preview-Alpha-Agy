# Ideas, risks and open questions

This document separates observations from proposed directions. None of the ideas below is a demonstrated new capability unless explicitly identified as current behavior.

## 1. Solve the evidence problem before increasing fit capacity

**Observed:** source fidelity and structural validity can pass while correction quality remains weak or unapproved. A source-native residual can preserve the source extremely well, including unwanted lumps.

**Proposed:** evaluate competing local explanations, rather than treating every deviation as noise. For an eligible region compare a preserved-source hypothesis, a primitive/structured hypothesis and a bounded organic model. Measure support, residual distribution, stability across source scales, normal consistency, boundary behavior and conflict with protected/reference evidence.

A lower fitting residual alone must not choose the winner. Use held-out support and independent quality controls; leave competing explanations explicitly uncertain. This extends the GIG's purpose instead of making the surface evaluator infer intent.

**Small experiment:** freeze source-defined mechanical and organic regions, compare hypothesis stability and false-correction rates, then propose a correction only for the supported winner. Keep all abstentions in the denominator.

## 2. Improve recognition scale without deleting protection

**Observed:** coarse/noisy cylinder cases lost their eroded core under hard protection, while denser/lower-noise controls qualified. Real Stage1 geometry remained largely unknown.

**Proposed:** make analysis neighborhoods explicitly sensitive to local edge length, curvature scale and source uncertainty, while retaining sheet/fan ambiguity and thin-feature protections. Test scale decisions on source-only evidence; do not choose them from clean truth or candidate success.

**Risk:** simply reducing risk flags can increase apparent coverage by admitting geometry that should remain fixed.

**Small experiment:** reproduce the original coarse case, change only a preregistered recognition-scale policy and test independent sharp/thin/contact negatives. Keep the original policy as a control. Report permission changes separately from solver improvements.

## 3. Treat optional semantic guidance as evidence, not authority

**Observed:** the engine is geometric and annotation-assisted. It does not automatically understand an eye or wheel.

**Proposed:** optional user/vision guidance could suggest region labels and protected feature masks. Convert those suggestions to source-bound, view/calibration-aware evidence with uncertainty, then require geometric consistency or user confirmation for permission.

Do not let a 2D mask select an unrelated back-facing sheet. Keep occlusion, source mapping ambiguity and multiple components explicit. Do not add a large learned model as a dependency for the first functional proof, or consume GPU capacity without inspecting existing model ownership.

**Small experiment:** source-only versus annotation-assisted versus optional semantic suggestions on the same fixed cases. Measure false edits and protection errors, not only a prettier selected crop.

## 4. Use better chart planning only when a mapping defect is the limiter

**Observed:** broad panda projection folded; connected atlases had coverage/unsupported-control failures. Source priors and retained detail improved stability but did not prove a general atlas.

**Proposed:** feature-aware/adaptive source-only chart planning could split near folds, sharp boundaries, opposing sheets and weakly supported basis regions. Explicitly score coverage, overlap, conditioning and attachment preservation.

**Risk:** more charts can increase overlap disagreement, seams, metadata and replay cost. More coverage is not automatically better if it comes from unsafe permission.

**Small experiment:** compare the current fixed 3x3 plan to one preregistered adaptive plan, with identical global permissions and cohorts. Keep the complete eligible denominator and report every unsupported region.

## 5. Preserve base/detail separation while questioning what detail means

**Observed:** source-bound dense residual/detail made the representation reproduce permitted corrections much better. It is dense and source-linked; it is not demonstrated compression.

**Proposed:** distinguish retained identity detail from correction detail and representation residual in future document semantics. Optional multiscale detail controls could be useful, but only after real-object criteria distinguish unwanted variation from intended form.

**Risk:** a frequency split cannot, by itself, identify intent. Important features can be high-frequency; unwanted lumps can be low-frequency. A global smoothing slider is not an adequate substitute for evidence.

**Small experiment:** label a few source-defined defect/protected regions, evaluate separate detail bands without activating changes, and determine whether the split predicts independent human/reference judgments. Preserve exact locked data.

## 6. Make previews responsive through explicit computation structure

**Observed:** replay, source-only correction, native evaluations, full-mesh audits and path enumeration take meaningful time. Stage5j's measured run was about 27.7 minutes; the 247-test run about 32.2 minutes. These are different workloads, not interactive timings.

**Proposed:** profile phases first. Reuse exact dependencies within an explicitly owned Session, batch immutable native data access, expose real progress and support cancellation. For editing, distinguish provisional preview from a qualified commit.

**Risk:** a global cache can return stale source/graph/evaluator data or leak large arrays. A cached audit does not apply to a changed endpoint. Cached evidence must name its dependencies and lifetime.

Do not solve latency by guessed host-RAM admission, lower quality or silently weaker validation. Do not label partial previews as accepted results.

**Small experiment:** time replay, native work, assembly, audits and clearance separately on fixed inputs; optimize the dominant phase without changing outputs. Compare normalized artifact hashes and all original gates.

## 7. Extend temporal certification deliberately

**Observed:** common motion caused legacy endpoint-hull uncertainty; co-moving exact witnesses resolved the retained frontier. Source-to-candidate linear paths now pass.

**Proposed:** define the actual parent-to-candidate and editor trajectory contract before extending the certifier. Rotational trajectories, sequential revisions and arbitrary drags require their own conservative inclusions or deliberately supported approximations.

**Risk:** accepting only endpoints or concatenating individually unrelated source paths can miss an unsafe intermediate state. An incomplete pair/time cover cannot authorize an edit.

**Small experiment:** preregister true intermediate collisions, near tangencies, co-motion, nonlinear rotations and stale-parent sequences. Require complete independent coverage or preserve the previous committed geometry.

## 8. Keep quality, permission and confidence interpretable

**Observed:** current confidence is heuristic evidence, not a calibrated probability. Hard protection can make a fit abstain, and that is often correct.

**Proposed:** present separate reasons: unsupported intent, protected region, invalid source, mapping gap, structural/path rejection, uncertain quality or user review pending. For later calibration, collect false-correction and false-abstention outcomes over held-out source families.

**Risk:** a single confidence slider can hide several independent uncertainties and accidentally become an edit-permission switch.

**Small experiment:** build a failure taxonomy and require every retained rejected case to have a reproducible explanation before adding another algorithm.

## 9. Use references for a specific purpose

**Observed:** a preserved silhouette or source-aligned depth crop does not prove 3D body quality. A single photograph cannot disambiguate all hidden geometry.

**Proposed:** bind each reference to the question it can answer: silhouette, protected feature response, visible body shape, scale, adjacency or a human intent decision. Combine multiple views when they exist; expose unsupported regions.

**Risk:** optimizing directly against the same reference used for acceptance creates leakage, especially if masks/views are selected after candidate inspection.

**Small experiment:** freeze views and a held-out view where available; report appearance and geometry outcomes separately. If no independent answer exists, save a concrete review package and ask a specific question instead of inventing a score.

## Decisions that remain open

- What real defect should the first panda/car correction fix, and what independent evidence establishes that it is a defect?
- Which real regions should remain source-exact, and which may change under explicit user intent?
- Is the first product domain annotation-assisted correction, selected geometric primitives or more automatic recognition?
- What is the supported editor trajectory, revision chain and final-commit latency?
- How will a full dense source/detail document be stored, reopened and evaluated by the client?
- Which exports retain editability, and which only preserve evaluated geometry?
- What evidence is needed before enabling correction by default in generation/Fusion/batch?

Recommended priority: answer the real-quality question with Stage5k, then define and implement the editor contract. Broader semantics, compression, topology change and unrestricted CAD conversion should remain explicit later research tasks.
