"""組み立ての最後に、ちょうど同じ場所に重なった面を引き離す。

2 つの部品の面がぴったり重なると、光が 0 m の距離でもう一方に当たり、描いた絵でそこだけ真っ黒になる(10 回目に、段の立ち上がりとメインの角の柱で見つけた)。
重なりのうち大きいほうの面を、自分の裏の向きへ GAP だけずらす。小さいほう(たいてい上に載せた細部)が前に残る。
見つけ残しは tools/coplanar.py で調べる。
"""
import bpy
import numpy as np

GAP = 0.001
SKIP = ("winter_", "summer_", "kseat", "seat", "tree", "tuft", "leaf", "jingu", "grass", "sign_", "gate_")


def separate():
    obs, N, D, A, LO, HI, OF = [], [], [], [], [], [], []
    polys = []
    for o in bpy.context.scene.objects:
        me = o.data
        if o.type != "MESH" or o.instance_type != "NONE" or (o.parent and o.parent.instance_type != "NONE") or not len(me.polygons) or len(me.polygons) > 300000 or o.name.startswith(SKIP):
            continue
        n = len(me.vertices)
        co = np.empty(n * 3); me.vertices.foreach_get("co", co)
        M = np.array(o.matrix_world)
        w = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        m = len(me.polygons)
        st, tot = np.empty(m, int), np.empty(m, int)
        me.polygons.foreach_get("loop_start", st); me.polygons.foreach_get("loop_total", tot)
        vi = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", vi)
        p = w[vi]
        nx = np.roll(np.arange(len(vi)), -1)
        nx[st + tot - 1] = st                                            # 面ごとに一回りさせる
        c = np.cross(p, p[nx])
        nn = np.add.reduceat(c, st)
        ar = np.linalg.norm(nn, axis=1)
        nn /= np.maximum(ar, 1e-12)[:, None]
        cen = np.add.reduceat(p, st) / tot[:, None]
        k = len(obs)
        obs.append((o, w, st, tot, vi, M))
        N.append(nn); D.append((nn * cen).sum(1)); A.append(ar / 2)
        LO.append(np.minimum.reduceat(p, st)); HI.append(np.maximum.reduceat(p, st))
        OF.append(np.stack([np.full(m, k), np.arange(m)], 1))
    N, D, A, LO, HI, OF = (np.concatenate(v) for v in (N, D, A, LO, HI, OF))
    ok = A > 4e-4
    s = np.where(np.abs(N[:, 2]) > 0.5, np.sign(N[:, 2]), np.where(np.abs(N[:, 1]) > 0.5, np.sign(N[:, 1]), np.sign(N[:, 0])))      # 向きは裏表を同じに扱う
    Q, d = N * s[:, None], D * s
    pairs = set()
    for sh in (0.0, 0.5):
        key = np.concatenate([np.round(Q * 400 + sh * 0.37), np.round(d[:, None] / 0.004 + sh)], 1).astype(np.int64)
        idx = np.where(ok)[0]
        _, inv = np.unique(key[idx], axis=0, return_inverse=True)
        inv = inv.ravel()
        o = np.argsort(inv, kind="stable")
        idx, inv = idx[o], inv[o]
        for g in np.split(idx, np.where(np.diff(inv))[0] + 1):
            if len(g) < 2:
                continue
            ax = int(np.argmax(HI[g].max(0) - LO[g].min(0)))              # いちばん長い軸に並べて、重なる範囲だけを比べる
            g = g[np.argsort(LO[g, ax], kind="stable")]
            end = np.searchsorted(LO[g, ax], HI[g, ax] - 0.004)
            for i, e in enumerate(end):
                if e > i + 1:
                    j = g[i + 1:e]
                    ov = np.minimum(HI[g[i]], HI[j]) - np.maximum(LO[g[i]], LO[j])
                    j = j[(ov > -1e-4).all(1) & (np.sort(ov, 1)[:, 1] > 0.008) & (np.abs((N[j] * N[g[i]]).sum(1)) > 0.9999) & (np.abs(d[j] - d[g[i]]) < 0.0012)]
                    for q in j:
                        pairs.add((int(g[i]), int(q)))

    def poly(f):
        k, i = OF[f]
        o_, w, st, tot, vi, M = obs[k]
        return w[vi[st[i]:st[i] + tot[i]]]

    def inside(P, n, pts):
        """点が、凸とみなした多角形 P の縁から 4 mm より内にあるか。"""
        E = np.roll(P, -1, 0) - P
        L = np.linalg.norm(E, axis=1)
        good = L > 1e-6
        T = np.cross(n, E[good]) / L[good][:, None]
        h = ((pts[:, None] - P[good][None]) * T[None]).sum(2)
        return (h > 0.004).all(1)
    move = {}
    for a, b in pairs:
        if A[a] > A[b]:
            a, b = b, a                                                  # a が小さいほう
        P, R = poly(a), poly(b)
        c = P.mean(0)
        pts = np.concatenate([c[None], c + (P - c) * 0.85, c + (P - c) * 0.45, c + ((P + np.roll(P, -1, 0)) / 2 - c) * 0.9])
        if inside(R, N[b], pts).any():
            move[b] = move.get(b, 0) + 1
    by = {}
    for f, k in move.items():
        by.setdefault(OF[f][0], []).append((OF[f][1], N[f], min(k, 3)))
    for k, L in by.items():
        o, w, st, tot, vi, M = obs[k]
        Mi = np.linalg.inv(M[:3, :3])
        vs = o.data.vertices
        for i, n, t in L:
            dv = Mi @ (-n * GAP * t)
            for v in set(vi[st[i]:st[i] + tot[i]].tolist()):
                vs[v].co = vs[v].co + type(vs[v].co)(dv)
        o.data.update()
    print("[build] 重なった面 %d 枚を %.1f mm ずつ引き離した(調べた面 %d、候補 %d 組)" % (len(move), GAP * 1000, len(A), len(pairs)))
