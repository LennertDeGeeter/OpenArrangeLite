"""Run python check_layout.py for offline checks with a simulated Fusion API."""
import sys,types
from unittest.mock import MagicMock
a=types.ModuleType('adsk')
a.core=types.ModuleType('adsk.core')
a.fusion=types.ModuleType('adsk.fusion')
for m in (a,a.core,a.fusion):sys.modules[m.__name__]=m
for n in ('InputChangedEventHandler','CommandEventHandler','CommandCreatedEventHandler'):setattr(a.core,n,object)
a.core.HTMLEventHandler=object
a.core.Application=MagicMock()
a.core.ValueInput=MagicMock()
from OpenArrangeLite import OpenArrangeLite as mod
from OpenArrangeLite.OpenArrangeLite import bands, pack, fit
def rect(w,h,r=0):
    return w,h,[(0,h,0,w)],r
a=rect(40,20)
assert len(pack([[a]]*4,85,45,5,1))==1
assert len(pack([[a]]*4,84,45,5,1))==2
assert pack([[a,rect(20,40,1)]],20,40,0,1)[0][0][-1][-1]==1
try: pack([[a]],39,20,0,1)
except ValueError: pass
else: raise AssertionError
p=[(0,0),(10,0),(10,2),(0,2),(2,2),(2,10),(0,10)]
idx=[0,1,2,0,2,3,3,4,5,3,5,6]
l=(10,10,bands(p,idx,10,0.1),0)
r=(10,10,bands([(10-x,10-y) for x,y in p],idx,10,0.1),2)
assert len(pack([[l],[r]],13,10,.5,.1))==1
assert len(pack([[l],[r]],12,10,.5,.1))==2
print('6 tests OK')

mod.run(None)
assert mod._control.isPromoted and len(mod._handlers)==1
args=MagicMock()
mod.Create().notify(args)
args.command.commandInputs.addBoolValueInput.assert_any_call('manualCut','Optimise for manual cutting',True,'',False)
assert mod._live
mod._live=False
assert len(mod._session)==5
assert args.command.commandInputs.addSelectionInput.call_count==2
assert args.command.commandInputs.addValueInput.call_count==2
mod.plan=lambda inputs: (None,[1,2],[1],1,1,[],[[1,2]],True)
mod.place=MagicMock()
mod.Estimate().notify(args)
assert '2 components on 1 sheet' in args.command.commandInputs.itemById().text
mod.place.assert_not_called()
mod.Execute().notify(args)
mod.place.assert_called_once()
mod.Destroy().notify(args)
mod.stop(None)
assert not mod._session and not mod._handlers
mod.adsk.core.Application.get().userInterface.messageBox.assert_not_called()
print('Mock command lifecycle OK')

parts=[[rect(40,20)]]*3
sizes=[(85,25),(50,25)]
D=mod.distribute
assert list(map(len,D(parts,sizes,1,1,1)))==[2,1]
assert list(map(len,D(parts,sizes,1,1,1,[1,0,0])))==[2,1]
assert D(parts,sizes,1,1,1,[1,0,0])[1][0][0]==0
assert list(map(len,D(parts,[(50,25)],1,1,1)))==[1,1,1]
try: D(parts,sizes,1,1,1,[0,1,1])
except ValueError: pass
else: raise AssertionError
b=((0,0),(1,0),(0,1),10,10)
c=((10,0),(1,0),(0,1),10,10)
assert not mod.overlaps(b,c)
assert mod.contains((12,2),c) and not mod.contains((12,2),b)
assert mod.overlaps(b,((5,5),(0,1),(-1,0),10,10))
print('Multiple sheets, assignment, clearance, overflow and boundaries OK')
import importlib
mod=importlib.reload(mod)
core=mod.adsk.core
fusion=mod.adsk.fusion
fusion.DesignTypes=MagicMock()
fusion.TemporaryBRepManager=MagicMock()
core.Matrix3D=MagicMock()
design=MagicMock()
design.designType=fusion.DesignTypes.ParametricDesignType
root=design.rootComponent
source=MagicMock()
body=MagicMock()
srcmat=source.transform2
board=(MagicMock(),MagicMock(),MagicMock(),85,25)
for v in board[:3]: v.x,v.y=0.,0.
data=[(body,MagicMock(),MagicMock(),MagicMock(),MagicMock())]
args=(design,[(source,body)],[board],1,1,data,[[(0,0,0,rect(40,20))]])
from unittest.mock import PropertyMock
nested=root.occurrences.addNewComponent.return_value.component.occurrences.addNewComponent.return_value
type(nested).isGrounded=PropertyMock(side_effect=RuntimeError('invalid nested isGrounded'))
source.component.name='Zijwand links - 18 mm'
body.name='MDF paneel'
mod.place(args+(True,))
parent=root.occurrences.addNewComponent.return_value
child=parent.component.occurrences.addNewComponent.return_value
child.component.bRepBodies.add.assert_called_once()
assert child.component.name=='Zijwand links - 18 mm'
assert child.appearance is source.appearance
for parametric in (False, True):
    test_design=MagicMock()
    test_design.designType=mod.adsk.fusion.DesignTypes.ParametricDesignType if parametric else object()
    for override,finish in [(object(),object()),(None,object()),(None,None)]:
        src,solid,sheet=MagicMock(),MagicMock(),MagicMock()
        src.appearance,solid.appearance=override,finish
        new=sheet.component.occurrences.addNewComponent.return_value
        bodies=new.component.bRepBodies
        target=bodies.item.return_value if parametric else bodies.add.return_value
        new.appearance=target.appearance=None
        mod.new_copy(test_design,sheet,src,solid,srcmat,4)
        assert new.appearance is override
        assert target.appearance is (None if override else finish)
        assert src.appearance is override and solid.appearance is finish
print('Component override, body fallback and no appearance OK')
other=MagicMock()
mod.new_copy(design,other,None,body,srcmat,4)
assert other.component.occurrences.addNewComponent.return_value.component.name=='MDF paneel'
print('Original component and standalone body names OK')
root.bRepBodies.add.assert_not_called()
assert source.transform2 is srcmat
mod.place(args+(False,))
assert source.transform2 is core.Matrix3D.create.return_value
root.occurrences.addNewComponent.assert_called_once()
print('Mock nested copy and original move OK')
nested.assemblyContext.assemblyContext=None
nested.childOccurrences.count=0
nested.component.bRepBodies.count=1
nested.isGroundToParent=False
nested.joints.count=nested.asBuiltJoints.count=nested.rigidGroups.count=0
nested.isReferencedComponent=False
mod.check_free(nested)
assert not vars(type(nested))['isGrounded'].called
print('Nested check OK')

mod.clear_lists()
def board(x):
    def xy(x,y): return types.SimpleNamespace(x=x,y=y)
    return xy(x,0),xy(1,0),xy(0,1),85,25
def layout():
    items=[(None,types.SimpleNamespace(name='paneel '+str(i))) for i in range(3)]
    result=(None,items,[board(0),board(90)],2,1,None,D(parts,[(85,25)]*2,1,1,1),True)
    return mod.sync_lists(result,parts,1,1)
def move(i,n):
    mod.edit_rows('move',dict(rev=mod._basket['rev'],id=i,sheet=n))
layout()
move(0,1)
assert [i[0] for i in layout()[6][1]]==[0,2]
move(1,1)
assert mod._basket['message']
try: layout()
except ValueError: pass
else: raise AssertionError
move(2,0)
assert [i[0] for i in layout()[6][0]]==[2]
mod.edit_rows('reset',dict(rev=mod._basket['rev']))
assert [i[0] for i in layout()[6][0]]==[0,1]
print('Basket move, overflow, swap, reset OK')
assert len(D(parts,[(85,25)],1,1,1,allow_extra=True))==2
assert len(D(parts[:2],[(85,25)],1,1,1,allow_extra=False))==1
def invalid(inputs):
    return D(parts,[(85,25)],1,1,1,allow_extra=False)
mod.plan=invalid
evt=MagicMock()
mod.Estimate().notify(evt)
assert not evt.command.isOKButtonVisible
assert 'Too many components' in evt.command.commandInputs.itemById().text
mod.place=MagicMock()
mod.Execute().notify(evt)
assert evt.executeFailed
mod.place.assert_not_called()
print('Sheet limit and no partial placement OK')
fusion.CustomGraphicsCoordinates=MagicMock()
fusion.CustomGraphicsSolidColorEffect=MagicMock()
core.Color=MagicMock()
mod.plan=lambda inputs:args+(True,)
handler=mod.BasketEvent(evt.command.commandInputs,evt.command)
msg=MagicMock()
mod._live=False
msg.action='preview'
handler.notify(msg)
graphics=root.customGraphicsGroups.add.return_value
graphics.addLines.assert_called_once()
graphics.addBRepBody.assert_called_once()
assert mod._held
mod.Estimate().notify(evt)
graphics.deleteMe.assert_not_called()
mod.place.assert_not_called()
msg.action='release'
handler.notify(msg)
graphics.deleteMe.assert_called_once()
assert not mod._held and mod._preview is None
handler.notify(msg)
graphics.deleteMe.assert_called_once()
mod._live=False
msg.action='preview'
handler.notify(msg)
mod.Destroy().notify(evt)
assert not mod._held and graphics.deleteMe.call_count==2
print('Hold, refresh, release and cancel OK')
mod=importlib.reload(mod)
groups=[MagicMock(),MagicMock()]
root.occurrences.addNewComponent.side_effect=groups
mod.new_copy=MagicMock()
mod.place((design,[(source,body)]*3,args[2]*3,3,1,args[5]*3,
 [[(2,0,0,rect(40,20))],[],[(0,0,0,rect(40,20)),(1,41,0,rect(40,20))]],True))
assert [g.component.name for g in groups]==['Open Arranged Sheet 01 - 850 x 250 mm','Open Arranged Sheet 03 - 850 x 250 mm']
assert [(c.args[1],c.args[-1]) for c in mod.new_copy.call_args_list]==[(groups[0],2),(groups[1],0),(groups[1],1)]
print('Per-sheet membership and empty sheet numbering OK')

class Vec:
    def __init__(self,*coords): self.c=coords
    def copy(self): return Vec(*self.c)
    def vectorTo(self,p): return Vec(*(b-a for a,b in zip(self.c,p.c)))
    def scaleBy(self,k): self.c=tuple(a*k for a in self.c)
    def translateBy(self,v): self.c=tuple(a+b for a,b in zip(self.c,v.c))
    def dotProduct(self,v): return sum(a*b for a,b in zip(self.c,v.c))
bb=MagicMock()
bb.orientedMinimumBoundingBox.centerPoint=Vec(50,20,1)
entry=(bb,Vec(0,0,0),Vec(1,0,0),Vec(0,1,0),Vec(0,0,1))
back=mod.flipped_frame(entry)
def height(frame,p): return frame[1].vectorTo(p).dotProduct(frame[4])
assert height(back,Vec(20,15,0))==2
assert height(back,Vec(20,15,2))==0
assert height(back,Vec(20,15,.5))==1.5
assert [v.c for v in mod.flipped_frame(back)[1:]]==[v.c for v in entry[1:]]
vs=[(10,6,[(0,2,0,10),(2,6,0,3)],i) for i in range(4)]
fv=mod.flipped_variants(vs)
assert fv[0][2]==[(0,4,0,3),(4,6,0,10)]
assert fv[1][2]==[(0,2,0,10),(2,6,7,10)]
assert mod.flipped_variants(fv)==vs
mod.clear_lists()
layout()
def event(action,**kw): mod.edit_rows(action,dict(rev=mod._basket['rev'],**kw))
event('flip',id=0)
event('move',id=0,sheet=1)
assert [r['flip'] for r in mod._basket['rows']]==[True,False,False]
assert mod._basket['rows'][0]['sheet']==1
event('flip',id=0)
assert not mod._flips
event('flip',id=1)
event('reset')
assert not mod._flips and not any(r['flip'] for r in mod._basket['rows'])
print('Face height, pocket, reversed contours, sheet move and reset OK')
def sample(name):
    x=MagicMock()
    x.name=x.fullPathName=name
    x.assemblyContext=None
    x.isGrounded=False
    x.isGroundToParent=True
    x.isReferencedComponent=False
    x.component.bRepBodies.count=1
    x.childOccurrences.count=x.joints.count=x.asBuiltJoints.count=x.rigidGroups.count=0
    b=MagicMock()
    b.nativeObject=None
    b.name=name
    x.component.attributes.itemByName.return_value=None
    x.bRepBodies=[b]
    return x
x,y=sample('Door'),sample('Shelf')
fusion.Occurrence=MagicMock()
fusion.Occurrence.cast.side_effect=lambda o:o
obj=MagicMock()
obj.selectionCount=2
obj.selection.side_effect=lambda i:types.SimpleNamespace(entity=[x,y][i])
items=mod.selected(obj,False)
assert len(items)==2 and x.isGroundToParent
assert mod.move_status(items,False)[0] and x.isGroundToParent
y.joints.count=1
try: mod.prepare_originals(items)
except ValueError: pass
else: raise AssertionError
assert x.isGroundToParent and y.isGroundToParent
y.joints.count=0
y.isGroundToParent=False
y.isGrounded=True
mod.prepare_originals(items)
assert not x.isGroundToParent and not y.isGrounded
print('Grounded selection, automatic release and joint preflight OK')


for copies in [True,False]:
    x.isGroundToParent=True
    y.isGrounded=True
    mod.plan=lambda inputs: (design,items,[],0,1,[],[],copies)
    mod.place=MagicMock()
    e=MagicMock()
    e.executeFailed=False
    mod.Execute().notify(e)
    assert not e.executeFailed, e.executeFailedMessage
    mod.place.assert_called_once()
    assert x.isGroundToParent==copies and y.isGrounded==copies
print('Execute with and without copies OK')
mod=importlib.reload(mod)
pts=[(0,0),(10,0),(10,6),(0,6)]
idx=[0,1,2,0,2,3]
assert abs(mod.footprint(pts,idx+idx,6)-60)<1e-8
assert abs(mod.footprint(pts,idx[:3],6)-30)<1e-8
def ring():
    points=[];tri=[]
    for l,r,b,t in [(0,2,0,6),(8,10,0,6),(2,8,0,2),(2,8,4,6)]:
        tri.extend([k+len(points) for k in idx])
        points.extend([(l,b),(r,b),(r,t),(l,t)])
    return points,tri
assert abs(mod.footprint(*ring(),6)-48)<1e-7
mod.clear_lists()
layout()
mod._basket['areas']=[850,850,425]
assert mod.usage()==[80,20]
from unittest.mock import patch
with patch.object(mod,'distribute',wraps=mod.distribute) as spy:
    mod.validate_rows()
    spy.reset_mock()
    move(0,1)
    assert mod.usage()==[40,60] and spy.call_count==2
    spy.reset_mock()
    mod.edit_rows('flip',{'rev':mod._basket['rev'],'id':0})
    assert spy.call_count==1
    mod.validate_rows()
    assert spy.call_count==1
body=MagicMock()
body.revisionId='v1'
with patch.object(mod,'read_geometry',side_effect=lambda b:((b,),pts,idx,10,6,60,{})) as read:
    mod.panel(body,1,True)
    mod.panel(body,1,False)
    mod.panel(body,.5,True)
    assert read.call_count==1
    body.revisionId='v2'
    mod.panel(body,1,True)
    assert read.call_count==2
print('Projected area, holes, usage, incremental packing and revision invalidation OK')
mod.clear_lists()
mod._live=True
mod.plan=lambda inputs:args+(True,)
core.Matrix3D.create.return_value.asArray.return_value=[1,0,0]
mgr=fusion.TemporaryBRepManager.get.return_value
mgr.reset_mock()
mod.Estimate().notify(evt)
assert mod._preview is not None
obj=mod._objects[0][0]
mod.color=lambda c:c
mod.highlight(0)
assert obj.color==(137,203,250)
mod.highlight(-1)
assert obj.color==mod._objects[0][1]
mod.Estimate().notify(evt)
assert mgr.copy.call_count==1
mod.Destroy().notify(evt)
assert not mod._geometry and not mod._objects and not mod._transient
print('Live preview, hover, temporary body reuse and cleanup OK')
Vec.x=property(lambda v:v.c[0])
Vec.y=property(lambda v:v.c[1])
Vec.z=property(lambda v:v.c[2])
def cross(p,q):
    return Vec(p.y*q.z-p.z*q.y,p.z*q.x-p.x*q.z,p.x*q.y-p.y*q.x)
Vec.crossProduct=cross
cam=design.namedViews.homeNamedView.camera
cam.eye=Vec(1,-1,1)
cam.target=Vec(0,0,0)
cam.upVector=Vec(0,0,1)
home=mod.home_axes(design)
assert home==((1,1),1)
a=(Vec(0,0,0),Vec(1,0,0),Vec(0,1,0),244,122)
b=(Vec(244,122,0),Vec(-1,0,0),Vec(0,-1,0),244,122)
for right in [(1,1),(-1,1),(-1,-1),(1,-1),(0,1),(0,-1),(1,0),(-1,0)]:
 for side in [1,-1]:
    def coords(board):
        p,x,y,size=mod.label_frame(board,(right,side))
        assert x.x*right[0]+x.y*right[1]>0 and cross(x,y).z==side and p.z==0
        return p.c,x.c,y.c,size
    assert coords(a)==coords(b)
print('Fixed XY labels: Home camera, 8 directions, both faces and reversed sketch origins OK')

design=MagicMock()
design.designType=fusion.DesignTypes.ParametricDesignType
timeline=design.timeline
timeline.markerPosition=4
timeline.count=10
before=mod.history_start(design)
timeline.markerPosition=9
timeline.count=15
timeline.item.return_value.isGroup=False
timeline.item.return_value.parentGroup=None
if hasattr(mod,'_history_definition'):
    mod._history_definition=MagicMock()
    features=design.rootComponent.features.customFeatures
    mod.compact_history(design,before)
    features.add.assert_called_once()
    timeline.timelineGroups.add.assert_not_called()
    features.add.side_effect=RuntimeError('Unsupported timeline entries')
mod.compact_history(design,before)
timeline.timelineGroups.add.assert_called_once_with(4,8)
g=timeline.timelineGroups.add.return_value
assert g.name=='Open Arrange Lite' and g.isCollapsed
timeline.timelineGroups.add.reset_mock()
timeline.item.return_value.isGroup=True
mod.compact_history(design,before)
timeline.item.return_value.isGroup=False
timeline.markerPosition=8
mod.compact_history(design,before)
timeline.timelineGroups.add.assert_not_called()
design.designType=object()
assert mod.history_start(design) is None
print('Timeline range, collapse, group fallback and history guards OK')
import random
def panel_options(w,h,rotate=True):
    return [rect(w,h),rect(h,w,1)] if rotate else [rect(w,h)]
fronts=[panel_options(60,h) for h in (10,12,16,19,21)]
def manual_layout(parts,**kw):
    return mod.distribute(parts,[(244,122)],1,.5,1,manual=True,**kw)
strip=manual_layout(fronts)[0]
assert len(strip)==5 and all(x==0 and v[0]==60 for _,x,y,v in strip)
assert all(abs(b[2]-a[2]-a[3][1]-.5)<1e-6 for a,b in zip(strip,strip[1:]))
tall=manual_layout([panel_options(60,28)]*5)[0]
assert len(tall)==5 and all(y==0 and v[1]==60 for _,x,y,v in tall)
fixed=manual_layout([panel_options(60,28,False)]*5)[0]
assert all(v[-1]==0 for _,_,_,v in fixed)
parts4=[panel_options(w,h) for w,h in [(80,40),(60,50),(60,50),(40,20)]]
assert len(mod.greedy(parts4,[(102.5,102.5)],1,.5,1,None,True,[0,1,2,3],False))==2
assert len(mod.distribute(parts4,[(102.5,102.5)],1,.5,1,allow_extra=False))==1
try: manual_layout([panel_options(240,110)]*2,allow_extra=False)
except ValueError: pass
else: raise AssertionError
rng=random.Random(18)
for trial in range(60):
    items=[panel_options(rng.randint(35,106),rng.randint(12,65)) for _ in range(12)]
    baseline=mod.greedy(items,[(244,122)],1,.5,1,None,True,sorted(range(12),key=lambda i:-items[i][0][0]*items[i][0][1]),False)
    for mode in [True,False]:
        out=mod.distribute(items,[(244,122)],1,.5,1,manual=mode)
        if not mode: assert len(out)<=len(baseline)
        assert sorted(i for sh in out for i,*_ in sh)==list(range(12))
        for sh in out:
            for j,(i,x,y,v) in enumerate(sh):
                assert x>=0 and y>=0 and x+v[0]<=242 and y+v[1]<=120
                for _,a,b,r in sh[:j]:
                    assert x+v[0]+.5<=a or a+r[0]+.5<=x or y+v[1]+.5<=b or b+r[1]+.5<=y
print('Drawer strips, rotation, capacity, 2-to-1 example and 120 layout checks OK')
