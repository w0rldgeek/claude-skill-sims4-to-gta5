"""python3 check_tangents.py export/gen8/NAME.ydd.xml [game_body_part.ydd.xml ...]
Compares the exported tangents with the UV-derived ones. GTA ped files store the bitangent sign inverted relative to the
usual formula, so a correct export prints 'w == formula' close to 0.0 - the SAME value as a game body part. If your file
says ~1.0 while game files say ~0.0, the normal map lighting is flipped (dark/light swapped on one axis)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
from s2g import read_ydd_high
def check(f):
    lay, rows, idx = read_ydd_high(f)[0]
    col = lambda n: np.array([r[lay.index(n)] for r in rows])
    P, N, UV, TG = col('Position'), col('Normal'), col('TexCoord0'), col('Tangent'); T = idx.reshape(-1, 3)
    tan = np.zeros_like(P); bit = np.zeros_like(P)
    e1 = P[T[:, 1]] - P[T[:, 0]]; e2 = P[T[:, 2]] - P[T[:, 0]]; d1 = UV[T[:, 1]] - UV[T[:, 0]]; d2 = UV[T[:, 2]] - UV[T[:, 0]]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; ok = np.abs(r) > 1e-12; r = np.where(ok, 1 / np.where(ok, r, 1), 0)
    sd = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * r[:, None]; td = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) * r[:, None]
    for k in range(3): np.add.at(tan, T[:, k], sd); np.add.at(bit, T[:, k], td)
    w = np.where((np.cross(N, tan) * bit).sum(1) < 0, -1, 1)
    tan -= N * (tan * N).sum(1, keepdims=True); tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-12)
    print(os.path.basename(f), '| tangent direction agrees: %.2f' % np.median((tan * TG[:, :3]).sum(1)), '| w == formula: %.3f' % (w == TG[:, 3]).mean())
for f in sys.argv[1:]: check(f)
