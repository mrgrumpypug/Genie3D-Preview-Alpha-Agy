# Photo candidates — question and answer

Question (original wording):

> I want some exlplanations what is it with the candidates again, this is such a vague stuff, I have input way more pictures and you know what, there are 4 candidates, and with the amount of professional grade photos from angles I have put into this, I dont understand how each of the pictures has something wrong

Answer (current source, October 14, 2026):

The four candidates are four generated whole-object 3D meshes, not four photos that passed a quality test. Your screenshot shows eight photos being processed by DA3 and then Hunyuan candidate 1/4. This matches the separate photo-evidence and mesh-generation stages; it does not mean the other four photos were discarded.

DA3 uses the supplied eligible photo set to estimate cameras and depth. The app then selects up to four distinct source views for separate Hunyuan 3D 2.1 generations. Selection favors camera-direction diversity and foreground coverage. Each generation receives one selected masked image and generates an entire object, including surfaces it cannot see in that image. Four is a hardcoded app limit intended to bound repeated inference cost, not a finding that only four photos are usable. More photos do not currently mean more Hunyuan candidates.

Good photos can still produce candidates with errors because this implementation does not feed all photos jointly into Hunyuan to solve one shared object. Independent single-image generations can disagree about proportions, hidden surfaces and small features. DA3 camera/depth estimation, masking and registration can also introduce discrepancies. Its normal evidence stage processes photos at 504 px, so high-resolution originals do not retain all their fine detail in that stage. These are implementation/model limitations, not evidence that your photography is bad. We have not inspected this run's artifacts sufficiently to attribute a particular defect to one cause.

In the current source default, candidates are aligned and scored against the photographic evidence, and one registered candidate is selected and preserved. The app does not automatically combine every candidate's best parts into a corrected final model. Multi-source assembly is an explicit experimental option; previous trials have had camera, compatibility and seam failures. Preserving one candidate also preserves its shape errors. Additional photos can improve assessment without repairing the selected geometry.

The result you expected needs reliable joint multi-view constraints and validated correction/assembly that actually changes incorrect geometry while retaining details. Raising the candidate count alone does not establish that. This UI repair does not change reconstruction behavior or the candidate cap.

Source evidence: `genie3d_api/fusion_engine.py` (candidate_limit, ranking, masked-image inference, scoring and preserved default); `genie3d_api/fusion_regions.py` (complementary_views); `genie3d_api/fusion_pipeline.py` (DA3 input processing). Current source behavior may differ from an already-running older desktop executable.
