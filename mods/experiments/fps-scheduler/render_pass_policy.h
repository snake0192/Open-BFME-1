#ifndef BFME_RENDER_PASS_POLICY_H
#define BFME_RENDER_PASS_POLICY_H
namespace bfme_render {
enum Pass { NORMAL, EXTRA };
enum Evidence { UNKNOWN, SAFE, UNSAFE };
enum Operation { SIMULATION, CAMERA_UPDATE, PARTICLE_UPDATE, ANIMATION_ADVANCE,
 TERRAIN_TRACK_UPDATE, UI_UPDATE, OBJECT_FRAME_UPDATE, VIEW_DRAW,
 SHADOW_DRAW, PARTICLE_DRAW, UI_DRAW, PRESENT, TERRAIN_UPLOAD, VISIBILITY_CHECK,
 PARTICLE_QUEUE, SCENE_FLUSH, PENDING_DELETE, RENDER_ENTRY, RENDER_EXIT, DRAWABLE_POSE_SYNC, WORLD_ANIM_MUTATION,
 OVERLAY_FADE_MUTATION, TREE_SWAY_MUTATION, SHROUD_TAINT_UPDATE, FLOATING_TEXT_DRAW,
 POST_FX_MOTION_BLUR, POST_FX_CROSSFADE, APT_UI_DRAW, MOUSE_CURSOR_DRAW, SUBTITLE_DRAW, COUNT };
struct Context {
 Evidence offline, active, device, snapshot, idle, normalComplete;
 // Issued by a future snapshot producer, never a wrapping game clock.
 unsigned long long generation;
 Evidence ownerThread, fxStateSupported, uiUnlocked, resourcesPinned;
 Evidence operation[COUNT];
 Context():offline(UNKNOWN),active(UNKNOWN),device(UNKNOWN),snapshot(UNKNOWN),
           idle(UNKNOWN),normalComplete(UNKNOWN),generation(0),
           ownerThread(UNKNOWN),fxStateSupported(UNKNOWN),uiUnlocked(UNKNOWN),
           resourcesPinned(UNKNOWN) {
  for(int i=0;i<COUNT;++i) operation[i]=UNKNOWN;
 }
};
// Retail visibility, pose synchronization and flush still mutate shared state.
inline bool presentationOperation(Operation o) {
 return o==VIEW_DRAW || o==SHADOW_DRAW || o==PARTICLE_DRAW || o==UI_DRAW ||
        o==PRESENT || o==RENDER_ENTRY || o==RENDER_EXIT;
}
inline bool allowedExtra(const Context &c) {
 if(c.offline!=SAFE || c.active!=SAFE || c.device!=SAFE ||
 c.snapshot!=SAFE || c.idle!=SAFE || c.normalComplete!=SAFE) return false;
 if(!c.generation || c.ownerThread!=SAFE || c.fxStateSupported!=SAFE ||
    c.uiUnlocked!=SAFE || c.resourcesPinned!=SAFE) return false;
 for(int i=0;i<COUNT;++i) {
    if(c.operation[i]==UNSAFE) return false;
    if(presentationOperation(static_cast<Operation>(i)) && c.operation[i]!=SAFE) return false;
 }
 return true;
}
inline bool execute(Pass p,Operation o,const Context &c) {
 if(o<SIMULATION || o>=COUNT) return false;
 if(p==NORMAL) return true;
 if(p!=EXTRA || !allowedExtra(c)) return false;
 return presentationOperation(o);
}
}
#endif
