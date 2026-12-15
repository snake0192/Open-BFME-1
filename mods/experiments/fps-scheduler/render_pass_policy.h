#ifndef BFME_RENDER_PASS_POLICY_H
#define BFME_RENDER_PASS_POLICY_H
namespace bfme_render {
enum Pass { NORMAL, EXTRA };
enum Evidence { UNKNOWN, SAFE, UNSAFE };
enum Operation { SIMULATION, CAMERA_UPDATE, PARTICLE_UPDATE, ANIMATION_ADVANCE,
 TERRAIN_TRACK_UPDATE, UI_UPDATE, OBJECT_FRAME_UPDATE, VIEW_DRAW,
 SHADOW_DRAW, PARTICLE_DRAW, UI_DRAW, PRESENT, COUNT };
struct Context {
 Evidence offline, active, device, snapshot, idle, normalComplete;
 Evidence operation[COUNT];
};
inline bool update(Operation o) {return o>=SIMULATION && o<=OBJECT_FRAME_UPDATE;}
inline bool allowedExtra(const Context &c) {
 if(c.offline!=SAFE || c.active!=SAFE || c.device!=SAFE ||
 c.snapshot!=SAFE || c.idle!=SAFE || c.normalComplete!=SAFE) return false;
 for(int i=VIEW_DRAW;i<COUNT;++i) if(c.operation[i]!=SAFE) return false;
 return true;
}
inline bool execute(Pass p,Operation o,const Context &c) {
 if(o<SIMULATION || o>=COUNT) return false;
 if(p==NORMAL) return true;
 if(p!=EXTRA || !allowedExtra(c)) return false;
 return !update(o);
}
}
#endif
