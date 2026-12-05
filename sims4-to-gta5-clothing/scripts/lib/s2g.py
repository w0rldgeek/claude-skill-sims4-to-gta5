"""Shared helpers: CodeWalker XML readers and mesh utilities (numpy/scipy only)."""
import re
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix


# ---------------------------------------------------------------- CodeWalker XML
def read_ydd_high(path):
    """High-LOD geometries of a .ydd.xml/.ydr.xml -> list of (layout, rows, indices).
    rows[i] is a list of vertex attributes in layout order (Position, BlendWeights, BlendIndices, Normal, Colour0, ...)."""
    t = open(path, encoding='utf8').read()
    hi = t.split('<DrawableModelsHigh>')[1].split('</DrawableModelsHigh>')[0]
    geoms = []
    for gx in hi.split('<VertexBuffer>')[1:]:
        vb = gx.split('</VertexBuffer>')[0]
        lay = re.findall(r'<(\w+) />', vb.split('<Layout')[1].split('</Layout>')[0])
        data = re.search(r'<Data2?>(.*?)</Data2?>', vb, re.S).group(1).strip().splitlines()
        ib = gx.split('<IndexBuffer>')[1].split('</IndexBuffer>')[0]
        idx = np.array(re.search(r'<Data>(.*?)</Data>', ib, re.S).group(1).split(), int)
        rows = [[list(map(float, p.split())) for p in re.split(r'\s{3}', ln.strip())] for ln in data]
        geoms.append((lay, rows, idx))
    return geoms


def load_body(paths, with_weights=False):
    """Concatenate the high-LOD geometry of several body parts. Returns P, T (and W 0..1, I bone ids)."""
    P, T, W, I = [], [], [], []
    off = 0
    for p in paths:
        for lay, rows, idx in read_ydd_high(p):
            P.append(np.array([r[lay.index('Position')] for r in rows]))
            if with_weights:
                W.append(np.array([r[lay.index('BlendWeights')] for r in rows]) / 255.0)
                I.append(np.array([r[lay.index('BlendIndices')] for r in rows]).astype(int))
            T.append(idx.reshape(-1, 3) + off)
            off += len(rows)
    P, T = np.concatenate(P), np.concatenate(T)
    return (P, T, np.concatenate(W), np.concatenate(I)) if with_weights else (P, T)


def _qm(x, y, z, w):
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def read_skel(path):
    """Bones of a .yft.xml / .ydd.xml skeleton with global matrices in 'G'."""
    t = open(path, encoding='utf8').read()
    bones = []
    for b in t.split('<Bones>')[1].split('</Bones>')[0].split('<Item>')[1:]:
        g = lambda tag: re.search(r'<%s ([^/]*)/>' % tag, b).group(1)
        f = lambda s: [float(v) for v in re.findall(r'="([^"]+)"', s)]
        bones.append(dict(name=re.search(r'<Name>(.*?)</Name>', b).group(1), idx=int(f(g('Index'))[0]),
                          parent=int(f(g('ParentIndex'))[0]), T=np.array(f(g('Translation'))), R=f(g('Rotation'))))
    for b in bones:
        M = np.eye(4); M[:3, :3] = _qm(*b['R']); M[:3, 3] = b['T']
        b['G'] = M if b['parent'] < 0 else bones[b['parent']]['G'] @ M
    return bones


# ---------------------------------------------------------------- mesh utils
def tri_list(F):
    return np.array([[f[0], f[i], f[i + 1]] for f in F for i in range(1, len(f) - 1)])


def vnormals(P, T):
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    n = np.zeros_like(P)
    for k in range(3):
        np.add.at(n, T[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def weld(V, tol=1e-5):
    """index of the welded point for every vertex (UV seams split vertices in Sims/GTA meshes)."""
    _, wid = np.unique(np.round(V / tol).astype(np.int64), axis=0, return_inverse=True)
    return wid.ravel()


def adjacency(TW, n):
    e = np.concatenate([TW[:, [0, 1]], TW[:, [1, 2]], TW[:, [2, 0]]])
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
    A = ((A + A.T) > 0).astype(float)
    deg = np.array(A.sum(1)).ravel(); deg[deg == 0] = 1
    return A, deg


def closest_points(Pq, P, T, cand=24):
    """closest point on triangle mesh (P, T) for each query point -> point, barycentric, triangle id."""
    usedv = np.unique(T)
    _, vi = cKDTree(P[usedv]).query(Pq, k=min(cand, len(usedv)))
    vi = usedv[vi]
    v2t = [[] for _ in range(len(P))]
    for ti, t in enumerate(T):
        for v in t:
            v2t[v].append(ti)
    out = np.zeros_like(Pq); bary = np.zeros((len(Pq), 3)); tid = np.zeros(len(Pq), int)
    A, B, C = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    for qi, q in enumerate(Pq):
        ts = np.unique(np.concatenate([v2t[v] for v in vi[qi]])).astype(int)
        a, b, c = A[ts], B[ts], C[ts]
        ab, ac, ap = b - a, c - a, q - a
        d00 = (ab * ab).sum(1); d01 = (ab * ac).sum(1); d11 = (ac * ac).sum(1); d20 = (ap * ab).sum(1); d21 = (ap * ac).sum(1)
        den = d00 * d11 - d01 * d01; den[den == 0] = 1e-18
        v = np.clip((d11 * d20 - d01 * d21) / den, 0, 1); w = np.clip((d00 * d21 - d01 * d20) / den, 0, 1)
        s = v + w; o = s > 1; v[o] /= s[o]; w[o] /= s[o]
        p = a + ab * v[:, None] + ac * w[:, None]
        k = np.argmin(np.linalg.norm(p - q, axis=1))
        out[qi] = p[k]; bary[qi] = [1 - v[k] - w[k], v[k], w[k]]; tid[qi] = ts[k]
    return out, bary, tid


def surface_frame(Pq, P, T, N):
    """closest point + interpolated normal + signed distance along it."""
    c, b, t = closest_points(Pq, P, T)
    n = (N[T[t]] * b[:, :, None]).sum(1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return c, n, ((Pq - c) * n).sum(1)


def taubin(P, A, deg, mask, iters=20, weight=None, lam=0.5, mu=-0.52):
    """volume-preserving smoothing of the masked points (optionally weighted 0..1)."""
    w = np.ones(len(P)) if weight is None else weight
    for it in range(iters):
        avg = (A @ P) / deg[:, None]
        k = lam if it % 2 == 0 else mu
        P[mask] += (k * w[mask])[:, None] * (avg[mask] - P[mask])
    return P


def smoothstep(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
