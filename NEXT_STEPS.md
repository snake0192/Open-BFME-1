# Next steps — BFME Modern 0.29-dev

The hybrid now compiles and emulates a source-level overlay draw split.
The rest of the full Draw still lacks safe state ownership across a
second frame. Stop the existing 60-FPS patch sequence here. No new
gameplay mode or Windows baseline test is required.

A separate decision is needed before resuming the FPS goal. The
smallest meaningful scope is a source-owned display/presentation
slice with the original client cadence and explicit UI, scene and
camera lifetimes. See the architecture comparison in RENDER_EVIDENCE.md.

Independent work remains available in the isolated Windows launcher,
original-rate frame pacing, and narrowly reproduced visual bugs.
G-02 needs the specific Moria effect and overrides. G-03 needs the
effective clip metadata and hit timing to protect the attack cadence.
Retain existing replay, cadence, snapshot and synchronization evidence.
