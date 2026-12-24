"""Open Arrange Lite. All lengths are in Fusion internal units (cm)."""
import math
import traceback

EPS = 1e-7
TOL = 0.01

def bands(points, indices, h, step):
    # Conservative horizontal spans for each strip of the projected triangle mesh.
    rows = [[math.inf, -math.inf] for _ in range(max(1, math.ceil(h/step)))]
    for i in range(0, len(indices), 3):
        tri = [points[k] for k in indices[i:i+3]]
        for (x,y),(u,v) in zip(tri, tri[1:]+tri[:1]):
            if y > v:
                x,y,u,v = u,v,x,y
            for j in range(max(0, int(y/step)), min(len(rows), int(v/step)+1)):
                if v-y < 1e-10:
                    a,b = x,u
                else:
                    slope = (u-x)/(v-y)
                    a = x+slope*(max(y,j*step)-y)
                    b = x+slope*(min(v,(j+1)*step)-y)
                r = rows[j]
                r[0],r[1] = min(r[0],a,b),max(r[1],a,b)
    # Merge identical strips, including long straight sides.
    out = []
    for j,(a,b) in enumerate(rows):
        if a>b:
            continue
        lo,hi = j*step,min(h,(j+1)*step)
        if out and abs(out[-1][1]-lo)<EPS and abs(out[-1][2]-a)<EPS and abs(out[-1][3]-b)<EPS:
            out[-1] = (out[-1][0],hi,min(a,out[-1][2]),max(b,out[-1][3]))
        else:
            out.append((lo,hi,a,b))
    if not out:
        raise ValueError('Empty panel projection.')
    return out

def fit(sheet, variant, W,H,g,step):
    w,h,rows,turn = variant
    if w>W+EPS or h>H+EPS:
        return None
    ys = {0.0,H-h}
    for _,x,y,(pw,ph,_,_) in sheet:
        ys.update((y,y+ph+g,y+ph-h))
    if len(rows)>1 or any(len(p[3][2])>1 for p in sheet):
        ys.update(i*step for i in range(int((H-h)/step)+1))
    for y in sorted(ys):
        if y < -EPS or y+h>H+EPS:
            continue
        x = 0.
        # Each overlapping pair of strips forbids an interval of x origins.
        blocked = []
        full = False
        for _,px,py,(pw,ph,other,_) in sheet:
            if y>=py+ph+g-EPS or py>=y+h+g-EPS:
                continue
            pad = g+2*TOL
            # Exact outer box clearance remains valid even for curved parts.
            start = 0
            for l,r,a,b in rows:
                while start<len(other) and py+other[start][1]+pad<=y+l:
                    start += 1
                for k in range(start,len(other)):
                    low,high,c,d = other[k]
                    if py+low>=y+r+pad:
                        break
                    left,right = max(px-w-g,px+c-b-pad),min(px+pw+g,px+d-a+pad)
                    if left < -EPS and right > W-w+EPS:
                        full = True
                        break
                    blocked.append((left,right))
                if full: break
            if full: break
        if full: continue
        for left,right in sorted(blocked):
            if left>=x-EPS:
                break
            x = max(x,right)
        if x+w<=W+EPS:
            return x,y
    return None

def pack(parts,W,H,g,step):
    sheets = []
    for index,variants in sorted(enumerate(parts), key=lambda p:-p[1][0][0]*p[1][0][1]):
        for n in range(len(sheets)+1):
            sheet = sheets[n] if n<len(sheets) else []
            choices = []
            for v in variants:
                pos = fit(sheet,v,W,H,g,step)
                if pos is not None:
                    x,y = pos
                    choices.append((y+v[1],x,y,v[3],v))
            if choices:
                _,x,y,_,v = min(choices)
                if not sheet:
                    sheets.append(sheet)
                sheet.append((index,x,y,v))
                break
        else:
            raise ValueError(f'Panel {index+1} exceeds the usable sheet area.')
    return sheets

def rectangle(profile):
    sketch = profile.parentSketch
    loops = profile.profileLoops
    if loops.count!=1 or loops.item(0).profileCurves.count!=4:
        raise ValueError('Select a rectangular profile without holes.')
    pts = []
    for curve in loops.item(0).profileCurves:
        line = adsk.core.Line3D.cast(curve.geometry)
        if not line:
            raise ValueError('A sheet must have four straight edges.')
        for p in (line.startPoint,line.endPoint):
            p = sketch.sketchToModelSpace(p)
            if all(p.distanceTo(q)>EPS for q in pts):
                pts.append(p)
    if len(pts)!=4:
        raise ValueError('Invalid rectangle.')
    o = pts[0]
    a,b,c = sorted(pts[1:],key=o.distanceTo)
    u,v = o.vectorTo(b),o.vectorTo(a)
    w,h = u.length,v.length
    u.normalize()
    v.normalize()
    if abs(u.dotProduct(v))>EPS or abs(c.distanceTo(a)-w)>EPS or abs(c.distanceTo(b)-h)>EPS:
        raise ValueError('Use a rectangle with right angles.')
    return o,u,v,w,h

def offset(p,*pairs):
    p = p.copy()
    for vec,length in pairs:
        t = vec.copy()
        t.scaleBy(length)
        p.translateBy(t)
    return p

def footprint(points,idx,height,samples=384):
    # Union of projected triangle intervals at evenly spaced strip midpoints.
    # Gaps remain empty and front/back faces are counted only once.
    dy=height/samples
    rows=[[] for _ in range(samples)]
    for i in range(0,len(idx),3):
        tri=[points[j] for j in idx[i:i+3]]
        (x0,y0),(x1,y1),(x2,y2)=sorted(tri,key=lambda p:p[1])
        if y2-y0<1e-10: continue
        slope=(x2-x0)/(y2-y0)
        for x,y,u,v in ((x0,y0,x1,y1),(x1,y1,x2,y2)):
            if v-y<1e-10: continue
            k=(u-x)/(v-y)
            for j in range(max(0,math.ceil(y/dy-.5)),min(samples,math.ceil(v/dy-.5))):
                level=(j+.5)*dy
                a,b=x0+slope*(level-y0),x+k*(level-y)
                rows[j].append((min(a,b),max(a,b)))
    total=0.
    for row in rows:
        end=-math.inf
        for a,b in sorted(row):
            if b>end:
                total+=b-max(a,end)
                end=b
    return total*dy

_geometry={}
_transient={}
_auto={}
_live=True
_objects={}
_highlight=-1

def reset_cache():
    _transient.clear()
    _geometry.clear()
    _auto.clear()

def panel(body,step,rotate):
    key=(body.entityToken,body.revisionId)
    record=_geometry.get(key)
    if record is None or not record[0][0].isValid:
        record=read_geometry(body)
        _geometry[key]=record
    entry,coords,idx,w,h,area,variants=record
    if step not in variants:
        options=[]
        for turn in range(4):
            options.append((w,h,bands(coords,idx,h,step),turn))
            coords=[(h-y,x) for x,y in coords]
            w,h=h,w
        variants.clear()
        variants[step]=options
    return entry,variants[step][:4 if rotate else 1],area,key

def read_geometry(body):
    box = body.orientedMinimumBoundingBox
    axes = sorted([(box.length,box.lengthDirection),(box.width,box.widthDirection),
                   (box.height,box.heightDirection)],key=lambda pair:-pair[0])
    (w,u),(h,v),(t,_) = axes
    z = u.crossProduct(v)
    center = box.centerPoint
    origin = offset(center,(u,-w/2),(v,-h/2),(z,-t/2))
    calc = body.meshManager.createMeshCalculator()
    calc.surfaceTolerance = TOL
    mesh = calc.calculate()
    idx = mesh.nodeIndices
    coords = []
    for p in mesh.nodeCoordinates:
        d = origin.vectorTo(p)
        coords.append((d.dotProduct(u),d.dotProduct(v)))
    return (body,origin,u,v,z),coords,idx,w,h,footprint(coords,idx,h),{}

import os
import adsk.core
import adsk.fusion

CMD = 'OpenArrangeLite_Arrange'
_handlers = []
_session = []
_control = None
_definition = None

_settings = {}
TAG = 'ArrangeLite03'
HINT = 'Select components and one or more rectangular XY profiles.'
def frame(board):
    p,u,v,w,h = board
    return (p.x,p.y),(u.x,u.y),(v.x,v.y),w,h

def dot(a,b):
    return a[0]*b[0]+a[1]*b[1]

def local(point,board):
    p,u,v,w,h = board
    d = point[0]-p[0],point[1]-p[1]
    return dot(d,u),dot(d,v)

def contains(point,board):
    x,y = local(point,board)
    return -EPS<=x<=board[3]+EPS and -EPS<=y<=board[4]+EPS

def overlaps(a,b):
    def span(board,axis):
        p,u,v,w,h = board
        s = dot(p,axis)
        x,y = w*dot(u,axis),h*dot(v,axis)
        return s+min(0,x)+min(0,y),s+max(0,x)+max(0,y)
    for axis in (a[1],a[2],b[1],b[2]):
        l,r = span(a,axis)
        x,y = span(b,axis)
        if r<=x+EPS or y<=l+EPS: return False
    return True

from collections import Counter
import time

def strip_layout(parts,sizes,margin,gap,allow_extra,assigned,horizontal,order,prefer_shared):
    # A strip runs the full usable length of the sheet. No neighbouring
    # component crosses a rip line. Crosscuts are spaced by the same gap.
    sheets=[[] for _ in sizes]
    strips=[[] for _ in sizes]
    def dims(v):
        return (v[1],v[0]) if horizontal else v[:2]
    def key(w): return round(w,6)
    freq=Counter(k for options in parts for k in {key(dims(v)[0]) for v in options})
    for i in order:
        targets=[assigned[i]] if assigned is not None else range(len(sheets)+int(allow_extra))
        choices=[]
        for n in targets:
            W,H=sizes[min(n,len(sizes)-1)]
            if horizontal: W,H=H,W
            W-=2*margin
            H-=2*margin
            cols=strips[n] if n<len(strips) else []
            edge=cols[-1][0]+cols[-1][1]+gap if cols else 0
            for v in parts[i]:
                width,length=dims(v)
                if width>W+EPS or length>H+EPS: continue
                rank=(-freq[key(width)],-width) if prefer_shared else (-width,-freq[key(width)])
                for j,(across,span,along) in enumerate(cols):
                    if width<=span+EPS and along+length<=H+EPS:
                        kind=0 if abs(width-span)<=EPS else 2
                        choices.append(((kind,n,rank,H-along-length,span-width,v[3]),n,j,v))
                if edge+width<=W+EPS:
                    choices.append(((1,n,rank,H-length,0,v[3]),n,len(cols),v))
            # Finish an existing strip first, but don't open a new sheet
            # while there is room on one that is already in use.
            if choices and (not horizontal or min(c[0][0] for c in choices)==0): break
            if choices and n==len(sheets)-1: break
        if not choices:
            raise ValueError('Too many components for straight strips on the selected sheets. Check sheet size, spacing and rotation.')
        _,n,j,v=min(choices,key=lambda c:c[0])
        if n==len(sheets):
            sheets.append([])
            strips.append([])
        cols=strips[n]
        width,length=dims(v)
        if j==len(cols):
            edge=cols[-1][0]+cols[-1][1]+gap if cols else 0
            cols.append([edge,width,0])
        across,span,along=cols[j]
        x,y=(along,across) if horizontal else (across,along)
        sheets[n].append((i,x,y,v))
        cols[j][2]=along+length+gap
    matches=0
    repeated=0
    for sheet in sheets:
        counts=Counter()
        for i,x,y,v in sheet:
            width,length=dims(v)
            pos=y if horizontal else x
            counts[(pos,key(width))]+=1
        matches+=sum(c-1 for c in counts.values())
        repeated+=sum((c-1)*width for (_,width),c in counts.items())
    return sheets,(-matches,-repeated,sum(map(len,strips)),int(horizontal))

def layout_score(sheets,sizes):
    used=area=occupied=0
    for n,sheet in enumerate(sheets):
        if not sheet: continue
        w,h=sizes[min(n,len(sizes)-1)]
        used+=1
        area+=w*h
        right=max(x+v[0] for _,x,y,v in sheet)
        top=max(y+v[1] for _,x,y,v in sheet)
        occupied+=right*top
    return used,len(sheets)-len(sizes),area,occupied

def distribute(parts,sizes,margin,gap,step,assigned=None,allow_extra=True,manual=False):
    if not parts: return [[] for _ in sizes]
    # The first standard candidate is the original v0.6.4 layout.
    dims=[(max(p[0][:2]),min(p[0][:2])) for p in parts]
    freq=Counter(v for pair in dims for v in set(map(lambda x:round(x,6),pair)))
    def score(i):
        w,h=dims[i]
        return max(freq[round(w,6)],freq[round(h,6)]),w,h
    keys=[lambda i:dims[i][0]*dims[i][1],lambda i:dims[i],
          lambda i:dims[i][::-1],score,lambda i:sum(dims[i])]
    orders=[]
    for f in keys:
        indices=sorted(range(len(parts)),key=f,reverse=True)
        if indices not in orders: orders.append(indices)
    best=None
    error=None
    start=time.monotonic()
    if manual:
        trials=((order,horizontal,shared) for order in orders
                for horizontal in (False,True) for shared in (True,False))
    else:
        trials=((order,left,False) for left in (False,True) for order in orders)
    for order,axis,shared in trials:
        # Keep extra searches bounded on large meshes. No time-based
        # cutoff for manual edits or failed attempts.
        if not manual and best and time.monotonic()-start>.35: break
        try:
            if manual:
                sheets,strip_score=strip_layout(parts,sizes,margin,gap,allow_extra,assigned,axis,order,shared)
            else:
                sheets=greedy(parts,sizes,margin,gap,step,assigned,allow_extra,order,axis)
                strip_score=()
        except ValueError as exc:
            error=exc
            continue
        used,extra,area,extent=layout_score(sheets,sizes)
        rank=(used,extra,area,strip_score,extent)
        if best is None or rank<best[0]: best=rank,sheets
    if best is None: raise error
    return best[1]


def greedy(parts,sizes,margin,gap,step,assigned,allow_extra,order,left):
    sheets = [[] for _ in sizes]
    for i in order:
        targets = [assigned[i]] if assigned is not None else range(len(sheets)+int(allow_extra))
        for n in targets:
            w,h = sizes[min(n,len(sizes)-1)]
            sheet = sheets[n] if n<len(sheets) else []
            choices = []
            for v in parts[i]:
                pt = fit(sheet,v,w-2*margin,h-2*margin,gap,step)
                if pt is not None:
                    x,y = pt
                    choices.append((y+v[1],x,y,v[3],v))
            if choices:
                _,x,y,_,v = min(choices,key=lambda c:(c[1]+c[4][0],c[2],c[3])) if left else min(choices)
                if n==len(sheets): sheets.append(sheet)
                sheet.append((i,x,y,v))
                break
        else:
            if assigned is not None:
                raise ValueError(f'Sheet {assigned[i]+1} is too full. Move a panel to another sheet or adjust spacing.')
            if not allow_extra:
                raise ValueError('Too many components for the selected sheets, or a component is too large. Remove components, select more sheets or enable Automatically add sheets. Nothing placed.')
            raise ValueError(f'Panel {i+1} does not fit on the selected sheets.')
    return sheets

def group(occ):
    return occ and occ.component.attributes.itemByName(TAG,'group') is not None

def check_free(occ):
    if not occ:
        raise ValueError('Moving originals requires individual components. Enable Create copies for root bodies.')
    parent = occ.assemblyContext
    if parent and (not group(parent) or parent.assemblyContext):
        raise ValueError('Enable Create copies for nested components.')
    if occ.childOccurrences.count or occ.component.bRepBodies.count!=1:
        raise ValueError(f'{occ.name} must contain one body and no child components.')
    if occ.isReferencedComponent:
        raise ValueError(f'{occ.name} is linked. Enable Create copies.')
    if occ.joints.count or occ.asBuiltJoints.count or occ.rigidGroups.count:
        raise ValueError(f'{occ.name} has joints or belongs to a rigid group. Enable Create copies.')
    # Pin is only available for top-level occurrences.
    return (parent is None and occ.isGrounded, occ.isGroundToParent)

def move_checks(items):
    locks=[]
    for occ,body in items:
        try:
            pin,ground=check_free(occ)
        except RuntimeError as err:
            raise ValueError(f'Cannot verify constraints on {occ.name}. Enable Create copies. {err}') from err
        if pin or ground:
            locks.append((occ,pin,ground))
    return locks

def prepare_originals(items):
    # Check every occurrence before changing the first one. Fusion rolls back
    # the command transaction on executeFailed, including any released locks.
    locks=move_checks(items)
    for occ,pin,ground in locks:
        try:
            # Ground to Parent and Pin are separate constraints. Re-read the
            # top-level pin after changing the parent relationship.
            if ground:
                occ.isGroundToParent=False
            if occ.assemblyContext is None and occ.isGrounded:
                occ.isGrounded=False
        except RuntimeError as err:
            raise ValueError(f'{occ.name}: Fusion could not release grounding. {err}') from err
    return locks

def verify_moves(moves):
    for occ,mat in moves:
        if not occ.transform2.isEqualTo(mat):
            raise RuntimeError(f'{occ.name}: Fusion did not keep the requested position. Check Pin, Ground to Parent and assembly constraints.')

def verify_released(locks):
    for occ,_,_ in locks:
        pin,ground=check_free(occ)
        if pin or ground:
            kind=' and '.join(k for k,v in [('Pin',pin),('Ground to Parent',ground)] if v)
            raise RuntimeError(f'{occ.name}: Fusion still reports {kind} after release. In the Browser, right-click the component and turn off {kind} manually, or use Create copies.')

def move_status(items,copy):
    if copy: return True,'Create copies'
    try:
        locks=move_checks(items)
    except Exception as exc:
        return False,str(exc)
    if locks:
        return True,f'Move originals. {len(locks)} will remain unpinned or ungrounded after OK.'
    return True,'Move originals'

def selected(objects,copy):
    seen = set()
    items = []
    def add(occ,b):
        if not b.isSolid: return
        native = b.nativeObject or b
        key = (occ.fullPathName if occ else '',native.entityToken)
        if key in seen: return
        seen.add(key)
        items.append((occ,native))
    for i in range(objects.selectionCount):
        obj = objects.selection(i).entity
        occ = adsk.fusion.Occurrence.cast(obj)
        if occ:
            if occ.childOccurrences.count and not group(occ):
                raise ValueError('Select individual components instead of the entire assembly.')
            for child in (occ.childOccurrences if group(occ) else [occ]):
                for b in child.bRepBodies: add(child,b)
        else:
            b = adsk.fusion.BRepBody.cast(obj)
            if b: add(b.assemblyContext,b)
    if not items: raise ValueError('Select at least one solid component or body.')
    return items

import json
from pathlib import Path
_basket = {}

def clear_lists():
    rev = _basket.get('rev',0)+1
    _basket.clear()
    _basket.update(rev=rev, rows=[], sizes=[], message='', manual=False)

def payload():
    d={k:_basket[k] for k in ('rev','rows','sizes','message','manual')}
    d.update(live=_live,usage=usage())
    return json.dumps(d)

def usage():
    areas=_basket.get('areas',[])
    rows=_basket['rows']
    if not rows or len(areas)!=len(rows) or _basket['message']: return []
    used=[0.]*len(_basket['sizes'])
    for row,area in zip(rows,areas): used[row['sheet']]+=area
    return [100*a/(w*h) for a,(w,h) in zip(used,_basket['sizes'])]

def push(inputs):
    inputs.itemById('baskets').sendInfoToHTML('layout',payload())

def flipped_variants(variants):
    # Half turn about the long local axis before the in-plane quarter turns.
    result=[]
    for w,h,rows,turn in variants:
        if turn%2:
            mirrored=[(lo,hi,w-right,w-left) for lo,hi,left,right in rows]
        else:
            mirrored=[(h-hi,h-lo,left,right) for lo,hi,left,right in reversed(rows)]
        result.append((w,h,mirrored,turn))
    return result

def flipped_frame(entry):
    body,origin,u,v,z=entry
    # The opposite corner on the back becomes the new origin. Reversing two
    # axes preserves handedness and keeps the lower face on the sheet.
    center=body.orientedMinimumBoundingBox.centerPoint
    d=origin.vectorTo(center)
    corner=offset(origin,(v,2*d.dotProduct(v)),(z,2*d.dotProduct(z)))
    back_v,back_z=v.copy(),z.copy()
    back_v.scaleBy(-1)
    back_z.scaleBy(-1)
    return body,corner,u,back_v,back_z

_flips=set()

def validate_rows():
    b = _basket
    try:
        sheets=[]
        cache=b.setdefault('manual_cache',{})
        for n,size in enumerate(b['sizes']):
            members=tuple((r['id'],r['flip']) for r in b['rows'] if r['sheet']==n)
            if n not in cache or cache[n][0]!=members:
                variants=[flipped_variants(b['parts'][i]) if flip else b['parts'][i] for i,flip in members]
                try:
                    one=distribute(variants,[size],b['m'],b['g'],b['step'],allow_extra=False,manual=b.get('manual_cut',False))[0]
                except ValueError:
                    raise ValueError(f'Sheet {n+1} is too full. Move a component or adjust spacing.')
                cache[n]=(members,[(members[i][0],x,y,v) for i,x,y,v in one])
            sheets.append(cache[n][1])
        b['message'] = ''
        return sheets
    except ValueError as exc:
        b['message'] = str(exc)
        return None

def edit_rows(action, data):
    b = _basket
    if data.get('rev')!=b['rev'] or not b['rows']: return
    if action=='reset':
        _flips.clear()
        for row,n in zip(b['rows'],b['auto']):
            row.update(sheet=n,flip=False)
        b['manual']=False
        b['message']=''
    elif action=='flip':
        i=data['id']
        if not 0<=i<len(b['rows']): return
        row=b['rows'][i]
        row['flip']=not row['flip']
        k=b['key'][0][i]
        if row['flip']: _flips.add(k)
        else: _flips.discard(k)
        b['manual']=True
        validate_rows()
    elif action=='move':
        i,n=data['id'],data['sheet']
        if not (0<=i<len(b['rows']) and 0<=n<len(b['sizes'])): return
        b['rows'][i]['sheet']=n
        b['manual']=True
        validate_rows()
    b['rev']+=1

def sync_lists(result,parts,g,step,manual_cut=False):
    _,items,boards,initial,m,data,sheets,copy=result
    sizes=[board[3:] for board in boards]
    key=([(o.fullPathName if o else '',body.name) for o,body in items],
         [frame(board) for board in boards],m,g,initial)
    if _basket.get('key')!=key:
        if _basket.get('manual'):
            raise ValueError('Selection changed. Reset the layout and check the sheets.')
        clear_lists()
        auto=[0]*len(items)
        for n,sheet in enumerate(sheets):
            for i,*_ in sheet: auto[i]=n
        rows=[]
        for i,(occ,body) in enumerate(items):
            name=occ.name if occ else body.name
            if occ and occ.component.bRepBodies.count>1: name+=' / '+body.name
            w,h=parts[i][0][:2]
            rows.append(dict(id=i,name=name,size=f'{w*10:.1f} × {h*10:.1f}',sheet=auto[i],flip=key[0][i] in _flips))
        _basket.update(key=key,rows=rows,sizes=sizes,auto=auto,manual=any(r['flip'] for r in rows))
    _basket.update(parts=parts,m=m,g=g,step=step,manual_cut=manual_cut)
    if _basket['manual']:
        edited=validate_rows()
        if edited is None: raise ValueError(_basket['message'])
        sheets[:]=edited
    if any(row['flip'] for row in _basket['rows']):
        adjusted=tuple(flipped_frame(entry) if row['flip'] else entry
                       for entry,row in zip(data,_basket['rows']))
        return result[:5]+(adjusted,)+result[6:]
    return result

class BasketEvent(adsk.core.HTMLEventHandler):
    def __init__(self,inputs,cmd):
        super().__init__()
        self.cmd=cmd
        self.inputs=inputs
    def notify(self,args):
        global _held
        if args.action=='hover':
            args.returnData='OK'
            try:
                d=json.loads(args.data)
                if _live and d.get('rev')==_basket.get('rev'):
                    highlight(d['id'])
            except Exception:
                adsk.core.Application.get().log(traceback.format_exc())
            return
        if args.action not in ('ready','move','flip','reset','preview','release'): return
        try:
            if args.action in ('preview','release'):
                args.returnData='OK'
                if _live: return
                if args.action=='release':
                    end_hold()
                    return
                try:
                    _held=True
                    show_preview(plan(self.inputs))
                except Exception as exc:
                    end_hold()
                    if not isinstance(exc,ValueError):
                        adsk.core.Application.get().log(traceback.format_exc())
                    report(self.inputs,str(exc) if isinstance(exc,ValueError) else 'Preview failed. Check the Fusion log.')
                return
            elif args.action!='ready':
                end_hold()
                edit_rows(args.action,json.loads(args.data))
                inputs=self.inputs
                copy=inputs.itemById('copies').value
                allowed,reason=move_status(selected(inputs.itemById('panels'),copy),copy)
                self.cmd.isOKButtonVisible = allowed and not bool(_basket['message'])
                if _live and not _basket['message']:
                    try: show_preview(plan(inputs))
                    except Exception as exc:
                        clear_preview()
                        adsk.core.Application.get().log(traceback.format_exc())
                        report(inputs,'Preview unavailable: '+str(exc))
                        args.returnData=payload()
                        return
                count=len({r['sheet'] for r in _basket['rows']})
                report(self.inputs,_basket['message'] or f'Using {count} of {len(_basket["sizes"])} sheets.\n{reason}')
            args.returnData=payload()
        except Exception:
            adsk.core.Application.get().log(traceback.format_exc())
            args.returnData=payload()


def plan(inputs):
    design = adsk.fusion.Design.cast(adsk.core.Application.get().activeProduct)
    if not design or not design.isRootComponentActive:
        raise ValueError('Activate the root component first.')
    root = design.rootComponent
    copy = inputs.itemById('copies').value
    items = selected(inputs.itemById('panels'),copy)
    plates = inputs.itemById('plate')
    if not plates.selectionCount: raise ValueError(HINT)
    boards = []
    for i in range(plates.selectionCount):
        profile = plates.selection(i).entity
        o,u,v,w,h = rectangle(profile)
        if profile.parentSketch.parentComponent!=root or max(abs(u.z),abs(v.z),abs(o.z))>EPS:
            raise ValueError('Use rectangular profiles on the root XY plane.')
        if u.crossProduct(v).z<0:
            o = offset(o,(v,h))
            v.scaleBy(-1)
        board = (o,u,v,w,h)
        if any(overlaps(frame(board),frame(b)) for b in boards):
            raise ValueError('Selected sheets overlap.')
        boards.append(board)
    margin,gap = [inputs.itemById(k) for k in ('margin','gap')]
    if not (margin.isValidExpression and gap.isValidExpression):
        raise ValueError('Check both spacing values.')
    m,g = margin.value,gap.value
    if min(m,g)<0 or not math.isfinite(m+g) or any(min(b[3:])<=2*m for b in boards):
        raise ValueError('Check spacing and sheet dimensions.')
    step = max(0.3,max(b[3] for b in boards)/300)
    rotate = inputs.itemById('rotate').value
    data,parts,areas,keys=zip(*(panel(b,step,rotate) for occ,b in items))
    sizes=tuple(b[3:] for b in boards)
    extra=inputs.itemById('autoSheets').value
    manual=inputs.itemById('manualCut').value
    signature=keys,sizes,m,g,step,rotate,extra,manual
    if _auto.get('key')!=signature:
        automatic=distribute(parts,sizes,m,g,step,allow_extra=extra,manual=manual)
        _auto.update(key=signature,sheets=automatic)
        _basket.pop('manual_cache',None)
    sheets=list(_auto['sheets'])
    initial = len(boards)
    while len(boards)<len(sheets):
        o,u,v,w,h = boards[-1]
        while True:
            o = offset(o,(u,w+5))
            board = o,u,v,w,h
            if not any(overlaps(frame(board),frame(b)) for b in boards): break
        boards.append(board)
    result=sync_lists((design,items,boards,initial,m,data,sheets,copy),parts,g,step,manual)
    _basket['areas']=areas
    return result

def new_copy(design,parent,source,body,mat,i):
    child = parent.component.occurrences.addNewComponent(mat)
    if child.isGroundToParent: child.isGroundToParent = False
    # Fusion only exposes isGrounded for top-level occurrences.
    comp = child.component
    comp.name = source.component.name if source else body.name
    tmp = adsk.fusion.TemporaryBRepManager.get().copy(body)
    feature = None
    if design.designType==adsk.fusion.DesignTypes.ParametricDesignType:
        feature = comp.features.baseFeatures.add()
        if not feature.startEdit(): raise RuntimeError('Cannot start editing the panel copy.')
    try:
        result = comp.bRepBodies.add(tmp,feature) if feature else comp.bRepBodies.add(tmp)
        if not result: raise RuntimeError('Cannot create the panel copy.')
        result.name = body.name
    finally:
        if feature: feature.finishEdit()

    # Apply the appearance after Fusion has created the persistent result body.
    try:
        override = source.appearance if source else None
        if override is not None:
            child.appearance = override
        else:
            appearance = body.appearance
            if appearance is not None:
                target = comp.bRepBodies.item(0) if feature else result
                target.appearance = appearance
    except (RuntimeError, ValueError, TypeError):
        adsk.core.Application.get().log('Could not copy appearance for ' + comp.name + '\n' + traceback.format_exc())

def transforms(result):
    _,_,boards,_,m,data,sheets,_ = result
    for n,sheet in enumerate(sheets):
        base,U,V,_,_ = boards[n]
        Z = U.crossProduct(V)
        for i,x,y,(w,h,_,turn) in sheet:
            body,origin,u,v,z = data[i]
            negU,negV = U.copy(),V.copy()
            negU.scaleBy(-1)
            negV.scaleBy(-1)
            a,b,dx,dy = [(U,V,0,0),(V,negU,w,0),(negU,negV,w,h),(negV,U,0,h)][turn]
            target = offset(base,(U,x+m+dx),(V,y+m+dy))
            mat = adsk.core.Matrix3D.create()
            if not mat.setToAlignCoordinateSystems(origin,u,v,z,target,a,b,Z):
                raise RuntimeError('Panel transform failed.')
            yield i,body,mat

_preview = None
_held = False

def end_hold():
    global _held
    _held = False
    if _preview is not None:
        clear_preview()
        adsk.core.Application.get().activeViewport.refresh()

def color(rgb):
    return adsk.fusion.CustomGraphicsSolidColorEffect.create(adsk.core.Color.create(*rgb,255))

def highlight(index):
    global _highlight
    if index==_highlight: return
    if _preview is None or not _preview.isValid: return
    for i in (_highlight,index):
        if i in _objects:
            obj,normal=_objects[i]
            if obj.isValid:
                obj.color=color((137,203,250) if i==index else normal)
    _highlight=index
    adsk.core.Application.get().activeViewport.refresh()

def clear_preview():
    global _preview,_highlight
    _objects.clear()
    _highlight=-1
    if _preview is not None and _preview.isValid:
        _preview.deleteMe()
    _preview = None

def home_axes(design):
    # Read the saved Home camera without applying it or changing the viewport.
    try:
        camera=design.namedViews.homeNamedView.camera
        direction=camera.eye.vectorTo(camera.target)
        right=direction.crossProduct(camera.upVector)
        if math.hypot(right.x,right.y)>EPS:
            return (right.x,right.y), (-1 if direction.z>0 else 1)
    except (AttributeError,RuntimeError,TypeError):
        pass
    return (1.,0.),1

def label_frame(board,home):
    base,u,v,w,h=board
    right,side=home
    # Pick the edge with the strongest projection to screen right in Home.
    # Prefer the longer edge in the standard isometric view.
    a=right[0]*u.x+right[1]*u.y
    b=right[0]*v.x+right[1]*v.y
    if abs(b)>abs(a)+EPS:
        x,y,length=v.copy(),u.copy(),h
        if b<0: x.scaleBy(-1)
        if (b>=0)==(side>0): y.scaleBy(-1)
    else:
        x,y,length=u.copy(),v.copy(),w
        if a<0: x.scaleBy(-1)
        if (a>=0)!=(side>0): y.scaleBy(-1)
    center=offset(base,(u,w/2),(v,h/2))
    depth=h if length==w else w
    size=min(length/25, min(w,h)/9, 4.5)
    origin=offset(center,(x,-length*.46),(y,depth/2+size*1.65))
    return origin,x,y,size

def show_preview(result):
    global _preview
    clear_preview()
    root=result[0].rootComponent
    mgr=adsk.fusion.TemporaryBRepManager.get()
    _preview=root.customGraphicsGroups.add()
    try:
        percentages=usage()
        home=home_axes(result[0]) if percentages else None
        for n,(base,u,v,w,h) in enumerate(result[2]):
            points=[]
            for x,y in [(0,0),(w,0),(w,h),(0,h),(0,0)]:
                points.extend(offset(base,(u,x),(v,y)).asArray())
            line=_preview.addLines(adsk.fusion.CustomGraphicsCoordinates.create(points),[],True)
            line.weight=2
            line.isSelectable=False
            if n<len(percentages):
                try:
                    anchor,xaxis,yaxis,size=label_frame(result[2][n],home)
                    matrix=adsk.core.Matrix3D.create()
                    matrix.setWithCoordinateSystem(anchor,xaxis,yaxis,xaxis.crossProduct(yaxis))
                    count=len(result[6][n])
                    text=f'Sheet {n+1:02d}  |  {count} pcs  |  ~{percentages[n]:.1f}%'
                    label=_preview.addText(text,'Arial',size,matrix)
                    label.isSelectable=False
                    label.color=color((32,87,129))
                    label.isBold=True
                    label.depthPriority=10
                except Exception:
                    adsk.core.Application.get().log(traceback.format_exc())
        for i,body,mat in transforms(result):
            key=(body.entityToken,body.revisionId,tuple(mat.asArray()))
            stored=_transient.get(i)
            if stored and stored[0]==key and stored[1].isValid:
                tmp=stored[1]
            else:
                tmp=mgr.copy(body)
                if not mgr.transform(tmp,mat):
                    raise RuntimeError('Preview transform failed.')
                _transient[i]=(key,tmp)
            obj=_preview.addBRepBody(tmp)
            obj.isSelectable=False
            rgb=[(32,87,129),(52,111,157),(57,119,163),(40,100,147)][i%4]
            obj.color=color(rgb)
            _objects[i]=(obj,rgb)
        adsk.core.Application.get().activeViewport.refresh()
    except Exception:
        clear_preview()
        raise

def place(result):
    design,items,boards,initial,m,data,sheets,copy = result
    root = design.rootComponent
    parents = {}
    if copy:
        for index,sheet in enumerate(sheets,1):
            if not sheet:
                continue
            board = boards[index-1]
            parent = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
            comp = parent.component
            w,h = [f'{v*10:.2f}'.rstrip('0').rstrip('.') for v in board[3:]]
            comp.name = f'Open Arranged Sheet {index:02d} - {w} x {h} mm'
            comp.attributes.add(TAG,'group','1')
            # Store the XY frame in Fusion units for future sheet exports.
            comp.attributes.add(TAG,'sheet',json.dumps(dict(number=index,frame_cm=frame(board))))
            for panel_index,*_ in sheet:
                parents[panel_index] = parent
    moves = []
    for i,body,mat in transforms(result):
        occ = items[i][0]
        if copy:
            new_copy(design,parents[i],occ,body,mat,i)
        else:
            moves.append((occ,mat))
    for occ,mat in moves:
        try:
            occ.transform2 = mat
        except RuntimeError as err:
            raise RuntimeError(f'{occ.name}: Fusion could not move the original. {err}') from err
    if moves:
        if design.designType==adsk.fusion.DesignTypes.ParametricDesignType and design.snapshots.hasPendingSnapshot:
            design.snapshots.add()
        verify_moves(moves)
    if len(boards)>initial:
        extra = root.sketches.add(root.xYConstructionPlane)
        extra.name = 'Open Arrange Lite - Extra sheets'
        for base,U,V,W,H in boards[initial:]:
            pts = [extra.modelToSketchSpace(offset(base,(U,x),(V,y))) for x,y in [(0,0),(W,0),(W,H),(0,H)]]
            for a,b in zip(pts,pts[1:]+pts[:1]):
                extra.sketchCurves.sketchLines.addByTwoPoints(a,b)

def connect(event, handler, refs):
    if not event.add(handler):
        raise RuntimeError('Could not attach the Fusion event handler.')
    refs.append(handler)

def report(inputs, message):
    status = inputs.itemById('estimate')
    if status.text != message:
        status.text = message

class Changed(adsk.core.InputChangedEventHandler):
    def notify(self, args):
        global _live
        if args.input.id=='live':
            _live=args.inputs.itemById('live').value
            if not _live: end_hold()
            push(args.inputs)
            return
        if args.input.id not in ('estimate','baskets'):
            end_hold()
            if args.input.id=='copies':
                return
            if args.input.id=='panels':
                _transient.clear()
            clear_lists()
            push(args.inputs)
            report(args.inputs, HINT)

class Estimate(adsk.core.CommandEventHandler):
    def notify(self, args):
        inputs = args.command.commandInputs
        try:
            result = plan(inputs)
            if _held:
                # Fusion can invalidate transient graphics on a preview refresh.
                if _preview is None or not _preview.isValid:
                    show_preview(result)
                return
            push(inputs)
            _,items,boards,initial,_,_,sheets,copy = result
            count = sum(bool(s) for s in sheets)
            label = 'sheet' if count == 1 else 'sheets'
            allowed,action = move_status(items,copy)
            args.command.isOKButtonVisible = allowed
            extra = len(boards)-initial
            suffix = f' (+{extra} extra)' if extra else ''
            report(inputs, f'{len(items)} components on {count} {label}{suffix}\n{action}')
            if _live:
                try: show_preview(result)
                except Exception:
                    adsk.core.Application.get().log(traceback.format_exc())
                    report(inputs,'Live preview failed. Disable Live preview to continue.')
            else: clear_preview()
        except ValueError as exc:
            clear_preview()
            args.command.isOKButtonVisible = False
            push(inputs)
            report(inputs, str(exc))
        except Exception:
            adsk.core.Application.get().log(traceback.format_exc())
            clear_preview()
            args.command.isOKButtonVisible=False
            report(inputs,'Layout failed. Check the profiles and panel selection.')


def history_start(design):
    if design is None or design.designType != adsk.fusion.DesignTypes.ParametricDesignType:
        return None
    t=design.timeline
    return (t.markerPosition,t.count)

def compact_history(design,before):
    if before is None:
        return
    try:
        start,old_count=before
        t=design.timeline
        added=t.count-old_count
        if added<1 or t.markerPosition!=start+added:
            return
        end=start+added-1
        for index in range(start,end+1):
            item=t.item(index)
            if item.isGroup or item.parentGroup:
                return
        
        if added>1:
            group=t.timelineGroups.add(start,end)
            if group:
                group.name='Open Arrange Lite'
                group.isCollapsed=True
    except Exception:
        # Cosmetic grouping must not roll back an otherwise successful layout.
        adsk.core.Application.get().log(traceback.format_exc())

class Execute(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            inputs = args.command.commandInputs
            result = plan(inputs)
            end_hold()
            before=history_start(result[0])
            locks=[]
            if not result[-1]:
                locks=prepare_originals(result[1])
            place(result)
            verify_released(locks)
            compact_history(result[0],before)
            _settings.update(live=_live,autoSheets=inputs.itemById('autoSheets').value, margin=inputs.itemById('margin').value, gap=inputs.itemById('gap').value, rotate=inputs.itemById('rotate').value)
        except Exception as exc:
            args.executeFailed = True
            args.executeFailedMessage = str(exc) or 'Placement failed.'
            adsk.core.Application.get().log(traceback.format_exc())
            return
        adsk.core.Application.get().activeViewport.fit()

class Destroy(adsk.core.CommandEventHandler):
    def notify(self, args):
        end_hold()
        reset_cache()
        _session.clear()
        _flips.clear()
        clear_lists()

class Create(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        try:
            global _live
            _live=_settings.get('live',True)
            reset_cache()
            cmd = args.command
            _flips.clear()
            clear_lists()
            cmd.setDialogInitialSize(475,745)
            cmd.isExecutedWhenPreEmpted = False
            inputs = cmd.commandInputs
            auto=inputs.addBoolValueInput('autoSheets','Automatically add sheets',True,'',_settings.get('autoSheets',True))
            auto.tooltip='Repeat the last selected sheet size if needed. When off, all components must fit on the selected sheets.'
            copies = inputs.addBoolValueInput('copies','Create copies',True,'',True)
            copies.tooltip = 'Turn off to move originals. OK automatically releases Pin and Ground to Parent. Components stay released.'
            panels = inputs.addSelectionInput('panels','Components','Select individual components or solid bodies')
            panels.addSelectionFilter('SolidBodies')
            panels.addSelectionFilter('Occurrences')
            panels.setSelectionLimits(1,0)
            plate = inputs.addSelectionInput('plate','Target sheets','Select rectangular profiles')
            plate.addSelectionFilter('Profiles')
            plate.setSelectionLimits(1,0)
            for key,label,value in [('margin','Edge margin',10),('gap','Panel spacing',5)]:
                field = inputs.addValueInput(key,label,'mm',adsk.core.ValueInput.createByReal(_settings.get(key,value/10)))
                field.minimumValue = 0.0
                field.isMinimumLimited = True
                field.isMinimumInclusive = True
            inputs.addBoolValueInput('rotate','Allow 90° rotation',True,'',_settings.get('rotate',True))
            inputs.addBoolValueInput('live','Live preview',True,'',_live)
            manual=inputs.addBoolValueInput('manualCut','Optimise for manual cutting',True,'',False)
            manual.tooltip='Group matching widths into straight strips. Set Panel spacing to your saw kerf plus any allowance. Irregular parts use rectangular blanks.'
            connect(cmd.incomingFromHTML,BasketEvent(inputs,cmd),_session)
            url=Path(__file__).with_name('baskets.html').resolve().as_uri()
            view=inputs.addBrowserCommandInput('baskets','',url,245,500)
            view.isFullWidth=True
            status = inputs.addTextBoxCommandInput('estimate','Layout',HINT,4,True)
            status.isFullWidth = True
            connect(cmd.destroy,Destroy(),_session)
            connect(cmd.inputChanged,Changed(),_session)
            connect(cmd.executePreview,Estimate(),_session)
            connect(cmd.execute,Execute(),_session)
        except Exception:
            adsk.core.Application.get().userInterface.messageBox(traceback.format_exc(),'Open Arrange Lite')

def run(context):
    global _definition, _control
    ui = adsk.core.Application.get().userInterface
    try:
        workspace = ui.workspaces.itemById('FusionSolidEnvironment')
        toolbar = workspace.toolbarPanels.itemById('SolidModifyPanel')
        if not toolbar:
            raise RuntimeError('Solid > Modify is unavailable.')
        old = toolbar.controls.itemById(CMD)
        if old: old.deleteMe()
        old = ui.commandDefinitions.itemById(CMD)
        if old: old.deleteMe()
        icons = os.path.join(os.path.dirname(os.path.abspath(__file__)),'resources')
        _definition = ui.commandDefinitions.addButtonDefinition(
            CMD,'Open Arrange Lite','Arrange flat components on rectangular sheets.',icons)
        connect(_definition.commandCreated,Create(),_handlers)
        _control = toolbar.controls.addCommand(_definition)
        _control.isPromotedByDefault = True
        _control.isPromoted = True
    except Exception:
        error = traceback.format_exc()
        stop(context)
        ui.messageBox(error,'Open Arrange Lite')

def stop(context):
    end_hold()
    reset_cache()
    global _control, _definition
    for obj in (_control,_definition):
        if obj and obj.isValid:
            obj.deleteMe()
    _control = _definition = None
    _handlers.clear()
    _session.clear()
