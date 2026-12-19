"""V13 independent indoor scenes G7-G11. Fresh Sionna RT 2.2.1 channel calculations at 5.19 GHz.

Run once with the project Windows environment (CUDA Mitsuba backend):
    rt_env/Scripts/python.exe scenes.py --execute OUTDIR
Geometry is defined here in plain Python (no external assets) and is frozen before any ns-3 run.
Nothing here depends on policy outcomes.
"""
import json, math, sys, hashlib, pathlib, importlib.metadata

F = 5.19e9
CAP_DB = 140.0          # "no path found" is reported as this loss (receiver far below noise)
H_ANT = 1.5
# Materials: ITU-R P.2040 radio materials implemented by Sionna RT. thickness in metres.

def box_faces(x0, x1, y0, y1, z0, z1):
    return [[(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
            [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
            [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]]

class Spec:
    """Collects quads (4 points) with a material; vertical walls may contain door gaps."""
    def __init__(self):
        self.q = []   # (name, pts, material, thickness)
        self.n = 0
    def quad(self, pts, mat, th, tag='q'):
        self.n += 1
        self.q.append((f'{tag}{self.n}', [tuple(map(float, p)) for p in pts], mat, th))
    def wall(self, x0, y0, x1, y1, z0, z1, mat, th, gaps=(), door_h=2.1, tag='w'):
        """Vertical wall from (x0,y0) to (x1,y1). gaps: list of (a,b) distances along the wall left open (full door height)."""
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        pos = 0.0
        pts = lambda a, b, za, zb: [(x0 + ux * a, y0 + uy * a, za), (x0 + ux * b, y0 + uy * b, za), (x0 + ux * b, y0 + uy * b, zb), (x0 + ux * a, y0 + uy * a, zb)]
        for a, b in sorted(gaps):
            if a > pos: self.quad(pts(pos, a, z0, z1), mat, th, tag)
            if door_h < z1 - z0: self.quad(pts(a, b, z0 + door_h, z1), mat, th, tag)   # lintel above the opening
            pos = b
        if pos < L: self.quad(pts(pos, L, z0, z1), mat, th, tag)
    def rect(self, x0, x1, y0, y1, z, mat, th, tag='f'):
        self.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], mat, th, tag)
    def box(self, x0, x1, y0, y1, z0, z1, mat, th, tag='b'):
        for f in box_faces(x0, x1, y0, y1, z0, z1): self.quad(f, mat, th, tag)

# ------------------------------------------------------------------ scene definitions
def g7():
    """Residential: bedroom wing (x 0-4), living area (4-10) and a landing outside the flat (10-14). Impaired: steel-clad entrance door closes."""
    s, imp = Spec(), Spec()
    W, Hh = 14, 8
    s.rect(0, W, 0, Hh, 0, 'concrete', .20, 'floor'); s.rect(0, W, 0, Hh, 2.6, 'concrete', .20, 'ceil')
    for a in [(0, 0, W, 0), (0, Hh, W, Hh), (0, 0, 0, Hh), (W, 0, W, Hh)]: s.wall(*a, 0, 2.6, 'brick', .25, tag='ext')
    s.wall(4, 0, 4, Hh, 0, 2.6, 'plasterboard', .10, gaps=[(3.5, 4.4)], tag='int')
    s.wall(0, 4, 4, 4, 0, 2.6, 'plasterboard', .10, gaps=[(2.5, 3.4)], tag='int')
    s.wall(10, 0, 10, Hh, 0, 2.6, 'brick', .25, gaps=[(3.5, 4.4)], tag='flat')
    s.wall(4, 6, 10, 6, 0, 2.6, 'plasterboard', .10, gaps=[(1.0, 2.0)], tag='kit')
    imp.wall(10, 3.5, 10, 4.4, 0, 2.1, 'metal', .05, tag='door')
    nodes = dict(S=(1.5, 1.0), R=(7.0, 4.0), D=(12.5, 4.0), X=(9.0, 1.5), Y=(7.0, 1.0), H=(13.0, 7.0), Z=(11.5, 7.5))
    return dict(name='G7', title='Residential multi-room flat with landing', size=(14, 8, 2.6), ref=s, imp=imp, nodes=nodes,
                impaired='Steel-clad entrance door (metal, 0.05 m) between living area and landing closes; open in the reference state.')

def g8():
    """Open office with a concrete core and furniture. Impaired: a rolling metal shelving unit is parked between R and D."""
    s, imp = Spec(), Spec()
    W, Hh, Z = 30, 18, 3.0
    s.rect(0, W, 0, Hh, 0, 'concrete', .25, 'floor'); s.rect(0, W, 0, Hh, Z, 'concrete', .25, 'ceil')
    for a in [(0, 0, W, 0), (0, Hh, W, Hh), (0, 0, 0, Hh), (W, 0, W, Hh)]: s.wall(*a, 0, Z, 'concrete', .25, tag='ext')
    s.box(8, 14, 7, 11, 0, Z, 'concrete', .20, 'core')                      # service core
    for a in [(16, 12, 20, 12), (16, 16, 20, 16), (16, 12, 16, 16), (20, 12, 20, 16)]: s.wall(*a, 0, Z, 'glass', .012, tag='meet')
    for y in (4, 8): s.wall(5, y, 5, y + 4 if y == 4 else y + 3, 0, 1.6, 'plasterboard', .05, tag='cubicle')
    s.wall(24, 12, 24, 18, 0, Z, 'concrete', .20, gaps=[(0.5, 1.5)], tag='room'); s.wall(24, 12, 30, 12, 0, Z, 'concrete', .20, tag='room')
    s.box(25, 29, 2, 3, 0, 1.0, 'wood', .04, 'desk')
    imp.box(15.5, 16.5, 4, 8.5, 0, 2.0, 'metal', .02, 'shelf')
    nodes = dict(S=(2.0, 9.0), R=(11.0, 3.0), D=(22.0, 9.0), X=(18.0, 3.5), Y=(20.0, 2.5), H=(26.5, 13.5), Z=(28.5, 15.0))
    return dict(name='G8', title='Open office with concrete core and furniture', size=(30, 18, 3.0), ref=s, imp=imp, nodes=nodes,
                impaired='A 1 m x 4.5 m x 2 m metal shelving unit is rolled between the relay and destination; absent in the reference state.')

def g9():
    """Long corridor with two concrete partitions with offset doorways. Impaired: steel fire door closes the second doorway."""
    s, imp = Spec(), Spec()
    L, Wd, Z = 40, 3, 2.8
    s.rect(0, L, 0, Wd, 0, 'concrete', .20, 'floor'); s.rect(0, L, 0, Wd, Z, 'concrete', .20, 'ceil')
    for a in [(0, 0, L, 0), (0, Wd, L, Wd), (0, 0, 0, Wd), (L, 0, L, Wd)]: s.wall(*a, 0, Z, 'concrete', .20, tag='ext')
    s.wall(12, 0, 12, Wd, 0, Z, 'concrete', .20, gaps=[(2.2, 3.0)], tag='part')
    s.wall(24, 0, 24, Wd, 0, Z, 'concrete', .20, gaps=[(0.0, 0.8)], tag='part')
    imp.wall(24, 0.0, 24, 0.8, 0, 2.1, 'metal', .05, tag='fire')
    nodes = dict(S=(5.0, 1.5), R=(17.0, 1.5), D=(30.0, 1.5), X=(21.0, 1.0), Y=(19.0, 2.0), H=(34.0, 0.8), Z=(37.0, 2.0))
    return dict(name='G9', title='Long corridor with concrete partitions', size=(40, 3, 2.8), ref=s, imp=imp, nodes=nodes,
                impaired='Steel fire door (metal, 0.05 m) closes the doorway of the second concrete partition; open in the reference state.')

def g10():
    """Two floors separated by a concrete slab with a stairwell void. Impaired: steel shutter closes the void."""
    s, imp = Spec(), Spec()
    W, Hh, Z1, Z2 = 16, 10, 3.2, 6.4
    s.rect(0, W, 0, Hh, 0, 'concrete', .20, 'floor'); s.rect(0, W, 0, Hh, Z2, 'concrete', .20, 'roof')
    s.rect(0, W, 2.5, Hh, Z1, 'concrete', .20, 'slab'); s.rect(0, 6, 0, 2.5, Z1, 'concrete', .20, 'slab'); s.rect(9, W, 0, 2.5, Z1, 'concrete', .20, 'slab')
    for a in [(0, 0, W, 0), (0, Hh, W, Hh), (0, 0, 0, Hh), (W, 0, W, Hh)]: s.wall(*a, 0, Z2, 'brick', .25, tag='ext')
    for z0 in (0, Z1): s.wall(11, 0, 11, Hh, z0 + 0.0, z0 + Z1, 'plasterboard', .10, gaps=[(4.5, 5.4)], tag='int')
    imp.rect(6, 9, 0, 2.5, Z1, 'metal', .03, 'shutter')
    nodes = dict(S=(2.0, 6.0), R=(6.6, 1.0), D=(10.0, 1.6), X=(11.5, 1.0), Y=(13.0, 2.5), H=(14.5, 7.5), Z=(14.0, 9.0))
    return dict(name='G10', title='Two-floor building with concrete slab and stairwell void', size=(16, 10, 6.4), ref=s, imp=imp, nodes=nodes,
                impaired='A steel shutter (metal, 0.03 m) closes the stairwell void in the concrete slab; open in the reference state.',
                heights=dict(S=1.5, R=1.5, D=Z1 + 1.5, X=Z1 + 1.5, Y=Z1 + 1.5, H=Z1 + 1.5, Z=Z1 + 1.5))

def g11():
    """Reflection-rich metal-clad hall with two metal racks. Impaired: a concrete machine block stands between R and D."""
    s, imp = Spec(), Spec()
    W, Hh, Z = 10, 8, 4.0
    s.rect(0, W, 0, Hh, 0, 'concrete', .20, 'floor'); s.rect(0, W, 0, Hh, Z, 'metal', .02, 'ceil')
    for a in [(0, 0, W, 0), (0, Hh, W, Hh), (0, 0, 0, Hh), (W, 0, W, Hh)]: s.wall(*a, 0, Z, 'metal', .02, tag='ext')
    s.box(4.5, 5.5, 0, 3, 0, 2.5, 'metal', .02, 'rackA'); s.box(4.5, 5.5, 5, 8, 0, 2.5, 'metal', .02, 'rackB')
    imp.box(6.4, 7.6, 4.5, 6.3, 0, 2.5, 'concrete', .20, 'block')
    nodes = dict(S=(1.5, 6.8), R=(5.0, 4.0), D=(8.5, 6.5), X=(8.0, 2.0), Y=(9.0, 3.5), H=(1.5, 1.2), Z=(1.5, 3.0))
    return dict(name='G11', title='Reflection-rich metal-clad hall', size=(10, 8, 4.0), ref=s, imp=imp, nodes=nodes,
                impaired='A 1.2 m x 1.8 m x 2.5 m concrete machine block is placed between relay and destination; absent in the reference state.')

SCENES = [g7, g8, g9, g10, g11]
ROLE = dict(S='source', R='relay', D='destination', X='competing sender (visible position)', Y='competing receiver (visible position)',
            H='competing sender (hidden-terminal position)', Z='competing receiver (hidden-terminal position)')

def pos3(sc, k):
    x, y = sc['nodes'][k]
    return [x, y, sc.get('heights', {}).get(k, H_ANT)]

def spec_dict(sp):
    return [dict(name=n, points=[list(p) for p in pts], material=m, thickness_m=t) for n, pts, m, t in sp.q]

# ------------------------------------------------------------------ ray tracing
SOLVER = dict(max_depth=6, samples_per_src=1_000_000, max_num_paths_per_src=1_000_000, los=True, specular_reflection=True,
              diffuse_reflection=False, refraction=True, diffraction=False, edge_diffraction=False, synthetic_array=True)

def trace(rt, mi, sc, include_imp, seed, tag=''):
    scene = rt.load_scene()
    scene.frequency = F
    arr = dict(num_rows=1, num_cols=1, pattern='iso', polarization='V')
    scene.tx_array = rt.PlanarArray(**arr); scene.rx_array = rt.PlanarArray(**arr)
    objs = []
    specs = [sc['ref']] + ([sc['imp']] if include_imp else [])
    for si, sp in enumerate(specs):
        for name, pts, mat, th in sp.q:
            mesh = mi.Mesh(f'{sc["name"]}{si}{name}', vertex_count=4, face_count=2)
            p = mi.traverse(mesh)
            p['vertex_positions'] = mi.Float([c for pt in pts for c in pt])
            p['faces'] = mi.UInt32([0, 1, 2, 0, 2, 3])
            p.update()
            rm = rt.ITURadioMaterial(f'm{sc["name"]}{si}{name}', mat, thickness=th)
            objs.append(rt.SceneObject(mi_mesh=mesh, name=f'{sc["name"]}{si}{name}', radio_material=rm))
    scene.edit(add=objs)
    keys = list(sc['nodes'])
    for k in keys:
        scene.add(rt.Transmitter('t' + k, position=pos3(sc, k), power_dbm=20))
        scene.add(rt.Receiver('r' + k, position=pos3(sc, k)))
    kw = dict(SOLVER); kw['seed'] = seed
    paths = rt.PathSolver()(scene, **kw)
    a, _ = paths.cir(out_type='numpy', normalize_delays=False)
    import numpy as np
    a = np.asarray(a)                      # [rx, rx_ant, tx, tx_ant, paths, time]
    valid = np.asarray(paths.valid.numpy()) # [rx, tx, paths]
    out = {}
    for i, rx in enumerate(keys):
        for j, tx in enumerate(keys):
            if i == j: continue
            v = valid[i, j]
            gain = float(np.sum(np.abs(a[i, 0, j, 0, :, 0][v]) ** 2))
            n = int(v.sum())
            out[f'{tx}>{rx}'] = dict(paths=n, loss_db=(CAP_DB if gain <= 0 or not math.isfinite(gain) else min(CAP_DB, -10 * math.log10(gain))))
    return out

def sym(tr, a, b):
    x, y = tr[f'{a}>{b}'], tr[f'{b}>{a}']
    return dict(loss_db=round(-10 * math.log10((10 ** (-x['loss_db'] / 10) + 10 ** (-y['loss_db'] / 10)) / 2), 4) if min(x['loss_db'], y['loss_db']) < CAP_DB else CAP_DB,
                forward_db=x['loss_db'], reverse_db=y['loss_db'], asymmetry_db=abs(x['loss_db'] - y['loss_db']), paths_fwd=x['paths'], paths_rev=y['paths'])

def main(out):
    import mitsuba as mi, sionna.rt as rt
    version = importlib.metadata.version('sionna-rt')
    if version != '2.2.1': raise RuntimeError('Use the original Sionna RT 2.2.1 environment')
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    import numpy as np
    # Free-space calibration at 5 m with the same solver settings (no geometry).
    cal_sc = dict(name='CAL', ref=Spec(), imp=Spec(), nodes=dict(A=(0.0, 0.0), B=(5.0, 0.0)))
    cal = trace(rt, mi, cal_sc, False, 42)
    fspl = 20 * math.log10(4 * math.pi * 5 * F / 299792458)
    if abs(cal['A>B']['loss_db'] - fspl) > 0.05: raise RuntimeError(f'free-space calibration failed {cal} {fspl}')
    summary = dict(sionna_rt=version, mitsuba_variant=mi.variant(), frequency_hz=F, free_space_check=dict(ray=cal['A>B']['loss_db'], formula=fspl),
                   solver=SOLVER, cap_db=CAP_DB, scenes=[])
    for fn in SCENES:
        sc = fn()
        res = {}
        for state, inc in (('reference', False), ('impaired', True)):
            runs = {seed: trace(rt, mi, sc, inc, seed) for seed in (42, 43)}
            keys = list(sc['nodes'])
            pairs = {}
            for ai in range(len(keys)):
                for bi in range(ai + 1, len(keys)):
                    a, b = keys[ai], keys[bi]
                    r42, r43 = sym(runs[42], a, b), sym(runs[43], a, b)
                    r42['seed43_loss_db'] = r43['loss_db']; r42['seed_diff_db'] = abs(r43['loss_db'] - r42['loss_db'])
                    pairs[a + b] = r42
            res[state] = pairs
        node_rows = {k: dict(role=ROLE[k], position_m=pos3(sc, k)) for k in sc['nodes']}
        dist = lambda a, b: math.dist(pos3(sc, a), pos3(sc, b))
        ref, imp = res['reference'], res['impaired']
        ns3 = dict(
            lossSR=ref['SR']['loss_db'], lossRD=ref['RD']['loss_db'], lossSD=ref['SD']['loss_db'],
            lossSX=ref['SX']['loss_db'], lossSY=ref['SY']['loss_db'], lossRX=ref['RX']['loss_db'], lossRY=ref['RY']['loss_db'],
            lossDX=ref['DX']['loss_db'], lossDY=ref['DY']['loss_db'], lossXY=ref['XY']['loss_db'],
            wallLoss=imp['RD']['loss_db'], accessDist=round(dist('S', 'R'), 3), backhaulDist=round(dist('R', 'D'), 3))
        hidden = dict(lossSX=ref['SH']['loss_db'], lossSY=ref['SZ']['loss_db'], lossRX=ref['RH']['loss_db'], lossRY=ref['RZ']['loss_db'],
                      lossDX=ref['DH']['loss_db'], lossDY=ref['DZ']['loss_db'], lossXY=ref['HZ']['loss_db'])
        for k in ns3: ns3[k] = round(ns3[k], 4) if isinstance(ns3[k], float) else ns3[k]
        for k in hidden: hidden[k] = round(hidden[k], 4)
        for d in (ns3, hidden):
            if not all(math.isfinite(v) for v in d.values()): raise RuntimeError('non-finite loss in ' + sc['name'])
        rec = dict(scene=sc['name'], title=sc['title'], size_xyz_m=sc['size'], impaired_state_interpretation=sc['impaired'],
                   nodes=node_rows, reference_objects=spec_dict(sc['ref']), impaired_added_objects=spec_dict(sc['imp']),
                   losses=res, ns3_visible=ns3, ns3_hidden_overrides=hidden,
                   physical_attenuation_db=round(imp['RD']['loss_db'] - ref['RD']['loss_db'], 4),
                   max_other_pair_change_db={k: round(imp[k]['loss_db'] - ref[k]['loss_db'], 3) for k in ref if k not in ('RD',) and abs(imp[k]['loss_db'] - ref[k]['loss_db']) > 0.5},
                   max_seed_diff_db=max(v['seed_diff_db'] for st in res.values() for v in st.values()),
                   max_asymmetry_db=max(v['asymmetry_db'] for st in res.values() for v in st.values()),
                   assumptions=['Competing sender/receiver positions and traffic loads are assumed, fixed before ray tracing.',
                                'Only the relay-destination link changes at the event in ns-3; the blocker also changes other pairs (listed above) but those stay at reference values.',
                                'Pair loss is the incoherent sum of path powers (flat over 40 MHz); no small-scale fading.',
                                'No-path pairs are reported as 140 dB.'],
                   source_sha256=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest())
        (out / f'{sc["name"]}_channel.json').write_text(json.dumps(rec, indent=2, allow_nan=False))
        summary['scenes'].append(dict(scene=sc['name'], ref_RD=ref['RD']['loss_db'], imp_RD=imp['RD']['loss_db'], ref_SR=ref['SR']['loss_db'], ref_SD=ref['SD']['loss_db'],
                                      seed_diff=rec['max_seed_diff_db'], asym=rec['max_asymmetry_db']))
        print(sc['name'], summary['scenes'][-1], flush=True)
    (out / 'rt_summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False))
    print('done', mi.variant())

if __name__ == '__main__':
    if '--execute' not in sys.argv: print('dry run: pass --execute OUTDIR'); sys.exit(0)
    main(sys.argv[sys.argv.index('--execute') + 1])
