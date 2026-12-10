"""Roteador simples (labirinto A*, 2 camadas) para completar ligações que o
roteamento salvo (.ses) não cobre. Usado por route.py depois de importar o .ses:
remove trilhas que colidem com componentes novos, acha as ligações que faltam
e roteia cada uma com trilhas a 45/90 graus e vias quando preciso.

Não substitui o Freerouting: serve para pequenas alterações de placa sem
precisar refazer todo o roteamento.
"""
import heapq, math
import numpy as np
import pcbnew

G = 0.2           # passo da grade (mm)
CLR = 0.25        # folga usada pelo roteador (mm), acima da regra de 0,2 mm
EDGE = 0.5        # folga até a borda (mm)
VIA_D, VIA_DR = 0.8, 0.4
WIDTH = {"+12V": 0.8, "VIN_12V": 0.8, "+5V": 0.8, "+3V3": 0.5, "OUT_15": 0.8,
         "AUX_C": 1.5, "AUX_NA": 1.5, "AUX_NF": 1.5}
SIG_W = 0.3
VIA_COST = 12.0
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)


def mm(v): return pcbnew.FromMM(v)
def tomm(v): return pcbnew.ToMM(v)


class Grid:
    def __init__(self, b):
        bb = b.GetBoardEdgesBoundingBox()
        self.x0, self.y0 = tomm(bb.GetLeft()), tomm(bb.GetTop())
        self.x1, self.y1 = tomm(bb.GetRight()), tomm(bb.GetBottom())
        self.nx = int((self.x1 - self.x0) / G) + 1
        self.ny = int((self.y1 - self.y0) / G) + 1
        xs = self.x0 + np.arange(self.nx) * G
        ys = self.y0 + np.arange(self.ny) * G
        self.X, self.Y = np.meshgrid(xs, ys, indexing="ij")

    def cell(self, x, y):
        return int(round((x - self.x0) / G)), int(round((y - self.y0) / G))

    def pos(self, i, j):
        return self.x0 + i * G, self.y0 + j * G

    def window(self, xa, ya, xb, yb, r):
        i0 = max(0, int((xa - r - self.x0) / G) - 1); i1 = min(self.nx, int((xb + r - self.x0) / G) + 2)
        j0 = max(0, int((ya - r - self.y0) / G) - 1); j1 = min(self.ny, int((yb + r - self.y0) / G) + 2)
        return slice(i0, i1), slice(j0, j1)


def seg_mask(g, a, c, r):
    (ax, ay), (cx, cy) = a, c
    si, sj = g.window(min(ax, cx), min(ay, cy), max(ax, cx), max(ay, cy), r)
    X, Y = g.X[si, sj], g.Y[si, sj]
    dx, dy = cx - ax, cy - ay
    L = dx * dx + dy * dy
    t = np.zeros_like(X) if L == 0 else np.clip(((X - ax) * dx + (Y - ay) * dy) / L, 0, 1)
    d = np.hypot(X - (ax + t * dx), Y - (ay + t * dy))
    return si, sj, d < r


def rect_mask(g, l, t, rr, bt, r):
    si, sj = g.window(l, t, rr, bt, r)
    X, Y = g.X[si, sj], g.Y[si, sj]
    dx = np.maximum(np.maximum(l - X, 0), X - rr)
    dy = np.maximum(np.maximum(t - Y, 0), Y - bt)
    return si, sj, np.hypot(dx, dy) < r


class Router:
    def __init__(self, b, log=print):
        self.b, self.log = b, log
        self.g = Grid(b)
        self.items = []   # (netcode, layer_index, kind, geom, halfwidth)
        shape = (2, self.g.nx, self.g.ny)
        self.blk_w = {}   # largura -> contagem total por célula
        self.widths = sorted(set(list(WIDTH.values()) + [SIG_W, 0.4, 0.5, 1.0]))
        self.tot = {w: np.zeros(shape, np.int32) for w in self.widths}
        self.totv = np.zeros(shape, np.int32)
        self.pernet = {}  # (netcode, w) -> array ; 'v' para vias
        self._edge()
        for fp in b.GetFootprints():
            for p in fp.Pads():
                self._add_pad(p)
        for t in b.GetTracks():
            self._add_track(t)

    # ---------- obstáculos ----------
    def _edge(self):
        g = self.g
        d = np.minimum.reduce([g.X - g.x0, g.x1 - g.X, g.Y - g.y0, g.y1 - g.Y])
        for w in self.widths:
            m = d < EDGE + w / 2 + 3.0 * 0  # cantos arredondados tratados pela margem extra abaixo
            m |= self._corner_mask(EDGE + w / 2)
            self.tot[w][:, m] += 1
        mv = (d < EDGE + VIA_D / 2) | self._corner_mask(EDGE + VIA_D / 2)
        self.totv[:, mv] += 1

    def _corner_mask(self, r):
        g, R = self.g, 3.0
        m = np.zeros((g.nx, g.ny), bool)
        for cx, cy in ((g.x0 + R, g.y0 + R), (g.x1 - R, g.y0 + R), (g.x0 + R, g.y1 - R), (g.x1 - R, g.y1 - R)):
            inq = (np.abs(g.X - cx) <= R) & (np.abs(g.Y - cy) <= R) & \
                  (((g.X - cx) * (cx - (g.x0 + g.x1) / 2) > 0) & ((g.Y - cy) * (cy - (g.y0 + g.y1) / 2) > 0))
            m |= inq & (np.hypot(g.X - cx, g.Y - cy) > R - r)
        return m

    def _mark(self, net, li, fn, extra):
        """fn(r) -> (si, sj, mask). extra = meia-largura do objeto."""
        for w in self.widths:
            si, sj, m = fn(extra + CLR + w / 2)
            self.tot[w][li][si, sj] += m
            if net > 0:
                a = self.pernet.setdefault((net, w), np.zeros(self.tot[w].shape, np.int32))
                a[li][si, sj] += m
        si, sj, m = fn(extra + CLR + VIA_D / 2)
        self.totv[li][si, sj] += m
        if net > 0:
            a = self.pernet.setdefault((net, "v"), np.zeros(self.totv.shape, np.int32))
            a[li][si, sj] += m

    def _add_pad(self, p):
        bb = p.GetBoundingBox()
        l, t, r, bt = tomm(bb.GetLeft()), tomm(bb.GetTop()), tomm(bb.GetRight()), tomm(bb.GetBottom())
        net = p.GetNetCode()
        hole = p.GetDrillSize().x > 0
        # pads de GND ligam pelos planos: deixa espaço para os raios do alívio térmico
        gx = 0.3 if p.GetNetname() == "GND" else 0.0
        l, t, r, bt = l - gx, t - gx, r + gx, bt + gx
        for li, L in enumerate(LAYERS):
            if not p.IsOnLayer(L) and not hole:
                continue
            if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE or (hole and not p.IsOnLayer(L)):
                cx, cy = (l + r) / 2, (t + bt) / 2
                rad = (r - l) / 2 if p.IsOnLayer(L) else tomm(p.GetDrillSize().x) / 2
                self._mark(net, li, lambda rr, cx=cx, cy=cy: seg_mask(self.g, (cx, cy), (cx, cy), rr), rad)
            else:
                self._mark(net, li, lambda rr: rect_mask(self.g, l, t, r, bt, rr), 0.0)

    def _add_track(self, t):
        net = t.GetNetCode()
        if t.Type() == pcbnew.PCB_VIA_T:
            c = (tomm(t.GetPosition().x), tomm(t.GetPosition().y))
            for li in range(2):
                self._mark(net, li, lambda rr: seg_mask(self.g, c, c, rr), tomm(t.GetWidth()) / 2)
        else:
            li = 0 if t.GetLayer() == pcbnew.F_Cu else 1
            a = (tomm(t.GetStart().x), tomm(t.GetStart().y)); c = (tomm(t.GetEnd().x), tomm(t.GetEnd().y))
            self._mark(net, li, lambda rr: seg_mask(self.g, a, c, rr), tomm(t.GetWidth()) / 2)

    def blocked(self, net, w):
        bl = self.tot[w] - self.pernet.get((net, w), 0)
        bv = self.totv - self.pernet.get((net, "v"), 0)
        return bl > 0, (bv[0] > 0) | (bv[1] > 0)

    # ---------- A* ----------
    def astar(self, net, w, starts, goals):
        """Estado = (camada, i, j, direção); curvas e vias custam mais, para trilhas limpas."""
        bl, bv = self.blocked(net, w)
        g = self.g
        goalset = set(goals)
        gl = [(i, j) for (_, i, j) in goals]
        def h(i, j):
            return min(max(abs(i - a), abs(j - c)) + 0.414 * min(abs(i - a), abs(j - c)) for a, c in gl)
        D = [(1, 0, 1.0), (1, 1, 1.414), (0, 1, 1.0), (-1, 1, 1.414), (-1, 0, 1.0), (-1, -1, 1.414), (0, -1, 1.0), (1, -1, 1.414)]
        openh, best, prev = [], {}, {}
        for (l, i, j) in starts:
            bl[l][i, j] = False  # o próprio pad
            s = (l, i, j, 8)
            best[s] = 0.0
            heapq.heappush(openh, (h(i, j), 0.0, s))
        for (l, i, j) in goals:
            bl[l][i, j] = False
        n = 0
        while openh:
            f, c, s = heapq.heappop(openh)
            if c > best.get(s, 1e18):
                continue
            l, i, j, d = s
            if (l, i, j) in goalset:
                path = [s]
                while path[-1] in prev:
                    path.append(prev[path[-1]])
                return [(a, b_, c_) for (a, b_, c_, _) in path[::-1]]
            n += 1
            if n > 3_000_000:
                break
            for k, (di, dj, cost) in enumerate(D):
                if d != 8 and (k - d) % 8 == 4:
                    continue
                a, cc = i + di, j + dj
                if not (0 <= a < g.nx and 0 <= cc < g.ny) or bl[l][a, cc]:
                    continue
                if di and dj and (bl[l][i + di, j] or bl[l][i, j + dj]):
                    continue
                turn = 0.0 if d in (8, k) else (1.5 if (k - d) % 8 in (1, 7) else 3.0)
                nc = c + cost + turn + (0.15 if l == 1 else 0.0)   # prefere a face de cima
                t = (l, a, cc, k)
                if nc < best.get(t, 1e18):
                    best[t] = nc; prev[t] = s
                    heapq.heappush(openh, (nc + h(a, cc), nc, t))
            if not bv[i, j] and not bl[1 - l][i, j]:
                t = (1 - l, i, j, 8)
                nc = c + VIA_COST
                if nc < best.get(t, 1e18):
                    best[t] = nc; prev[t] = s
                    heapq.heappush(openh, (nc + h(i, j), nc, t))
        return None

    def commit(self, net, w, path, p_start, p_end):
        """Transforma o caminho em trilhas/vias; p_start/p_end = centro dos pads (mm)."""
        b, g = self.b, self.g
        ni = b.FindNet(net) if isinstance(net, str) else b.GetNetInfo().GetNetItem(net)
        pts = []  # (layer, x, y)
        for (l, i, j) in path:
            x, y = g.pos(i, j)
            pts.append((l, x, y))
        # simplifica pontos colineares
        simp = [pts[0]]
        for k in range(1, len(pts) - 1):
            a, m, c = simp[-1], pts[k], pts[k + 1]
            if a[0] == m[0] == c[0]:
                d1 = (round((m[1] - a[1]) / G), round((m[2] - a[2]) / G))
                d2 = (round((c[1] - m[1]) / G), round((c[2] - m[2]) / G))
                if d1[0] * d2[1] == d1[1] * d2[0] and d1[0] * d2[0] + d1[1] * d2[1] > 0:
                    continue
            simp.append(m)
        simp.append(pts[-1])
        new = []
        def track(l, a, c):
            if abs(a[0] - c[0]) < 1e-6 and abs(a[1] - c[1]) < 1e-6:
                return
            tr = pcbnew.PCB_TRACK(b)
            tr.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); tr.SetEnd(pcbnew.VECTOR2I(mm(c[0]), mm(c[1])))
            tr.SetWidth(mm(w)); tr.SetLayer(LAYERS[l]); tr.SetNet(ni); b.Add(tr); new.append(tr)
        l0 = simp[0][0]
        track(l0, p_start, (simp[0][1], simp[0][2]))
        for a, c in zip(simp, simp[1:]):
            if a[0] != c[0]:
                v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(a[1]), mm(a[2])))
                v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DR)); v.SetNet(ni); v.SetViaType(pcbnew.VIATYPE_THROUGH)
                b.Add(v); new.append(v)
            else:
                track(a[0], (a[1], a[2]), (c[1], c[2]))
        track(simp[-1][0], (simp[-1][1], simp[-1][2]), p_end)
        for t in new:
            self._add_track(t)
        return new


# ---------- conectividade ----------
def clusters(b, netcode):
    pads = [p for p in b.GetPads() if p.GetNetCode() == netcode]
    trs = [t for t in b.GetTracks() if t.GetNetCode() == netcode]
    items = pads + trs
    parent = list(range(len(items)))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    def touch(a, c):
        A, C = items[a], items[c]
        for X, Y in ((A, C), (C, A)):
            if isinstance(X, pcbnew.PAD):
                continue
            pts = [X.GetPosition()] if X.Type() == pcbnew.PCB_VIA_T else [X.GetStart(), X.GetEnd()]
            for p in pts:
                if isinstance(Y, pcbnew.PAD):
                    if (X.Type() == pcbnew.PCB_VIA_T or Y.IsOnLayer(X.GetLayer())) and Y.HitTest(p):
                        return True
                elif Y.Type() == pcbnew.PCB_VIA_T or X.Type() == pcbnew.PCB_VIA_T or X.GetLayer() == Y.GetLayer():
                    if Y.HitTest(p):
                        return True
        return False
    for a in range(len(items)):
        for c in range(a + 1, len(items)):
            if find(a) != find(c) and touch(a, c):
                parent[find(a)] = find(c)
    groups = {}
    for k, it in enumerate(items):
        groups.setdefault(find(k), []).append(it)
    return [[x for x in grp if isinstance(x, pcbnew.PAD)] for grp in groups.values()]


def ripup_colliding(b, refs, log=print):
    """Remove trilhas/vias de outras nets que passam sobre pads dos componentes 'refs'."""
    pads = [p for r in refs for p in b.FindFootprintByReference(r).Pads()]
    n = 0
    for t in list(b.GetTracks()):
        for p in pads:
            if p.GetNetCode() == t.GetNetCode():
                continue
            if t.Type() != pcbnew.PCB_VIA_T and not p.IsOnLayer(t.GetLayer()) and p.GetDrillSize().x == 0:
                continue
            bb = p.GetBoundingBox(); bb.Inflate(mm(CLR) + t.GetWidth() // 2)
            if t.Type() == pcbnew.PCB_VIA_T:
                hit = bb.Contains(t.GetPosition())
            else:
                hit = bb.Intersects(t.GetStart(), t.GetEnd()) if hasattr(bb, "Intersects") else False
                if not hit:
                    # amostra o segmento
                    s, e = t.GetStart(), t.GetEnd()
                    hit = any(bb.Contains(pcbnew.VECTOR2I(int(s.x + (e.x - s.x) * k / 20), int(s.y + (e.y - s.y) * k / 20))) for k in range(21))
            if hit:
                b.Remove(t); n += 1
                break
    log("rip-up: removidos %d itens sobre %s" % (n, ",".join(refs)))


def complete(b, skip=("GND",), log=print):
    r = Router(b, log)
    total = 0
    for ni in list(b.GetNetsByName().values()) if False else [b.GetNetInfo().GetNetItem(i) for i in range(1, b.GetNetCount())]:
        name = ni.GetNetname()
        if not name or name in skip:
            continue
        code = ni.GetNetCode()
        cl = clusters(b, code)
        key = lambda p: (p.GetParent().GetReference(), p.GetNumber())
        cl = sorted([sorted(c, key=key) for c in cl if c], key=lambda c: key(c[0]))
        while len(cl) > 1:
            # par de pads mais próximo entre o 1o grupo e os demais
            best = None
            for pa in cl[0]:
                for k, other in enumerate(cl[1:], 1):
                    for pb in other:
                        d = (pa.GetPosition() - pb.GetPosition()).EuclideanNorm()
                        if best is None or d < best[0]:
                            best = (d, pa, pb, k)
            _, pa, pb, k = best
            w = WIDTH.get(name, SIG_W)
            if any(p.GetDrillSize().x == 0 for p in (pa, pb)):
                w = min(w, 0.4)   # pad SMD estreito: trilha mais fina
            def ends(p):
                """Células dentro do próprio pad (o caminho pode sair de qualquer ponto dele)."""
                x, y = tomm(p.GetPosition().x), tomm(p.GetPosition().y)
                bb = p.GetBoundingBox()
                l, t, rr, bt = tomm(bb.GetLeft()), tomm(bb.GetTop()), tomm(bb.GetRight()), tomm(bb.GetBottom())
                m = min(w / 2, (rr - l) / 2 - 0.05, (bt - t) / 2 - 0.05)
                i0, j0 = r.g.cell(l + m, t + m); i1, j1 = r.g.cell(rr - m, bt - m)
                cells = {r.g.cell(x, y)}
                for i in range(i0, i1 + 1):
                    for j in range(j0, j1 + 1):
                        cx, cy = r.g.pos(i, j)
                        if p.GetShape() in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL):
                            ok = math.hypot(cx - x, cy - y) <= min(rr - l, bt - t) / 2 - m + 1e-6
                        else:
                            ok = l + m - 1e-6 <= cx <= rr - m + 1e-6 and t + m - 1e-6 <= cy <= bt - m + 1e-6
                        if ok:
                            cells.add((i, j))
                ls = [li for li, L in enumerate(LAYERS) if p.IsOnLayer(L)]
                return [(lay, i, j) for lay in ls for (i, j) in cells], (x, y)
            sa, pa_xy = ends(pa)
            sb, pb_xy = ends(pb)
            path = r.astar(code, w, sa, sb)
            if path is None and w > SIG_W:
                w = 1.0 if w > 1.0 else (0.5 if w > 0.5 else SIG_W)
                path = r.astar(code, w, sa, sb)
            if path is None:
                log("NÃO ROTEADO: %s %s-%s" % (name, pa.GetParent().GetReference() + "." + pa.GetNumber(), pb.GetParent().GetReference() + "." + pb.GetNumber()))
                cl[0] = cl[0] + cl.pop(k)  # desiste deste par
                continue
            r.commit(code, w, path, pa_xy, pb_xy)
            total += 1
            log("roteado %s %s.%s -> %s.%s (%.1f mm de grade, w=%.1f)" % (name, pa.GetParent().GetReference(), pa.GetNumber(), pb.GetParent().GetReference(), pb.GetNumber(), len(path) * G, w))
            cl[0] = cl[0] + cl.pop(k)
    return total
