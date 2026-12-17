#include "owned_pose_snapshot.h"
#include <cassert>
using namespace bfme_render;
struct Resources {
    unsigned refs;
    bool available;
    Resources():refs(0),available(true) {}
    bool pin(unsigned) { if(!available) return false; ++refs; return true; }
    void release(unsigned) { assert(refs); --refs; }
};
int main() {
    Resources resources;
    {
        OwnedPoseSnapshotStore<Resources,2> store(resources);
        OwnedPose original={};
        original.identity.id=4;
        original.identity.incarnation=1;
        original.resource=2;
        assert(store.begin(false) && store.append(original) && store.publish(1));
        assert(resources.refs==1);
        assert(store.begin(true) && store.erase(original.identity));
        OwnedPose replacement=original;
        replacement.identity.incarnation=2;
        assert(store.append(replacement) && store.publish(2));
        assert(!store.read(1,0,original));
        OwnedPose found;
        assert(store.read(2,0,found) && found.identity.incarnation==2);
        assert(store.begin(true) && !store.erase(original.identity));
        assert(!store.publish(3) && resources.refs==1);
        assert(store.begin(true));
        replacement.identity.id=5;
        assert(store.append(replacement));
        replacement.identity.id=6;
        assert(!store.append(replacement) && !store.publish(3));
        assert(store.read(2,0,found) && resources.refs==1);
        resources.available=false;
        assert(!store.begin(true));
        store.invalidate();
        assert(!store.read(2,0,found) && resources.refs==0);
        resources.available=true;
        assert(store.begin(false) && store.append(original) && !store.publish(2));
        assert(store.begin(false) && store.append(original) && store.publish(3));
    }
    assert(resources.refs==0);
    assert(catmullRom(0,1,2,3,0)==1);
    assert(catmullRom(0,1,2,3,0.5f)==1.5f);
    assert(catmullRom(0,1,2,3,1)==2);
    OwnedPose translation={};
    for(unsigned i=0;i<2;++i)
        translation.matrix[i][0]=translation.matrix[i][5]=translation.matrix[i][10]=1;
    translation.matrix[1][3]=12;
    translation.matrix[1][7]=-8;
    translation.matrix[1][11]=4;
    float matrix[12];
    assert(interpolateTranslationMatrix(translation,0.5f,matrix));
    assert(matrix[0]==1 && matrix[5]==1 && matrix[10]==1);
    assert(matrix[3]==6 && matrix[7]==-4 && matrix[11]==2);
    translation.matrix[1][0]=0;
    assert(!interpolateTranslationMatrix(translation,0.5f,matrix));
}
