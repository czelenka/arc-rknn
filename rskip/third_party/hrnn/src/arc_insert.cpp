// Insertion prototype in C++ (side experiment, not part of the paper's evaluation): the arc index
// of rankdomain/ins_e2e.py under single inserts, timed on one thread. Inputs from rankdomain/ins_export.py (start state: the 90 %
// set with its c2m48 code, the frozen codec with its rate tables, lift and lists pdc100_W64). The graph over [x, e(x)] is built on
// --threads threads (M, efC, seed 1), then the points of B are inserted in order on one thread, each in five timed phases:
//   search  self-query of p at k = 256 (ins_e2e.collect: plain beam E, lists of the L closest of the beam, best-first continuation
//           in lifted distance with patience pat over level-0 links and list prefixes), every evaluated point and its d^2 kept
//   code    p's curve: its 257 nearest among the evaluated points; LID class, head (lattice ceil with error feedback), tail
//           (Viterbi of the frozen codec, two-sided, rate term); lift with R, theta_max and the build radii frozen
//   rows    members (d^2 <= r^_256(x)^2): d(x, p) into x's buffer (sorted), cached r^_100 / r^_256 and ee of x updated
//   lists   p's list from the members at k_pd = 100; p into the lists of its 100 nearest (--rescan 1: the list's keys recomputed
//           first, one distance per entry, as ins_e2e.lists_add)
//   graph   hnswlib addPoint of [p, e(p)]; links of points whose lift moved are not touched
// Served curve of a row: decoded code (r_1..r_7 := r_8, head 8..KH, tail above, non-decreasing), then the k-th smallest of
// (that curve, the row's buffer). After the inserts: state dump (graph, ee, served radii at k = 10 / 100 / 256, lists; read by
// ins_export.py eval), then compaction (every buffered row re-encoded from its merged curve: head re-latticed, tail by Viterbi;
// timed on one thread and on --threads) and a second dump. Self-checks at the start: served radii of the 90 % set against
// Python's, Viterbi levels of 4096 build rows against the GPU encoder's.
// --export <dir>: after the compaction, the index in arc_search's inputs (rankdomain/jobs/ins_cluster.sh):
// code_c2m48_* (ks, hi = knot levels, hd = head lattice values, cls, cen, eta, fmt.txt P1 with j0 of --drop at KH, widths derived by
// arc_search), extra.bin (lift of the served r_100, n x 2 float32), pdc100.{off,i32} (the lists) and graph.hnsw (arc_search --graph_from).
// --lowk <file>: the stored first radii r_1..r_7 of rankdomain/lowk.py (n x 7 uint16: offset of the
// lattice ceiling of r_k below the head's g_8, 65535 for radius 0; the file of the 90 % set from rankdomain/ins_export.py, rows of B
// unused). The decoded curve then has the stored radii at k < 8 in place of r_8 (and of the bounds of --lowb, which is switched off),
// so the merge with the buffer is tight at every k. A new point takes r_1..r_7 from its self-query (code phase); the compaction
// re-encodes the seven values of a buffered row with head and tail (a stored radius keeps its lattice value, a buffered distance is
// rounded up as lowk.py does). The dumps write <state>_lowk_c2m48.bin and --export writes lowk_c2m48.bin (arc_search --lowk).
// Without --lowk nothing changes. --eks: the k of the served radii in the dumps (default 10,100,256, the layout ins_export.py eval reads).
#include "utils.h"

#include <cmath>
#include <algorithm>
#include <cstring>
#include <iomanip>
#include <map>
#include <numeric>
#include <queue>
#include <sstream>

using hnswlib::labeltype;
using hnswlib::tableint;

template <class T>
std::vector<T> rd(const std::string& path, size_t expect) {
    std::ifstream f(path, std::ios::binary | std::ios::ate);
    if (!f) throw std::runtime_error("Cannot open: " + path);
    size_t nb = static_cast<size_t>(f.tellg());
    f.seekg(0);
    std::vector<T> v(nb / sizeof(T));
    f.read(reinterpret_cast<char*>(v.data()), static_cast<std::streamsize>(nb));
    if (!f || (expect && v.size() != expect)) throw std::runtime_error("read / size: " + path);
    return v;
}
template <class T>
void wr(const std::string& path, const std::vector<T>& v) {
    std::ofstream f(path, std::ios::binary);
    f.write(reinterpret_cast<const char*>(v.data()), static_cast<std::streamsize>(v.size() * sizeof(T)));
}
double sec(Clock::time_point a, Clock::time_point b) { return std::chrono::duration<double>(b - a).count(); }
double pct(std::vector<double> s, double p) {
    std::sort(s.begin(), s.end());
    return s.empty() ? 0 : s[std::min(s.size() - 1, size_t(p * double(s.size())))];
}

struct Ev { int32_t x; float d2; };
using HQ = std::priority_queue<std::pair<double, int32_t>, std::vector<std::pair<double, int32_t>>, std::greater<>>;  // min-heap

struct Arc {
    size_t n, d, nA, nB, J, Q, KMIN, KH, K, KPD, W;
    double eta, lam, fl, R, th_max;
    std::vector<float> X;
    std::vector<int32_t> A, B, I, gh, ks, Lst, lcnt;
    std::vector<uint8_t> cls, pres;
    std::vector<double> cen, w, Fs, lkeys, r100, r256, ee;
    std::vector<int64_t> boff;
    std::vector<std::vector<double>> btab;
    std::vector<std::vector<float>> buf;
    // lowb: upper bounds of r_1..r_7 (ascending) over the points of epoch <= enc[x], i.e. the points the code of x already counts;
    // kept until the row is compacted (the compact form stores no rank below 8). ep: insert epoch of a point (A: 0, B[i]: i + 1).
    int lowmode = 0;
    uint32_t cur_ep = 0;
    std::vector<std::vector<float>> lowb;
    std::vector<uint32_t> ep, enc;
    std::vector<uint16_t> low;  // --lowk: n x 7 stored offsets of r_1..r_7 below g_8 (rankdomain/lowk.py); empty without the option
    std::unique_ptr<hnswlib::L2Space> xs, ls;
    std::unique_ptr<hnswlib::HierarchicalNSW<float>> G;
    std::vector<int32_t> labof, intof;
    hnswlib::DISTFUNC<float> df;
    void* dfp;
    size_t ndc = 0;
    std::vector<uint32_t> tag;
    uint32_t tg = 0;

    float d2(const float* q, size_t x) { ndc++; return df(q, X.data() + x * d, dfp); }

    // ---- decode ----
    double ltail(size_t x, int k, double mq, double u) const {  // log of the decoded tail at k (codec.interp, mode vol)
        size_t j = size_t(std::lower_bound(ks.begin(), ks.end(), k) - ks.begin());
        const int32_t* h = I.data() + x * J;
        if (ks[j] == k) return h[j] * u;
        double a = h[j - 1] * u, b = h[j] * u, s = double(k - ks[j - 1]) / double(ks[j] - ks[j - 1]);
        return a + std::log((1 - s) + s * std::exp(mq * (b - a))) / mq;
    }
    double lserved(size_t x, int k) const {  // log of the decoded curve at k, cumulative maximum included
        double mq = cen[cls[x]], u = eta / mq;
        const int32_t* g = gh.data() + x * (KH - 7);
        if (k < int(KMIN) && !low.empty()) {  // --lowk: the stored radius (lowk.py decode; radius 0 as log -inf)
            const uint16_t o = low[x * 7 + size_t(k - 1)];
            return o == 65535 ? -INFINITY : double(g[0] - int32_t(o)) * u;
        }
        if (k < int(KMIN)) return lowb[x].empty() ? g[0] * u : std::min(double(std::log(lowb[x][k - 1])), g[0] * u);  // k < 8: r_8 or the bound
        if (k <= int(KH)) return g[k - 8] * u;                            // head non-decreasing
        double v = std::max(g[KH - 8] * u, ltail(x, int(KH) + 1, mq, u));  // a segment is monotone: its maximum sits at an end
        const int32_t* h = I.data() + x * J;
        for (size_t j = 0; j < J && ks[j] <= k; j++)
            if (ks[j] > int(KH)) v = std::max(v, h[j] * u);
        return std::max(v, ltail(x, k, mq, u));
    }
    double served(size_t x, int k) const {  // k-th smallest of (decoded curve V, sorted buffer b) = min_j max(V(k - j), b_j)
        const auto& b = buf[x];
        int m = int(std::min(b.size(), size_t(k)));
        auto V = [&](int j) { return k - j >= 1 ? std::exp(lserved(x, k - j)) : 0.0; };
        int lo = 1, hi = m + 1;  // b_j - V(k - j) increases in j: first j with b_j >= V(k - j), O(log m) decodes
        while (lo < hi) { int mid = (lo + hi) / 2; if (double(b[mid - 1]) >= V(mid)) hi = mid; else lo = mid + 1; }
        double best = lo <= m ? std::max(V(lo), double(b[lo - 1])) : INFINITY;
        return std::min(best, std::max(V(lo - 1), lo >= 2 ? double(b[lo - 2]) : 0.0));
    }
    void served_all(size_t x, double* V) const {  // k = 1..K, merged with the buffer
        double mq = cen[cls[x]], u = eta / mq;
        const int32_t* g = gh.data() + x * (KH - 7);
        for (size_t k = KMIN; k <= KH; k++) V[k - 1] = g[k - 8] * u;
        for (size_t k = KH + 1; k <= K; k++) V[k - 1] = std::max(V[k - 2], ltail(x, int(k), mq, u));
        for (size_t k = 1; k < KMIN; k++)
            V[k - 1] = !low.empty() ? lserved(x, int(k)) : lowb[x].empty() ? V[KMIN - 1] : std::min(double(std::log(lowb[x][k - 1])), V[KMIN - 1]);
        for (size_t k = 0; k < K; k++) V[k] = std::exp(V[k]);
        const auto& b = buf[x];
        if (b.empty()) return;
        std::vector<double> o(K);
        size_t ia = 0, ib = 0;
        for (size_t k = 0; k < K; k++) o[k] = (ib < b.size() && double(b[ib]) < V[ia]) ? double(b[ib++]) : V[ia++];
        std::copy(o.begin(), o.end(), V);
    }
    void cache(size_t x) { r100[x] = served(x, int(KPD)); r256[x] = served(x, int(K)); ee[x] = R * R - r100[x] * r100[x]; }

    // ---- encode ----
    double rate(size_t j, int64_t D) const {
        int64_t i = D - boff[j];
        return (i < 0 || i >= int64_t(btab[j].size())) ? 40.0 : btab[j][size_t(i)];
    }
    void viterbi(const double* L, double mq, int32_t* out) const {  // codec.Codec._encode, two-sided, mode vol, rate term
        const double lo = std::exp(-6.0), hi = std::exp(6.0);
        auto dist = [&](double e) { return std::fabs(std::min(std::max(e, lo), hi) - 1.0); };
        const double q = eta / mq;
        const int Qi = int(Q);
        thread_local std::vector<int64_t> base;
        thread_local std::vector<double> cost, nc, a, b, E, wt, G;
        thread_local std::vector<uint8_t> back;
        base.resize(J); cost.resize(Q); nc.resize(Q); back.resize(J * Q); E.resize(2 * Q - 1); G.resize(Q);
        for (int o = 0; o < Qi; o++) G[o] = std::exp(eta * o);
        for (size_t j = 0; j < J; j++) base[j] = int64_t(std::ceil(L[ks[j] - 1] / q - 1e-9)) - Qi / 2;
        for (int o = 0; o < Qi; o++) {
            int64_t lev = base[0] + o;
            cost[o] = dist(std::exp(eta * double(lev) - mq * L[ks[0] - 1])) * w[0] + lam * rate(0, lev);
        }
        for (size_t j = 1; j < J; j++) {
            int k0 = ks[j - 1], S = ks[j] - k0;
            int64_t D0 = base[j] - base[j - 1];
            // seg(oa, ob) = sum_t dist(a(oa, t) b(ob - oa, t)) w_t with exp(ex) = a b (codec.interp in the exponent), the inner loop
            // over ob (contiguous in seg and in b); per cell the sum still runs over t in order
            b.resize(2 * Q - 1); a.resize(Q * Q);
            std::fill(a.begin(), a.end(), 0.0);
            for (int dd = -(Qi - 1); dd < Qi; dd++) E[dd + Qi - 1] = std::exp(eta * double(D0 + dd));
            for (int t = 0; t < S; t++) {
                int k = k0 + 1 + t;
                double s = double(k - k0) / double(S), wk = w[k - ks[0]];
                double a0 = std::exp(eta * double(base[j - 1]) - mq * L[k - 1]);  // a(oa) = a0 e^(eta oa)
                for (int dd = 0; dd < 2 * Qi - 1; dd++) b[dd] = (1 - s) + s * E[dd];
                for (int oa = 0; oa < Qi; oa++) {
                    double av = a0 * G[oa];
                    const double* pb = b.data() + (Qi - 1 - oa);
                    double* sg = a.data() + oa * Qi;
#pragma omp simd
                    for (int ob = 0; ob < Qi; ob++) sg[ob] += std::fabs(std::min(std::max(av * pb[ob], lo), hi) - 1.0) * wk;
                }
            }
            for (int ob = 0; ob < Qi; ob++) {
                double best = INFINITY;
                int arg = 0;
                for (int oa = 0; oa < Qi; oa++) {
                    double tot = cost[oa] + a[oa * Qi + ob] + lam * rate(j, D0 + ob - oa);
                    if (tot < best) { best = tot; arg = oa; }
                }
                nc[ob] = best;
                back[j * Q + ob] = uint8_t(arg);
            }
            std::swap(cost, nc);
        }
        int oj = int(std::min_element(cost.begin(), cost.end()) - cost.begin());
        out[J - 1] = int32_t(base[J - 1] + oj);
        for (size_t j = J - 1; j >= 1; j--) { oj = back[j * Q + oj]; out[j - 1] = int32_t(base[j - 1] + oj); }
    }
    void head(size_t x, const double* V, double u) {  // codepack.head_encode on the radii V (k = 1..K)
        int32_t* g = gh.data() + x * (KH - 7);
        int64_t prev = 0;
        for (size_t k = KMIN; k <= KH; k++) {
            int64_t gk = int64_t(std::ceil(std::log(V[k - 1]) / u - 1e-9));
            prev = k == KMIN ? gk : prev + std::min<int64_t>(gk - prev, 255);
            g[k - 8] = int32_t(prev);
        }
    }
    uint16_t low_off(double r, int64_t g8, double u) const {  // lowk.py encode of one radius against g_8 on the lattice u
        if (r == 0) return 65535;
        int64_t off = std::clamp<int64_t>(g8 - int64_t(std::ceil(std::log(std::max(r, fl)) / u)), 0, 65534);
        if (off > 0 && std::exp(double(g8 - off) * u) < r) off--;  // rounding of log and exp: one lattice step up
        return uint16_t(off);
    }
    void encode_new(size_t p, const double* T) {  // T: 257 radii, ascending
        std::vector<double> Tn(K + 1), L(K);
        for (size_t k = 0; k <= K; k++) Tn[k] = std::max(T[k], fl);
        double s = 0;
        for (size_t k = 0; k + 1 < K; k++) s += std::log(Tn[K - 1] / Tn[k]);
        double m = std::min(std::max(1.0 / (s / double(K - 1)), 2.0), 100.0);
        size_t c = 0;
        for (size_t i = 1; i < cen.size(); i++)
            if (std::fabs(std::log(m) - std::log(cen[i])) < std::fabs(std::log(m) - std::log(cen[c]))) c = i;
        cls[p] = uint8_t(c);
        double mq = cen[c], u = eta / mq;
        head(p, Tn.data(), u);
        if (!low.empty())  // --lowk: r_1..r_7 of the new point, unfloored as lowk.py takes them (0: a duplicate)
            for (size_t k = 0; k + 1 < KMIN; k++) low[p * 7 + k] = low_off(T[k], gh[p * (KH - 7)], u);
        for (size_t k = 0; k < K; k++) L[k] = 0.5 * (std::log(Tn[k]) + std::log(Tn[k + 1]));
        viterbi(L.data(), mq, I.data() + p * J);
    }
    void compact(size_t x) {  // ins_proto.from_merged, mode vit; the class stays
        std::vector<double> V(K), Lt(K);
        served_all(x, V.data());
        double mq = cen[cls[x]], u = eta / mq;
        const int64_t g8o = gh[x * (KH - 7)];
        head(x, V.data(), u);
        if (!low.empty()) {  // --lowk: the first seven of (stored radii, buffer), in served_all's order, against the new g_8
            const int64_t g8 = gh[x * (KH - 7)];
            const auto& b = buf[x];
            uint16_t* l = low.data() + x * 7;
            uint16_t lo[7];
            std::copy(l, l + 7, lo);
            for (size_t k = 0, ia = 0, ib = 0; k < 7; k++) {
                const uint16_t o = lo[ia];
                if (ib < b.size() && double(b[ib]) < (o == 65535 ? 0.0 : std::exp(double(g8o - o) * u))) l[k] = low_off(double(b[ib++]), g8, u);
                else { l[k] = o == 65535 ? o : uint16_t(std::clamp<int64_t>(g8 - (g8o - o), 0, 65534)); ia++; }  // lattice value kept
            }
        }
        for (size_t k = 0; k < K; k++) Lt[k] = k < KH ? 0.5 * (std::log(V[k]) + std::log(V[k + 1])) : std::log(V[k]);
        viterbi(Lt.data(), mq, I.data() + x * J);
        std::vector<float>().swap(buf[x]);
        std::vector<float>().swap(lowb[x]); enc[x] = cur_ep;
    }
    void low_bounds(size_t x, const std::vector<Ev>& ev, size_t m) {  // lowb of row x from its graph neighbours and the m points nearest the new point
        std::vector<float> c;
        const float* xx = X.data() + x * d;
        auto add = [&](int32_t y) { if (size_t(y) != x && pres[y] && ep[y] <= enc[x]) c.push_back(float(std::max(std::sqrt(double(d2(xx, y))), fl))); };
        links(int32_t(x), add);
        for (size_t t = 0; t < m; t++) add(ev[t].x);
        std::sort(c.begin(), c.end());
        c.erase(std::unique(c.begin(), c.end()), c.end());  // a point can be both a neighbour and near the new point (equal distance)
        c.resize(KMIN - 1, INFINITY);
        lowb[x] = c;
    }
    void lift(double r, float* e) const {
        double th = th_max * (double(std::lower_bound(Fs.begin(), Fs.end(), r) - Fs.begin()) + 0.5) / double(Fs.size());
        double z = std::sqrt(std::max(R * R - r * r, 0.0));
        e[0] = float(z * std::cos(th)); e[1] = float(z * std::sin(th));
    }

    // ---- search ----
    template <class F>
    void links(int32_t c, F f) const {  // level-0 neighbours (labels) of label c
        unsigned* ll = (unsigned*)G->get_linklist0(tableint(intof[c]));
        size_t sz = G->getListCount(ll);
        tableint* nb = (tableint*)(ll + 1);
        for (size_t i = 0; i < sz; i++) f(labof[nb[i]]);
    }
    void collect(const float* q, std::vector<Ev>& ev, size_t E, size_t L, size_t P, int pat) {  // ins_e2e.collect, kk2 = 0
        ev.clear();
        tg++;
        tableint cur = G->enterpoint_node_;
        double curd = d2(q, labof[cur]) + ee[labof[cur]];
        for (int lv = G->maxlevel_; lv > 0; lv--) {
            bool ch = true;
            while (ch) {
                ch = false;
                unsigned* ll = (unsigned*)G->get_linklist(cur, lv);
                size_t sz = G->getListCount(ll);
                tableint* nb = (tableint*)(ll + 1);
                for (size_t i = 0; i < sz; i++) {
                    int32_t y = labof[nb[i]];
                    double dd = d2(q, y) + ee[y];
                    if (dd < curd) { curd = dd; cur = nb[i]; ch = true; }
                }
            }
        }
        int32_t e0 = labof[cur];
        tag[e0] = tg;
        ev.push_back({e0, float(curd - ee[e0])});
        HQ cand;
        std::priority_queue<std::pair<double, int32_t>> beam;  // max-heap
        cand.push({ev[0].d2, e0}); beam.push({ev[0].d2, e0});
        while (!cand.empty()) {
            auto [sc, c] = cand.top();
            if (sc > beam.top().first && beam.size() >= E) break;
            cand.pop();
            links(c, [&](int32_t y) {
                if (tag[y] == tg) return;
                tag[y] = tg;
                double dd = d2(q, y);
                ev.push_back({y, float(dd)});
                if (beam.size() < E || dd < beam.top().first) {
                    cand.push({dd, y}); beam.push({dd, y});
                    if (beam.size() > E) beam.pop();
                }
            });
        }
        std::vector<std::pair<double, int32_t>> sd;
        while (!beam.empty()) { sd.push_back(beam.top()); beam.pop(); }
        std::sort(sd.begin(), sd.end());
        for (size_t t = 0; t < std::min(L, sd.size()); t++) {
            int32_t yv = sd[t].second;
            for (int32_t j = 0; j < std::min<int32_t>(int32_t(P), lcnt[yv]); j++) {
                int32_t x = Lst[size_t(yv) * W + j];
                if (tag[x] == tg) continue;
                tag[x] = tg;
                ev.push_back({x, d2(q, x)});
            }
        }
        std::vector<std::pair<double, int32_t>> hv;
        for (auto& e : ev) hv.push_back({double(e.d2) + ee[e.x], e.x});
        HQ hk(std::greater<>(), std::move(hv));
        int since = 0;
        while (!hk.empty() && since < pat) {
            int32_t c = hk.top().second;
            hk.pop();
            bool nw = false;
            auto vis = [&](int32_t y) {
                if (tag[y] == tg) return;
                tag[y] = tg;
                double dd = d2(q, y);
                ev.push_back({y, float(dd)});
                hk.push({dd + ee[y], y});
                if (dd <= r256[y] * r256[y]) nw = true;
            };
            links(c, vis);
            for (int32_t j = 0; j < std::min<int32_t>(int32_t(P), lcnt[c]); j++) vis(Lst[size_t(c) * W + j]);
            since = nw ? 0 : since + 1;
        }
    }
    size_t list_insert(int32_t y, int32_t p, double kp) {  // ins_e2e.list_insert; returns the probes
        int32_t c = lcnt[y], lo = 0, hi = c;
        size_t pr = 0;
        double* ky = lkeys.data() + size_t(y) * W;
        int32_t* ly = Lst.data() + size_t(y) * W;
        while (lo < hi) {
            int32_t mid = (lo + hi) / 2;
            pr++;
            if (ky[mid] <= kp) lo = mid + 1; else hi = mid;
        }
        if (lo >= int32_t(W)) return pr;
        int32_t e = std::min(c, int32_t(W) - 1);
        for (int32_t t = e; t > lo; t--) { ly[t] = ly[t - 1]; ky[t] = ky[t - 1]; }
        ly[lo] = p; ky[lo] = kp; lcnt[y] = std::min(c + 1, int32_t(W));
        return pr;
    }

    void dump(const std::string& pre, const std::vector<int>& eks) {
        std::vector<double> rh(n * eks.size(), 0.0);
        for (size_t x = 0; x < n; x++)
            if (pres[x])
                for (size_t t = 0; t < eks.size(); t++) rh[x * eks.size() + t] = served(x, eks[t]);
        std::vector<int64_t> off(n + 1, 0);
        std::vector<int32_t> ids;
        for (size_t x = 0; x < n; x++) {
            for (int32_t j = 0; j < lcnt[x]; j++) ids.push_back(Lst[x * W + j]);
            off[x + 1] = int64_t(ids.size());
        }
        wr(pre + "_pres.bin", pres); wr(pre + "_ee.bin", ee); wr(pre + "_rh.bin", rh); wr(pre + "_loff.bin", off); wr(pre + "_lids.bin", ids);
        if (!low.empty()) wr(pre + "_lowk_c2m48.bin", low);  // the stored offsets; before the compaction the buffers are not in them
        G->saveIndex(pre + ".hnsw");
    }
};

int main(int argc, char* argv[]) {
    std::string dir, out_path, tag_s, gcache, xdir, lowk_path, eks_s;
    size_t nins, E, Lseeds, nchk_max, exact_every;
    int pat, rescan, threads, compact, dump, lowb;
    po::options_description desc("Arc-lift RkNN index under single inserts");
    desc.add_options()("help,h", "Show help")
        ("dir", po::value<std::string>(&dir)->required(), "export directory of rankdomain/ins_export.py (data/cache/ins/cpp_<split>)")
        ("nins", po::value<size_t>(&nins)->default_value(0), "points of B inserted (0: all)")
        ("E", po::value<size_t>(&E)->default_value(256), "self-query: beam width")
        ("L", po::value<size_t>(&Lseeds)->default_value(3), "self-query: list seeds")
        ("pat", po::value<int>(&pat)->default_value(64), "self-query: continuation patience")
        ("rescan", po::value<int>(&rescan)->default_value(1), "list keys recomputed before a list insert (1) or stale (0)")
        ("threads", po::value<int>(&threads)->default_value(16), "threads of the initial build and of the parallel compaction")
        ("compact", po::value<int>(&compact)->default_value(1), "compaction after the inserts (re-encode every buffered row)")
        ("dump", po::value<int>(&dump)->default_value(1), "state dumps for ins_export.py eval")
        ("lowb", po::value<int>(&lowb)->default_value(0), "bounds of r_1..r_7 for rows an insert reaches below rank 8 (kept until compaction)")
        ("lowk", po::value<std::string>(&lowk_path)->default_value(""), "stored r_1..r_7 of the start state (n x 7 uint16, rankdomain/lowk.py): used, updated and written; replaces --lowb")
        ("eks", po::value<std::string>(&eks_s)->default_value("10,100,256"), "k of the served radii in the state dumps")
        ("nchk", po::value<size_t>(&nchk_max)->default_value(4096), "Viterbi self-check rows (0: off)")
        ("exact_every", po::value<size_t>(&exact_every)->default_value(0), "untimed brute-force check of members and kNN on every N-th insert (0: off)")
        ("tag", po::value<std::string>(&tag_s)->default_value(""), "suffix of the state dumps")
        ("export", po::value<std::string>(&xdir)->default_value(""), "after the compaction: the index in arc_search's input formats into this directory")
        ("graph_cache", po::value<std::string>(&gcache)->default_value(""), "graph of A: loaded if the file exists, else built and saved there")
        ("out", po::value<std::string>(&out_path)->required(), "output JSON");
    po::variables_map vm;
    po::store(po::parse_command_line(argc, argv, desc), vm);
    if (vm.count("help")) { std::cout << desc << std::endl; return 0; }
    po::notify(vm);

    std::map<std::string, std::string> par;
    {
        std::ifstream f(dir + "/params.txt");
        std::string k, v;
        while (f >> k >> v) par[k] = v;
    }
    auto pi = [&](const char* k) { return size_t(std::stoll(par.at(k))); };
    auto pf = [&](const char* k) { return std::stod(par.at(k)); };
    Arc a;
    a.n = pi("n"); a.d = pi("d"); a.nA = pi("nA"); a.nB = pi("nB"); a.J = pi("J"); a.Q = pi("Q"); a.KMIN = pi("KMIN"); a.KH = pi("KH");
    a.K = pi("K"); a.KPD = pi("KPD"); a.W = pi("W");
    a.eta = pf("eta"); a.lam = pf("lam"); a.fl = pf("fl"); a.R = pf("R"); a.th_max = pf("th_max");
    if (par.at("low") != "keep") throw std::runtime_error("only low = keep");
    const size_t n = a.n, d = a.d, J = a.J, W = a.W, dl = d + 2;
    auto Xf = load_fbin(dir + "/X.fbin");
    a.X = std::move(Xf.data);
    a.A = rd<int32_t>(dir + "/A.bin", a.nA); a.B = rd<int32_t>(dir + "/B.bin", a.nB);
    a.I = rd<int32_t>(dir + "/I.bin", n * J); a.gh = rd<int32_t>(dir + "/gh.bin", n * (a.KH - 7)); a.cls = rd<uint8_t>(dir + "/cls.bin", n);
    a.cen = rd<double>(dir + "/cen.bin", 0); a.ks = rd<int32_t>(dir + "/ks.bin", J); a.w = rd<double>(dir + "/w.bin", size_t(a.ks[J - 1] - a.ks[0] + 1));
    a.Fs = rd<double>(dir + "/Fs.bin", a.nA);
    auto E2 = rd<float>(dir + "/E2.bin", 2 * n);
    a.Lst = rd<int32_t>(dir + "/Lst.bin", n * W); a.lcnt = rd<int32_t>(dir + "/lcnt.bin", n); a.lkeys = rd<double>(dir + "/lkeys.bin", n * W);
    a.boff = rd<int64_t>(dir + "/boff.bin", J);
    {
        auto bl = rd<int64_t>(dir + "/blen.bin", J);
        auto bt = rd<double>(dir + "/btab.bin", 0);
        size_t o = 0;
        for (size_t j = 0; j < J; j++) { a.btab.emplace_back(bt.begin() + o, bt.begin() + o + bl[j]); o += bl[j]; }
    }
    a.buf.resize(n); a.lowb.resize(n); a.ep.assign(n, 0); a.enc.assign(n, 0); a.r100.assign(n, 0); a.r256.assign(n, 0); a.ee.assign(n, 0); a.pres.assign(n, 0); a.tag.assign(n, 0);
    a.xs = std::make_unique<hnswlib::L2Space>(d); a.ls = std::make_unique<hnswlib::L2Space>(dl);
    a.df = a.xs->get_dist_func(); a.dfp = a.xs->get_dist_func_param();
    const bool lk = !lowk_path.empty();
    if (lk) {
        if (a.KMIN != 8) throw std::runtime_error("--lowk needs KMIN = 8");
        a.low = rd<uint16_t>(lowk_path, n * 7);
        lowb = 0;
        std::cout << "lowk " << lowk_path << ": 14 B/pt, stored r_1..r_7 (--lowb off)" << std::endl;
    }
    for (auto x : a.A) { a.pres[x] = 1; a.cache(x); }
    std::cout << "arc_insert: n " << n << " |A| " << a.nA << " |B| " << a.nB << " J " << J << " Q " << a.Q << " W " << W << std::endl;

    std::ostringstream js;
    js << std::setprecision(6) << "{\"dir\": \"" << dir << "\", \"E\": " << E << ", \"L\": " << Lseeds << ", \"pat\": " << pat << ", \"rescan\": " << rescan;
    {  // self-checks
        auto cr = rd<double>(dir + "/chk_r.bin", 2 * a.nA);
        double mx = 0;
        for (size_t i = 0; i < a.nA; i++) {
            size_t x = a.A[i];
            mx = std::max({mx, std::fabs(a.r100[x] / cr[2 * i] - 1), std::fabs(a.r256[x] / cr[2 * i + 1] - 1)});
        }
        size_t nchk = std::min(nchk_max, pi("nchk")), same = 0, maxd = 0;
        auto rows = rd<int32_t>(dir + "/chk_rows.bin", pi("nchk"));
        auto L = rd<double>(dir + "/chk_L.bin", pi("nchk") * a.K);
        auto Ie = rd<int32_t>(dir + "/chk_I.bin", pi("nchk") * J);
        std::vector<int32_t> o(J);
        auto t0 = Clock::now();
        for (size_t i = 0; i < nchk; i++) {
            a.viterbi(L.data() + i * a.K, a.cen[a.cls[a.A[rows[i]]]], o.data());
            bool eq = true;
            for (size_t j = 0; j < J; j++) { size_t dj = size_t(std::abs(o[j] - Ie[i * J + j])); maxd = std::max(maxd, dj); eq &= dj == 0; }
            same += eq;
        }
        double vus = nchk ? 1e6 * sec(t0, Clock::now()) / double(nchk) : 0;
        std::cout << "selfcheck: served r_100 / r_256 vs Python max rel diff " << mx << "; Viterbi rows equal " << same << " / " << nchk
                  << ", max level diff " << maxd << ", " << std::fixed << std::setprecision(1) << vus << " us/row" << std::endl;
        js << ", \"chk_served_maxrel\": " << mx << ", \"chk_vit_equal\": " << same << ", \"chk_vit_rows\": " << nchk << ", \"chk_vit_maxdiff\": " << maxd
           << ", \"viterbi_us\": " << vus;
    }

    auto t0 = Clock::now();
    bool loaded = !gcache.empty() && std::filesystem::exists(gcache);
    if (loaded) a.G = std::make_unique<hnswlib::HierarchicalNSW<float>>(a.ls.get(), gcache, false, n);
    else a.G = std::make_unique<hnswlib::HierarchicalNSW<float>>(a.ls.get(), n, pi("M"), pi("efC"), 1);
    if (!loaded) {
        std::vector<float> blk(a.nA * dl);
        for (size_t i = 0; i < a.nA; i++) {
            size_t x = a.A[i];
            std::copy(a.X.begin() + x * d, a.X.begin() + (x + 1) * d, blk.begin() + i * dl);
            blk[i * dl + d] = E2[2 * x]; blk[i * dl + d + 1] = E2[2 * x + 1];
        }
        a.G->addPoint(blk.data(), labeltype(a.A[0]));
#pragma omp parallel for schedule(dynamic, 1024) num_threads(threads)
        for (long long i = 1; i < (long long)a.nA; i++) a.G->addPoint(blk.data() + i * dl, labeltype(a.A[i]));
        if (!gcache.empty()) a.G->saveIndex(gcache);
    }
    if (a.G->cur_element_count != a.nA) throw std::runtime_error("graph size");
    double build_s = sec(t0, Clock::now());
    a.labof.assign(n, -1); a.intof.assign(n, -1);
    for (size_t t = 0; t < a.G->cur_element_count; t++) { a.labof[t] = int32_t(a.G->getExternalLabel(tableint(t))); a.intof[a.labof[t]] = int32_t(t); }
    std::cout << "graph on |A| " << (loaded ? "loaded from " + gcache : "built") << " in " << std::fixed << std::setprecision(0) << build_s << "s" << std::endl;
    js << ", \"build_s\": " << build_s;

    // ---- inserts, one thread ----
    size_t ni = nins ? std::min(nins, a.nB) : a.nB;
    const char* PH[5] = {"search", "code", "rows", "lists", "graph"};
    std::vector<double> tph[5], tot;
    double nd_search = 0, nd_rescan = 0, mem_sum = 0, own_sum = 0, probes = 0, ev_sum = 0;
    std::vector<Ev> ev;
    std::vector<double> T(a.K + 1);
    std::vector<float> blk(dl);
    std::vector<std::pair<int32_t, float>> mem;
    std::vector<std::pair<double, int32_t>> own;
    double ex_n = 0, ex_true = 0, ex_found = 0, ex_r[3] = {0, 0, 0}, nlowb = 0;
    std::vector<float> exd;
    for (size_t i = 0; i < ni; i++) {
        int32_t p = a.B[i];
        const float* q = a.X.data() + size_t(p) * d;
        size_t etrue = 0;
        if (exact_every && i % exact_every == 0) {  // untimed brute force on the state before the insert: true members, true 257-NN
            exd.clear();
            for (auto x : a.A) if (a.pres[x]) { float dd = a.df(q, a.X.data() + size_t(x) * d, a.dfp); exd.push_back(dd); etrue += double(dd) <= a.r256[x] * a.r256[x]; }
            for (size_t t = 0; t < i; t++) { int32_t x = a.B[t]; float dd = a.df(q, a.X.data() + size_t(x) * d, a.dfp); exd.push_back(dd); etrue += double(dd) <= a.r256[x] * a.r256[x]; }
            std::nth_element(exd.begin(), exd.begin() + a.K, exd.end());
            std::sort(exd.begin(), exd.begin() + a.K + 1);
        }
        auto c0 = Clock::now();
        size_t nd0 = a.ndc;
        a.collect(q, ev, E, Lseeds, W, pat);
        nd_search += double(a.ndc - nd0); ev_sum += double(ev.size());
        auto c1 = Clock::now();
        size_t m = std::min(ev.size(), a.K + 1);
        std::partial_sort(ev.begin(), ev.begin() + m, ev.end(), [](const Ev& u, const Ev& v) { return u.d2 < v.d2; });
        for (size_t k = 0; k <= a.K; k++) T[k] = std::sqrt(double(ev[std::min(k, m - 1)].d2));
        a.encode_new(size_t(p), T.data());
        a.ep[p] = uint32_t(i + 1); a.enc[p] = uint32_t(i); a.cur_ep = uint32_t(i + 1);
        if (lowb) { a.lowb[p].resize(a.KMIN - 1); for (size_t k = 0; k + 1 < a.KMIN; k++) a.lowb[p][k] = float(std::max(T[k], a.fl)); }
        a.cache(size_t(p));
        a.lift(a.r100[p], blk.data() + d);
        auto c2 = Clock::now();
        mem.clear();
        for (auto& e : ev)
            if (double(e.d2) <= a.r256[e.x] * a.r256[e.x]) mem.push_back({e.x, e.d2});
        for (auto& [x, dd] : mem) {
            float e = float(std::max(std::sqrt(double(dd)), a.fl));
            if (lowb && a.lowb[x].empty() && double(e) < a.served(size_t(x), int(a.KMIN))) { a.low_bounds(size_t(x), ev, std::min<size_t>(64, m)); nlowb++; }
            auto& b = a.buf[x];
            b.insert(std::upper_bound(b.begin(), b.end(), e), e);
            a.cache(size_t(x));
        }
        mem_sum += double(mem.size());
        if (exact_every && i % exact_every == 0) {
            ex_n++; ex_true += double(etrue); ex_found += double(mem.size());
            const size_t kk[3] = {9, 99, 255};
            for (int t = 0; t < 3; t++) ex_r[t] += T[kk[t]] / std::sqrt(double(exd[kk[t]]));
        }
        auto c3 = Clock::now();
        own.clear();
        for (auto& [x, dd] : mem)
            if (double(dd) <= a.r100[x] * a.r100[x]) own.push_back({double(dd) - a.r100[x] * a.r100[x], x});
        std::sort(own.begin(), own.end());
        a.lcnt[p] = int32_t(std::min(own.size(), W));
        for (size_t j = 0; j < size_t(a.lcnt[p]); j++) { a.Lst[size_t(p) * W + j] = own[j].second; a.lkeys[size_t(p) * W + j] = own[j].first; }
        own_sum += double(a.lcnt[p]);
        nd0 = a.ndc;
        double rp2 = a.r100[p] * a.r100[p];
        for (size_t t = 0; t < std::min(a.KPD, ev.size()); t++) {
            int32_t y = ev[t].x;
            if (rescan) {
                const float* xy = a.X.data() + size_t(y) * d;
                for (int32_t j = 0; j < a.lcnt[y]; j++) {
                    int32_t x = a.Lst[size_t(y) * W + j];
                    a.lkeys[size_t(y) * W + j] = double(a.d2(xy, x)) - a.r100[x] * a.r100[x];
                }
            }
            probes += double(a.list_insert(y, p, double(ev[t].d2) - rp2));
        }
        nd_rescan += double(a.ndc - nd0);
        auto c4 = Clock::now();
        std::copy(q, q + d, blk.begin());
        a.G->addPoint(blk.data(), labeltype(p));
        size_t t_ = a.G->cur_element_count - 1;
        a.labof[t_] = p; a.intof[p] = int32_t(t_);
        a.pres[p] = 1;
        auto c5 = Clock::now();
        Clock::time_point cs[6] = {c0, c1, c2, c3, c4, c5};
        for (int f = 0; f < 5; f++) tph[f].push_back(1e3 * sec(cs[f], cs[f + 1]));
        tot.push_back(1e3 * sec(c0, c5));
        if ((i + 1) % 10000 == 0 || i + 1 == ni)
            std::cout << "inserted " << i + 1 << " / " << ni << ": " << std::setprecision(3) << std::accumulate(tot.begin(), tot.end(), 0.0) / double(tot.size())
                      << " ms/insert mean, self-query ndc " << std::setprecision(0) << nd_search / double(i + 1) << ", members "
                      << std::setprecision(1) << mem_sum / double(i + 1) << std::endl;
    }
    double nI = double(ni);
    js << std::setprecision(6) << ", \"inserted\": " << ni << ", \"ms_mean\": " << std::accumulate(tot.begin(), tot.end(), 0.0) / nI
       << ", \"ms_p50\": " << pct(tot, 0.5) << ", \"ms_p95\": " << pct(tot, 0.95) << ", \"ms_p99\": " << pct(tot, 0.99) << ", \"phase_ms\": {";
    for (int f = 0; f < 5; f++) js << (f ? ", " : "") << "\"" << PH[f] << "\": " << std::accumulate(tph[f].begin(), tph[f].end(), 0.0) / nI;
    size_t bent = 0, brows = 0, bmax = 0;
    for (auto& b : a.buf) { bent += b.size(); brows += !b.empty(); bmax = std::max(bmax, b.size()); }
    js << "}, \"sq_ndc\": " << nd_search / nI << ", \"evaluated\": " << ev_sum / nI << ", \"members\": " << mem_sum / nI << ", \"own_list\": " << own_sum / nI
       << ", \"rescan_ndc\": " << nd_rescan / nI << ", \"list_probes\": " << probes / nI << ", \"buf_entries\": " << bent << ", \"buf_rows\": " << brows
       << ", \"buf_max\": " << bmax << ", \"lowb\": " << lowb << ", \"lowb_rows_per_insert\": " << nlowb / nI << ", \"lowk\": " << int(lk);
    if (ex_n) {
        js << ", \"exact_checked\": " << ex_n << ", \"members_recall\": " << ex_found / ex_true << ", \"knn_r10\": " << ex_r[0] / ex_n
           << ", \"knn_r100\": " << ex_r[1] / ex_n << ", \"knn_r256\": " << ex_r[2] / ex_n;
        std::cout << "exact check on " << ex_n << " inserts: members recall " << std::setprecision(4) << ex_found / ex_true << ", r_10 / r_100 / r_256 ratio "
                  << ex_r[0] / ex_n << " / " << ex_r[1] / ex_n << " / " << ex_r[2] / ex_n << std::endl;
    }
    std::cout << "inserts: " << std::setprecision(3) << std::accumulate(tot.begin(), tot.end(), 0.0) / nI << " ms mean, p95 " << pct(tot, 0.95) << "; phases";
    for (int f = 0; f < 5; f++) std::cout << " " << PH[f] << " " << std::accumulate(tph[f].begin(), tph[f].end(), 0.0) / nI;
    std::cout << "; buffers: " << bent << " entries in " << brows << " rows, max " << bmax << std::endl;
    {  // merge check: served (binary search) against the linear min_j max(V(k - j), b_j) on buffered rows, k = 1..K
        size_t nb = 0, bad = 0;
        for (size_t x = 0; x < a.n && nb < 20000; x++) {
            if (a.buf[x].empty()) continue;
            nb++;
            for (int k = 1; k <= int(a.K); k++) {
                const auto& b = a.buf[x]; double best = std::exp(a.lserved(x, k));
                for (size_t j = 1; j <= std::min(b.size(), size_t(k)); j++)
                    best = std::min(best, std::max(k - int(j) >= 1 ? std::exp(a.lserved(x, k - int(j))) : 0.0, double(b[j - 1])));
                bad += a.served(x, k) != best;
            }
        }
        std::cout << "merge check: " << nb << " buffered rows x k = 1.." << a.K << ", " << bad << " mismatches" << std::endl;
    }
    if (lowb || lk) {  // untimed: served r_1..r_10 of rows with bounds (--lowk: with a buffer) against the brute-force truth of the present set
        std::vector<int32_t> rs;
        for (size_t x = 0; x < a.n && rs.size() < 1000; x += 97) if (lk ? !a.buf[x].empty() : !a.lowb[x].empty()) rs.push_back(int32_t(x));
        std::vector<double> rat(10, 0.0), rat0(10, 0.0), v0a(10 * rs.size());
        {  // served without the bound or the stored radii (keep: r_8)
            std::vector<uint16_t> lw; std::swap(lw, a.low);
            for (size_t i = 0; i < rs.size(); i++) {
                size_t x = size_t(rs[i]);
                std::vector<float> lb; std::swap(lb, a.lowb[x]);
                for (int k = 1; k <= 10; k++) v0a[10 * i + size_t(k - 1)] = a.served(x, k);
                std::swap(lb, a.lowb[x]);
            }
            std::swap(lw, a.low);
        }
        size_t unsafe = 0, unsafe0 = 0;
#pragma omp parallel for num_threads(threads) reduction(+ : unsafe, unsafe0)
        for (size_t i = 0; i < rs.size(); i++) {
            size_t x = size_t(rs[i]);
            std::vector<float> dx;
            for (size_t y = 0; y < a.n; y++) if (a.pres[y] && y != x) dx.push_back(a.df(a.X.data() + x * d, a.X.data() + y * d, a.dfp));
            std::partial_sort(dx.begin(), dx.begin() + 10, dx.end());
            const double* v0 = v0a.data() + 10 * i;
            for (int k = 1; k <= 10; k++) {
                double t = std::max(std::sqrt(double(dx[k - 1])), a.fl), v = a.served(x, k);
                if (lk && dx[k - 1] == 0 && v == 0) v = t;  // --lowk serves a duplicate's radius 0 as 0, not as the floor: exact
                unsafe += v < t * (1 - 1e-6); unsafe0 += v0[k - 1] < t * (1 - 1e-6);
#pragma omp critical
                {
                    rat[k - 1] += v / t; rat0[k - 1] += v0[k - 1] / t;
                    if (v < t * (1 - 1e-6)) {
                        std::cout << "  unsafe x " << x << " k " << k << " ep " << a.ep[x] << " enc " << a.enc[x] << " served " << v << " keep " << v0[k - 1]
                                  << " true " << t << " buf " << a.buf[x].size() << " | lowb";
                        for (auto e : a.lowb[x]) std::cout << " " << e;
                        std::cout << " | true";
                        for (int j = 0; j < 10; j++) std::cout << " " << std::sqrt(double(dx[j]));
                        std::cout << " | buf";
                        for (size_t j = 0; j < std::min<size_t>(10, a.buf[x].size()); j++) std::cout << " " << a.buf[x][j];
                        std::cout << std::endl;
                    }
                }
            }
        }
        std::cout << "low-rank check on " << rs.size() << (lk ? " rows with a buffer (stored radii)" : " rows with bounds") << ": unsafe " << unsafe << " (keep " << unsafe0
                  << "); served / true r_k, k = 1..10, " << (lk ? "stored" : "bound") << " | keep:";
        for (int k = 0; k < 10; k++) std::cout << " " << std::setprecision(3) << rat[k] / double(rs.size()) << "|" << rat0[k] / double(rs.size());
        std::cout << std::endl;
    }

    std::vector<int> eks;
    {
        std::stringstream ss(eks_s);
        for (std::string t; std::getline(ss, t, ',');) eks.push_back(std::stoi(t));
    }
    std::string pre = dir + "/state_ins" + tag_s;
    if (dump) { a.dump(pre, eks); std::cout << "state -> " << pre << std::endl; }
    if (compact) {
        std::vector<int32_t> rows;
        for (size_t x = 0; x < n; x++)
            if (!a.buf[x].empty()) rows.push_back(int32_t(x));
        size_t n1 = std::min<size_t>(rows.size(), 20000);  // one thread on a prefix, then the rest on all threads
        auto k0 = Clock::now();
        for (size_t i = 0; i < n1; i++) a.compact(size_t(rows[i]));
        double s1 = sec(k0, Clock::now());
        k0 = Clock::now();
#pragma omp parallel for schedule(dynamic, 256) num_threads(threads)
        for (long long i = (long long)n1; i < (long long)rows.size(); i++) a.compact(size_t(rows[i]));
        double sp = sec(k0, Clock::now());
        for (auto x : rows) a.cache(size_t(x));
        double us1 = n1 ? 1e6 * s1 / double(n1) : 0;
        std::cout << "compaction: " << rows.size() << " rows, " << std::setprecision(1) << us1 << " us/row on one thread ("
                  << us1 * double(rows.size()) / nI / 1e3 << " ms per insert amortised), the rest in " << std::setprecision(1) << sp << "s on "
                  << threads << " threads" << std::endl;
        js << ", \"compact_rows\": " << rows.size() << ", \"compact_us_row_1t\": " << us1 << ", \"compact_ms_per_insert_1t\": " << us1 * double(rows.size()) / nI / 1e3
           << ", \"compact_par_s\": " << sp;
        if (dump) { a.dump(dir + "/state_cmp" + tag_s, eks); std::cout << "state -> " << dir << "/state_cmp" << tag_s << std::endl; }
    }
    if (!xdir.empty()) {
        if (!compact || ni != a.nB) throw std::runtime_error("export needs every insert and the compaction");
        std::filesystem::create_directories(xdir);
        const std::string c = xdir + "/code_c2m48";
        size_t j0 = size_t(std::upper_bound(a.ks.begin(), a.ks.end(), int32_t(a.KH)) - a.ks.begin()) - 1;  // codepack.j0_of(ks, KH, drop)
        int32_t dmn = INT32_MAX, dmx = INT32_MIN, rng = 0;
        for (size_t j = j0 + 1; j < J; j++) {
            int32_t mn = INT32_MAX, mx = INT32_MIN;
            for (size_t x = 0; x < n; x++) { int32_t v = a.I[x * J + j] - a.I[x * J + j - 1]; mn = std::min(mn, v); mx = std::max(mx, v); }
            dmn = std::min(dmn, mn); dmx = std::max(dmx, mx); rng = std::max(rng, mx - mn);
        }
        const char* fm = rng <= 255 ? "P1" : "P2";
        wr(c + "_ks.bin", a.ks); wr(c + "_hi.bin", a.I); wr(c + "_hd.bin", a.gh); wr(c + "_cls.bin", a.cls); wr(c + "_cen.bin", a.cen);
        wr(c + "_eta.bin", std::vector<double>{a.eta}); wr(c + "_bits.bin", std::vector<double>{0.0});
        std::ofstream(c + "_fmt.txt") << "format " << fm << "\nJ " << J << "\nj0 " << j0 << "\nKH " << a.KH << "\nn " << n << "\n";
        std::vector<float> ex(2 * n);
        for (size_t x = 0; x < n; x++) a.lift(a.r100[x], ex.data() + 2 * x);
        wr(xdir + "/extra.bin", ex);
        std::vector<int64_t> off(n + 1, 0);
        std::vector<int32_t> ids;
        for (size_t x = 0; x < n; x++) {
            for (int32_t j = 0; j < a.lcnt[x]; j++) ids.push_back(a.Lst[x * W + j]);
            off[x + 1] = int64_t(ids.size());
        }
        wr(xdir + "/pdc100.off", off); wr(xdir + "/pdc100.i32", ids);
        if (lk) wr(xdir + "/lowk_c2m48.bin", a.low);  // arc_search --lowk
        a.G->saveIndex(xdir + "/graph.hnsw");
        std::cout << "export -> " << xdir << ": tail " << fm << " (j0 " << j0 << ", knot deltas " << dmn << ".." << dmx << ", widest range " << rng
                  << "), lists " << ids.size() << " entries" << std::endl;
        js << ", \"export\": \"" << xdir << "\", \"export_fmt\": \"" << fm << "\", \"export_delta_range\": " << rng;
    }
    js << "}\n";
    std::ofstream(out_path) << js.str();
    std::cout << "-> " << out_path << std::endl;
}
