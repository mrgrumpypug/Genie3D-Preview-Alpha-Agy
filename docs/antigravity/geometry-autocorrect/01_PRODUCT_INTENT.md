# Product intent and nonnegotiable constraints

## What we are building

Geometry Autocorrect is an intent-guided correction system for generated 3D objects. The desired experience resembles useful shape correction in a drawing tool, applied to 3D geometry with much stronger preservation obligations.

Examples of intended future behavior:

- A noisy cylindrical region becomes more cylindrical while its attachment and surrounding mesh remain intact.
- A supported circular wheel or repeated mechanical element becomes more regular without inventing a different design.
- An uneven panel becomes more coherent while preserving openings, seams and panel boundaries.
- A noisy organic body becomes cleaner while eyes, mouth, hat, silhouette, thin shells and intentional asymmetry remain recognizable.
- Ambiguous regions stay unchanged, with an understandable explanation and an opportunity for the user to clarify what may change.

The system needs evidence about geometric structure and permission to edit. A geometric hypothesis, even a strong one, is not by itself authorization to move every supported vertex.

## The key distinction

There are separate questions:

1. What structure does the source support?
2. Which geometry may change, and which constraints bind it?
3. What correction is proposed?
4. How is the result represented and edited?
5. Is the result valid, preserved, independently better and acceptable to the user?

The Geometry Intent Graph describes evidence, hypotheses, relationships, protections and decisions. It is not another surface evaluator. Native SubD, analytic geometry, source triangles and retained detail are representation tools. A good fit alone does not establish correct interpretation.

## Existing capability versus the product goal

Implemented foundations include immutable-source analysis, durable source-scoped intent, bounded cylinder correction, annotation-assisted organic correction, source-bound native representations, connected local atlases, retained detail and small single-edit proposals. Stage5j exercises selected examples of these capabilities.

Current recognition does not automatically understand eyes, wheels, mouths or design semantics. Stage1 supplied plane/cylinder hypotheses and local geometric risk evidence; much real geometry remains explicitly unknown. Organic experiments use source-bound annotations/permissions. Keep that provenance visible.

The current native-base/detail representation retains dense source-linked information. It is not demonstrated compression, a complete CAD conversion or arbitrary topology editing. The current edit contract is a bounded parent revision 0 to proposal revision 1. A full interactive editor remains work.

## Source preservation

- Retain original asset bytes and the authoritative ordered source mesh separately from proposals.
- Preserve source indexing, winding, coordinate frame, calibration, graph bindings and exact locked positions under the current contract.
- Keep byte identity distinct from geometry identity: a GLB can have different bytes while describing the same ordered mesh, and a reordered mesh cannot silently reuse old source anchors.
- Respect hard GIG constraints, explicit annotations, graph rejects and attachment collars. Local chart permission cannot override global protection.
- Keep source, graph, annotation, profile, evaluator, operation and parent/revision provenance in persisted artifacts.
- A rejected, cancelled, failed or unapproved proposal must not become active geometry.
- Source-validity failures remain explicit. Do not quietly reseed, remove difficult vertices, shrink the evaluation domain or rename an abstention as successful correction.

All eight retained real-object deliveries in Stage5j are exact originals because independent real-object quality is unapproved. That is the intended fallback, not evidence of an improved real mesh.

## RAM policy: explicit user requirement

Filip repeatedly rejected arbitrary host-RAM reserves and free-memory thresholds. Apply [the standing policy](../../agent/RAM_POLICY.md) to this project and future applications.

Do not block, pause, wait, abort, disable a capability or lower requested quality because available physical memory, commit headroom or a usage percentage crosses a guessed threshold. Do not ask Filip to close other apps to satisfy such a threshold. Let the OS manage virtual memory and let actual allocations determine success.

A host-RAM reservation is allowed only for a specific known workload deliberately being protected or scheduled. Document its owner, measured or otherwise justified amount, design reason, lifetime and release condition. Generic Windows headroom, an inherited constant or a model-size estimate alone is not sufficient.

Keep nonblocking telemetry, explicit ownership/unloading, streaming/chunking, cancellation, atomic writes and actual MemoryError/native/OS allocation-failure handling. GPU VRAM constraints are separate. Finite geometry, index, format and algorithm-domain limits are also separate; do not use them as disguised RAM guards.

The [runtime fix report](../../agent/RAM_RUNTIME_FIX_2026-11-11.md) records reviewed source repairs and focused tests. It does not prove every packaged runtime or every future path. If another conflicting guard is found, record the concrete policy violation and fix it within the authorized scope.

## Evidence discipline

Freeze source/configuration, selection, profiles and evaluation cohorts before observing new targets. Keep development, held-out and retained cases distinct. Synthetic clean truth belongs to evaluation, never to fitting or source-only chart planning.

Report separate outcomes for source validity, structural validity, preservation, quality, persistence and product readiness. Do not collapse them into one green result. A valid surface can still be a worse object. A conservative certifier's uncertainty is not proof of collision.

Keep original failed runs and diagnostic mistakes. State exactly which evidence was freshly computed and which was reused after binding checks. Native floating finite-mesh audits and exact witness checks have different mathematical scopes.

## Working style

Filip wants work carried forward, concrete results and clear handoffs. Make routine reversible choices within the task scope. Ask for essential missing information after completing the independent work needed to present a reviewable decision. Do not repeatedly ask for permission already given.

Use a nontechnical product interface. Mesh hashes, witness schemas, conditioning reports and audit details belong in inspection/developer evidence unless they help the end user make a meaningful choice.
