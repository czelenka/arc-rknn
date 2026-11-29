# One-sided k-distance codec: quantised knots on a fixed k-grid, interpolation linear in the
# volume domain (Brownian-bridge mean) or in log-log, knot values chosen by a rate-distortion
# Viterbi search such that the decoded curve is >= the true k-distance for every k (exact recall).
import numpy as np, torch

DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")
BIG = 1e9


def lid_mle(r, K=256):
    return 1.0 / np.mean(np.log(r[:, K - 1:K] / r[:, :K - 1]), axis=1)


def knot_grid(kmin, K, J, p):
    """J knots from kmin to K, uniform in k^-p (p=1: Brownian time 1/k), p=0: uniform in log k."""
    g = np.exp(np.linspace(np.log(kmin), np.log(K), J)) if p == 0 else np.linspace(kmin ** -p, K ** -p, J) ** (-1 / p)
    ks = np.unique(np.round(g).astype(int))
    ks[0], ks[-1] = kmin, K
    return ks


def m_classes(m, C=16):
    lo, hi = np.percentile(m, [1, 99])
    centers = np.exp(np.linspace(np.log(lo), np.log(hi), C))
    cls = np.abs(np.log(m)[:, None] - np.log(centers)[None]).argmin(1)
    return cls, centers


def interp(Aa, Ab, ka, kb, k, mq, mode):
    """Decoded log-radius at k between knots (ka, Aa) and (kb, Ab). Shapes broadcast."""
    if mode == "loglog":
        t = (np.log(k) - np.log(ka)) / (np.log(kb) - np.log(ka))
        return (1 - t) * Aa + t * Ab
    s = (k - ka) / (kb - ka)
    return Aa + torch.log((1 - s) + s * torch.exp(mq * (Ab - Aa))) / mq


class Codec:
    def __init__(self, ks, eta, mode="vol", Q=24, lam=0.0, gamma=1.0, two_sided=False, lower=False, step=1):
        self.ks, self.eta, self.mode, self.Q, self.lam = np.asarray(ks), eta, mode, Q, lam
        self.two = two_sided   # True: central estimate, no guarantee, for answers without verification
        self.lower = lower     # True: lower envelope (decoded curve <= r_k for every k); symbols are deltas to a reference
        self.step = step       # lower envelope with a reference: gap symbols on a lattice `step` times coarser
        w = np.arange(ks[0], ks[-1] + 1, dtype=np.float64) ** -gamma   # gamma=1: uniform over log k
        self.w = w / w.sum()
        self.fixed = False
        self.bits = None  # list of (offset, tensor) per knot; None => no rate term

    def _dist(self, ex):
        d = torch.exp(ex.clamp(-6, 6)) - 1                            # relative rank excess by the exponent law
        if self.lower:
            return torch.where(ex > 1e-12, BIG, -d)                   # rank deficit, infeasible above the curve
        return d.abs() if self.two else torch.where(ex < -1e-12, BIG, d)

    def _rate(self, j, D):
        off, tab = self.bits[j]
        idx = D - off
        bad = (idx < 0) | (idx >= len(tab))
        return torch.where(bad, torch.full_like(idx, 1e6 if self.fixed else 40, dtype=torch.float64), tab[idx.clamp(0, len(tab) - 1)])

    @torch.no_grad()
    def encode(self, L, mq, ref=None, chunk=32768):
        """ref: integer levels of a reference code (the upper envelope); symbols are then ref - level."""
        out = [self._encode(L[i:i + chunk], mq[i:i + chunk], None if ref is None else ref[i:i + chunk]) for i in range(0, len(L), chunk)]
        return torch.cat(out)

    def _encode(self, L, mq, ref=None):
        ks, Q = self.ks, self.Q
        n, J = len(L), len(self.ks)
        q = (self.eta / mq)[:, None]                                  # lattice step in log r, per point
        base = torch.ceil(L[:, ks - 1] / q - 1e-9).long()             # lowest admissible level per knot
        if self.lower:
            top = torch.floor(L[:, ks - 1] / q + 1e-9).long()          # highest admissible level
            if ref is None:
                base = top - (Q - 1)
            else:                                                     # levels ref - step*g, g >= gmin
                gmin = torch.ceil((ref - top).double() / self.step).clamp(min=0).long()
                base = ref - self.step * (gmin + Q - 1)
        elif self.two:
            base = base - Q // 2
        o = torch.arange(Q, device=L.device) * (self.step if self.lower else 1)
        m3, q3 = mq[:, None, None], q[:, :, None]
        cost = torch.zeros(n, Q, dtype=torch.float64, device=L.device)
        A0 = (base[:, 0:1] + o) * q
        cost += self._dist(mq[:, None] * (A0 - L[:, ks[0] - 1:ks[0]])) * self.w[0]
        if self.bits is not None:
            lev = base[:, 0:1] + o
            cost += self.lam * self._rate(0, lev if ref is None else (ref[:, 0:1] - lev) // self.step)
        back = []
        for j in range(1, J):
            Aa = ((base[:, j - 1, None, None] + o[None, :, None]) * q3)
            Ab = ((base[:, j, None, None] + o[None, None, :]) * q3)
            seg = torch.zeros(n, Q, Q, dtype=torch.float64, device=L.device)
            for k in range(ks[j - 1] + 1, ks[j] + 1):
                ex = m3 * (interp(Aa, Ab, ks[j - 1], ks[j], k, m3, self.mode) - L[:, k - 1, None, None])
                seg += self._dist(ex) * self.w[k - ks[0]]
            tot = cost[:, :, None] + seg
            if self.bits is not None:
                D = ((base[:, j] - base[:, j - 1])[:, None, None] + o[None, None, :] - o[None, :, None] if ref is None
                     else ((ref[:, j] - base[:, j])[:, None, None] - o[None, None, :]) // self.step)
                tot = tot + self.lam * self._rate(j, D)
            cost, arg = tot.min(1)
            back.append(arg)
        oj = cost.argmin(1)
        path = [oj]
        for arg in reversed(back):
            oj = arg.gather(1, oj[:, None])[:, 0]
            path.append(oj)
        return base + o[torch.stack(path[::-1], 1)]                   # integer levels I[n, J] (o carries the step)

    @torch.no_grad()
    def decode(self, I, mq):
        """Upper bounds on log r_k for k = kmin..K, shape (n, K-kmin+1)."""
        ks = self.ks
        A = I.double() * (self.eta / mq)[:, None]
        cols = [A[:, 0:1]]
        for j in range(1, len(ks)):
            k = torch.arange(ks[j - 1] + 1, ks[j] + 1, device=I.device, dtype=torch.float64)[None]
            cols.append(interp(A[:, j - 1:j], A[:, j:j + 1], float(ks[j - 1]), float(ks[j]), k, mq[:, None], self.mode)
                        if self.mode == "vol" else
                        A[:, j - 1:j] + (A[:, j:j + 1] - A[:, j - 1:j]) * (torch.log(k) - np.log(ks[j - 1])) / (np.log(ks[j]) - np.log(ks[j - 1])))
        return torch.cat(cols, 1)

    def symbols(self, I, ref=None):
        return (ref - I) // self.step if ref is not None else torch.cat([I[:, :1], I[:, 1:] - I[:, :-1]], 1)

    def fit_rate(self, I, ref=None):
        """Static per-knot symbol models from the current encoding; returns entropy in bits/point."""
        S = self.symbols(I, ref)
        self.bits, H = [], 0.0
        for j in range(S.shape[1]):
            s = S[:, j]
            lo, hi = int(s.min()) - 8, int(s.max()) + 8
            c = torch.bincount(s - lo, minlength=hi - lo + 1).double()
            p = c / c.sum()
            H += float(-(p[p > 0] * torch.log2(p[p > 0])).sum())
            ps = (c + 0.5) / (c + 0.5).sum()
            self.bits.append((lo, -torch.log2(ps)))
        return H

    def fit_fixed(self, I, qlo=0.002):
        """Fixed-length fields: per knot a symbol window [quantile qlo, max]; zero rate inside, forbidden outside.
        Returns the record size in bits (random access, no entropy coder)."""
        S = self.symbols(I)
        self.bits, total = [], 0
        for j in range(S.shape[1]):
            s = S[:, j]
            lo, hi = int(torch.quantile(s.double(), qlo).floor()), int(s.max())
            b = int(np.ceil(np.log2(hi - lo + 1)))
            self.bits.append((lo, torch.zeros(2 ** b, dtype=torch.float64, device=I.device)))
            total += b
        return total


@torch.no_grad()
def rank_inflation(hiL, T, kmin, m):
    """Exact in-sample cost (Prop. 1): mean_x rank_x(hi_k) / k per k. T: (n, Kext) sorted distances."""
    hi = torch.exp(hiL)
    rk = torch.searchsorted(T, hi.contiguous(), right=True).double()
    over = rk >= T.shape[1]
    ext = T.shape[1] * (hi / T[:, -1:]) ** m[:, None]
    rk = torch.where(over, ext, rk)
    k = torch.arange(kmin, kmin + hi.shape[1], device=hi.device, dtype=torch.float64)[None]
    return (rk / k).mean(0).cpu().numpy(), float(over.double().mean())


@torch.no_grad()
def recall_precision(estL, T, kmin):
    """Answering d(q,x) <= est_k(x) without verification: exact in-sample recall and precision per k."""
    rk = torch.searchsorted(T, torch.exp(estL).contiguous(), right=True).double()
    k = torch.arange(kmin, kmin + estL.shape[1], device=estL.device, dtype=torch.float64)[None]
    tp = torch.minimum(rk, k).sum(0)
    return (tp / (k * len(T))[0]).cpu().numpy(), (tp / rk.sum(0)).cpu().numpy()


def encode_lower(cl, L, mq, Ih, Lk):
    """Lower envelope with the 24-level window, then the few rows whose curve jumps up inside a segment
    (isolated points; the chord lies above the curve and the knots must drop far) re-encoded with wider
    windows until feasible. Same symbol models, so the rate term and the entropy count the tail."""
    Il = cl.encode(L, mq, ref=Ih)
    for Q in (96, 384, 1536, 6144):
        bad = ((cl.decode(Il, mq) - Lk).max(1).values > 1e-9).nonzero()[:, 0]
        if len(bad) == 0:
            return Il
        cw = Codec(cl.ks, cl.eta, cl.mode, Q=Q, lam=cl.lam, lower=True, step=cl.step); cw.bits, cw.fixed = cl.bits, cl.fixed
        Il[bad] = cw.encode(L[bad], mq[bad], ref=Ih[bad], chunk=max(1, 2 ** 25 // Q ** 2))
    # still infeasible (a jump of thousands of lattice steps inside a segment, at small eta / high LID on
    # GIST-1M): flat envelope at the row's minimum radius, feasible by monotonicity, on the gap lattice
    bad = ((cl.decode(Il, mq) - Lk).max(1).values > 1e-9).nonzero()[:, 0]
    q = (cl.eta / mq[bad])[:, None]; flat = torch.floor(Lk[bad].min(1, keepdim=True).values / q + 1e-9).long()
    g = torch.ceil((Ih[bad] - flat).double() / cl.step).long()
    Il[bad] = Ih[bad] - cl.step * g
    assert float((cl.decode(Il, mq) - Lk).max()) < 1e-9, "lower envelope infeasible"
    return Il
