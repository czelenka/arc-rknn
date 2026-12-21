// Deletions in the arc index (Python prototype: rankdomain/del_proto.py). Decode, Viterbi, head, lift and the
// self-query are copied from arc_insert.cpp. Start state from rankdomain/del_export.py: the full set with the code to k = KX = 500 (c2m48k500,
// 52 knots, head to 64), served to k <= K = 256, so that a row has a slack of KX - K ranks; lists pdc100_W64 of the full set (--pdc);
// the graph over [x, e(x)] built here on --threads threads (M, efC, seed 1; --graph_cache). The points of B (the split of the insert
// experiment) are deleted in order on one thread, each in four timed phases:
//   search  self-query of p at depth KQ = --kq (default K + 128): plain beam E, lists of the L closest of the beam, best-first
//           continuation in lifted distance with patience pat (arc_insert's collect). Affected rows: present x with
//           d(x, p) <= served r_KQ(x).
//   rows    per affected row one buffer entry: --buf rank the removed rank (the first rank of the decoded curve with value
//           >= d(x, p), the next free rank when taken; 9 bits), --buf dist the distance (4 B). Served r_k = decoded curve at rank
//           j, j = k + number of buffered ranks <= j (rank) or the least j with j = k + #{buffered e <= v_j} (dist), clamped at KX.
//           Cached r_100, r_K, r_KQ and the lift ee of the row updated.
//   mark    hnswlib markDelete of p (links kept for routing), p out of the answers (present flag) and out of the lists of its
//           2 KPD nearest evaluated points; p's own list and its lift stay (routing).
//   reenc   rows whose buffer exceeds the slack (rank K is served from beyond KX): beam search from the row itself in plain
//           distance (--ef_re, deleted points traversed, not returned), fresh code from its KX + 1 nearest present points (class,
//           head, Viterbi tail with the frozen codec), buffer emptied.
// Not done on a deletion: the lists of rows whose r_100 grew are not extended, links are not repaired.
// After the deletions: state dump (graph, present flags, ee, served radii at k = 10 / 50 / 100 / 256, lists; read by
// rankdomain/del_export.py eval), then the compaction (every buffered row re-encoded from its served curve, no search: the ranks
// above KX - #buffered are extrapolated by the exponent law of the row's class, so the slack is restored by a guess only; timed
// on one thread and on --threads) and a second dump. Self-checks at the start: served radii at k = 100 / K / KQ / KX against
// Python's, Viterbi levels of 4096 build rows against the GPU encoder's.
// --exact_every N: untimed brute force on every N-th deletion (affected rows at depth KQ and at K before the deletion: the recall
// of the self-query) and on every N-th re-encode (r_K and r_KX of the search against the exact ones).
// --export <dir>: after the compaction, the index in arc_search's inputs as arc_insert writes them (code_c2m48_*: the 52-knot code, extra.bin,
// pdc100.{off,i32}, graph.hnsw for arc_search --graph_from). arc_search knows no deleted flag: the code row of a deleted point is
// its last row lowered by ceil(40 / u) lattice steps (radius times e^-40: never a member, knot deltas and head increments
// unchanged), so the deleted points stay in the blocks and in the graph as routing nodes and leave the answers.
// --lowk <file> (k below 8): the stored first radii r_1..r_7 of rankdomain/lowk.py for the full set
// (n x 7 uint16, offset of the lattice ceiling of r_k below the head's g_8, 65535 for radius 0; rankdomain/del_export.py lowk). The decoded
// curve then has the stored radii at k < 8 in place of r_8, so the removed rank is found below 8 as well and the shift crosses the boundary
// (a row that lost its 3rd neighbour serves r_4 at k = 3 and r_8 of the code at k = 7). The buffer entry takes the unfloored distance (a
// removed duplicate takes rank 1, whose radius is 0). At k >= 8 the served rank is the same as without the option (the k-th rank not in the
// buffer does not depend on where below 8 an entry sits), so the code, the re-encodes and the compaction are unchanged there. A re-encode
// takes r_1..r_7 from its search (as arc_insert's code phase); the compaction writes the shifted r_1..r_7 against the new g_8 (a stored
// radius or head value keeps its lattice level, a tail value is rounded up as lowk.py does). The dumps write <state>_lowk_c2m48.bin, --export
// writes lowk_c2m48.bin (arc_search --lowk; a deleted point's offsets stay and are read against its lowered g_8, so it leaves the answers at
// k < 8 as well). --exact_every adds: rows holding p within their served r_7 found by the self-query; re-encodes whose r_1..r_7 equal the
// exact ones; after the deletions and after the compaction, served r_1..r_10 of every 997th present row against the brute-force truth.
// Needs --buf rank. Without --lowk nothing changes. --eks: the k of the served radii in the dumps (default 10,50,100,256).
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
double mean(const std::vector<double>& s) { return s.empty() ? 0 : std::accumulate(s.begin(), s.end(), 0.0) / double(s.size()); }

struct Ev { int32_t x; float d2; };
using HQ = std::priority_queue<std::pair<double, int32_t>, std::vector<std::pair<double, int32_t>>, std::greater<>>;  // min-heap

struct Arc {
    static constexpr size_t KL = 256;  // ranks of the LID estimate that picks the class (codepack.py: the K = 256 table)
    size_t n, d, J, Q, KMIN, KH, KX, K, KQ, KPD, W;
    double eta, lam, fl, R, th_max;
    int bufmode = 0;  // 0: removed ranks, 1: removed distances
    std::vector<float> X;
    std::vector<int32_t> I, gh, ks, Lst, lcnt;
    std::vector<uint8_t> cls, pres;
    std::vector<double> cen, w, Fs, r100, ee, rk2, rq2;  // rk2 / rq2: squared served radius at K / KQ, -1 for a deleted point
    std::vector<int64_t> boff;
    std::vector<std::vector<double>> btab;
    std::vector<std::vector<uint16_t>> gone;  // per row: removed ranks (1-based, ascending)
    std::vector<std::vector<float>> bufd;     // per row: removed distances (ascending)
    std::vector<uint16_t> low;                // --lowk: n x 7 stored offsets of r_1..r_7 below g_8 (rankdomain/lowk.py); empty without the option
    std::unique_ptr<hnswlib::L2Space> xs, ls;
    std::unique_ptr<hnswlib::HierarchicalNSW<float>> G;
    std::vector<int32_t> labof, intof;
    hnswlib::DISTFUNC<float> df;
    void* dfp;
    size_t ndc = 0;
    std::vector<uint32_t> tag;
    uint32_t tg = 0;

    float d2(const float* q, size_t x) { ndc++; return df(q, X.data() + x * d, dfp); }

    // ---- decode (arc_insert.cpp) ----
    double ltail(size_t x, int k, double mq, double u) const {  // log of the decoded tail at k (codec.interp, mode vol)
        size_t j = size_t(std::lower_bound(ks.begin(), ks.end(), k) - ks.begin());
        const int32_t* h = I.data() + x * J;
        if (ks[j] == k) return h[j] * u;
        double a = h[j - 1] * u, b = h[j] * u, s = double(k - ks[j - 1]) / double(ks[j] - ks[j - 1]);
        return a + std::log((1 - s) + s * std::exp(mq * (b - a))) / mq;
    }
    double lserved(size_t x, int k) const {  // log of the decoded curve at rank k = 1..KX, cumulative maximum included; k < 8: r_8 (--lowk: stored r_k)
        double mq = cen[cls[x]], u = eta / mq;
        const int32_t* g = gh.data() + x * (KH - 7);
        if (k < int(KMIN) && !low.empty()) {  // lowk.py decode; radius 0 as log -inf
            const uint16_t o = low[x * 7 + size_t(k - 1)];
            return o == 65535 ? -INFINITY : double(g[0] - int32_t(o)) * u;
        }
        if (k <= int(KH)) return g[std::max(k, int(KMIN)) - 8] * u;       // head non-decreasing
        double v = std::max(g[KH - 8] * u, ltail(x, int(KH) + 1, mq, u));  // a segment is monotone: its maximum sits at an end
        const int32_t* h = I.data() + x * J;
        for (size_t j = 0; j < J && ks[j] <= k; j++)
            if (ks[j] > int(KH)) v = std::max(v, h[j] * u);
        return std::max(v, ltail(x, k, mq, u));
    }
    int shift(size_t x, int k) const {  // rank of the decoded curve that serves rank k; KX + 1: beyond the code's range
        if (!bufmode) {
            int j = k;
            for (uint16_t g : gone[x]) {
                if (int(g) > j) break;
                j++;
            }
            return std::min(j, int(KX) + 1);
        }
        const auto& b = bufd[x];
        for (int j = k; !b.empty();) {  // least j with j = k + #{e <= v_j} (del_proto.fix)
            if (j > int(KX)) return int(KX) + 1;
            double v = std::exp(lserved(x, j));
            int jn = k + int(std::upper_bound(b.begin(), b.end(), v, [](double a, float e) { return a < double(e); }) - b.begin());
            if (jn == j) return j;
            j = jn;
        }
        return k;
    }
    double served(size_t x, int k) const { return std::exp(lserved(x, std::min(shift(x, k), int(KX)))); }
    bool over(size_t x) const { return shift(x, int(K)) > int(KX); }  // rank K is no longer inside the code: beyond the slack
    void cache(size_t x) {
        r100[x] = served(x, int(KPD));
        double a = served(x, int(K)), b = served(x, int(KQ));
        rk2[x] = a * a; rq2[x] = b * b; ee[x] = R * R - r100[x] * r100[x];
    }
    size_t entries(size_t x) const { return bufmode ? bufd[x].size() : gone[x].size(); }
    bool add(size_t x, float dd2) {  // buffer entry of row x for a removed neighbour at squared distance dd2; false: no free rank
        double e = std::sqrt(double(dd2));
        if (low.empty()) e = std::max(e, fl);  // --lowk: unfloored, a removed duplicate (distance 0) takes rank 1 (stored radius 0)
        if (bufmode) {
            auto& b = bufd[x];
            b.insert(std::upper_bound(b.begin(), b.end(), float(e)), float(e));
            return true;
        }
        double le = std::log(e);
        int lo = 1, hi = int(KX) + 1;  // first rank whose decoded value is >= e
        while (lo < hi) {
            int mid = (lo + hi) / 2;
            if (lserved(x, mid) >= le) hi = mid; else lo = mid + 1;
        }
        auto& g = gone[x];
        auto it = std::lower_bound(g.begin(), g.end(), uint16_t(lo));
        while (it != g.end() && int(*it) == lo) { ++it; lo++; }
        if (lo > int(KX)) return false;
        g.insert(it, uint16_t(lo));
        return true;
    }
    void clear(size_t x) { std::vector<uint16_t>().swap(gone[x]); std::vector<float>().swap(bufd[x]); }

    // ---- encode (arc_insert.cpp; the code's range is KX) ----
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
        thread_local std::vector<double> cost, nc, a, b, E, G;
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
            b.resize(2 * Q - 1); a.resize(Q * Q);
            std::fill(a.begin(), a.end(), 0.0);
            for (int dd = -(Qi - 1); dd < Qi; dd++) E[dd + Qi - 1] = std::exp(eta * double(D0 + dd));
            for (int t = 0; t < S; t++) {
                int k = k0 + 1 + t;
                double s = double(k - k0) / double(S), wk = w[k - ks[0]];
                double a0 = std::exp(eta * double(base[j - 1]) - mq * L[k - 1]);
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
    void head(size_t x, const double* V, double u) {  // codepack.head_encode on the radii V (k = 1..)
        int32_t* g = gh.data() + x * (KH - 7);
        int64_t prev = 0;
        for (size_t k = KMIN; k <= KH; k++) {
            int64_t gk = int64_t(std::ceil(std::log(V[k - 1]) / u - 1e-9));
            prev = k == KMIN ? gk : prev + std::min<int64_t>(gk - prev, 255);
            g[k - 8] = int32_t(prev);
        }
    }
    uint16_t low_off(double r, int64_t g8, double u) const {  // lowk.py encode of one radius against g_8 on the lattice u (arc_insert.cpp)
        if (r == 0) return 65535;
        int64_t off = std::clamp<int64_t>(g8 - int64_t(std::ceil(std::log(std::max(r, fl)) / u)), 0, 65534);
        if (off > 0 && std::exp(double(g8 - off) * u) < r) off--;  // rounding of log and exp: one lattice step up
        return uint16_t(off);
    }
    void encode_new(size_t p, const double* T) {  // T: KX + 1 radii, ascending
        std::vector<double> Tn(KX + 1), L(KX);
        for (size_t k = 0; k <= KX; k++) Tn[k] = std::max(T[k], fl);
        double s = 0;
        for (size_t k = 0; k + 1 < KL; k++) s += std::log(Tn[KL - 1] / Tn[k]);
        double m = std::min(std::max(1.0 / (s / double(KL - 1)), 2.0), 100.0);
        size_t c = 0;
        for (size_t i = 1; i < cen.size(); i++)
            if (std::fabs(std::log(m) - std::log(cen[i])) < std::fabs(std::log(m) - std::log(cen[c]))) c = i;
        cls[p] = uint8_t(c);
        double mq = cen[c], u = eta / mq;
        head(p, Tn.data(), u);
        if (!low.empty())  // --lowk: r_1..r_7 of the search, unfloored as lowk.py takes them (0: a duplicate)
            for (size_t k = 0; k + 1 < KMIN; k++) low[p * 7 + k] = low_off(T[k], gh[p * (KH - 7)], u);
        for (size_t k = 0; k < KX; k++) L[k] = 0.5 * (std::log(Tn[k]) + std::log(Tn[k + 1]));
        viterbi(L.data(), mq, I.data() + p * J);
    }
    void compact(size_t x) {  // buffer folded into the code without a search (class kept); ranks beyond the served range by the exponent law
        std::vector<double> S(KX), Lt(KX);
        size_t last = 0;
        for (size_t k = 1; k <= KX; k++) {
            int j = shift(x, int(k));
            if (j > int(KX)) break;
            S[k - 1] = std::exp(lserved(x, j));
            last = k;
        }
        double mq = cen[cls[x]], u = eta / mq;
        for (size_t k = last + 1; k <= KX; k++) S[k - 1] = S[last - 1] * std::pow(double(k) / double(last), 1.0 / mq);
        int64_t lv[7];  // --lowk: lattice level of the served r_1..r_7 before the new head (INT64_MIN: radius 0; INT64_MAX: a tail value, S used)
        if (!low.empty()) {
            const int32_t* g = gh.data() + x * (KH - 7);
            for (int k = 1; k < int(KMIN); k++) {
                int j = shift(x, k);
                if (j < int(KMIN)) { uint16_t o = low[x * 7 + size_t(j - 1)]; lv[k - 1] = o == 65535 ? INT64_MIN : int64_t(g[0]) - int64_t(o); }
                else lv[k - 1] = j <= int(KH) ? int64_t(g[j - 8]) : INT64_MAX;
            }
        }
        head(x, S.data(), u);
        if (!low.empty()) {  // against the new g_8: a lattice level kept, a tail value rounded up
            const int64_t g8 = gh[x * (KH - 7)];
            for (size_t k = 0; k + 1 < KMIN; k++)
                low[x * 7 + k] = lv[k] == INT64_MIN ? uint16_t(65535) : lv[k] == INT64_MAX ? low_off(S[k], g8, u) : uint16_t(std::clamp<int64_t>(g8 - lv[k], 0, 65534));
        }
        for (size_t k = 0; k < KX; k++) Lt[k] = k < KH ? 0.5 * (std::log(S[k]) + std::log(S[k + 1])) : std::log(S[k]);  // as arc_insert's compact
        viterbi(Lt.data(), mq, I.data() + x * J);
        clear(x);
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
    void collect(const float* q, std::vector<Ev>& ev, size_t E, size_t L, size_t P, int pat) {  // arc_insert's collect, the radius at KQ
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
                if (dd <= rq2[y]) nw = true;
            };
            links(c, vis);
            for (int32_t j = 0; j < std::min<int32_t>(int32_t(P), lcnt[c]); j++) vis(Lst[size_t(c) * W + j]);
            since = nw ? 0 : since + 1;
        }
    }
    void knn_row(int32_t x, size_t ef, std::vector<float>& out) {  // squared distances of the present points nearest to x, ascending (at most ef)
        const float* q = X.data() + size_t(x) * d;
        tg++;
        tag[x] = tg;
        HQ cand;
        std::priority_queue<float> top;
        cand.push({0.0, x});
        while (!cand.empty()) {
            auto [sc, c] = cand.top();
            if (top.size() >= ef && sc > double(top.top())) break;
            cand.pop();
            links(c, [&](int32_t y) {
                if (tag[y] == tg) return;
                tag[y] = tg;
                float dd = d2(q, y);
                if (top.size() < ef || dd < top.top()) {
                    cand.push({dd, y});  // deleted points route
                    if (pres[y]) { top.push(dd); if (top.size() > ef) top.pop(); }
                }
            });
        }
        out.resize(top.size());
        for (size_t i = top.size(); i-- > 0;) { out[i] = top.top(); top.pop(); }
    }
    void reencode(size_t x, size_t ef, std::vector<float>& kd, std::vector<double>& T) {
        knn_row(int32_t(x), ef, kd);
        for (size_t k = 0; k <= KX; k++) T[k] = std::sqrt(double(kd[std::min(k, kd.size() - 1)]));
        encode_new(x, T.data());
        clear(x);
        cache(x);
    }
    bool list_remove(int32_t y, int32_t p) {
        int32_t* ly = Lst.data() + size_t(y) * W;
        int32_t c = lcnt[y];
        for (int32_t j = 0; j < c; j++)
            if (ly[j] == p) {
                for (int32_t t = j; t + 1 < c; t++) ly[t] = ly[t + 1];
                lcnt[y] = c - 1;
                return true;
            }
        return false;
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
    // --lowk with --exact_every: served r_1..r_10 of the rows xs against the brute force over the present points (untimed)
    void lowcheck(const std::vector<int32_t>& xs, int threads, std::ostringstream& js, const char* nm) {
        std::vector<double> rat(10, 0.0);
        std::vector<size_t> uns(10, 0);
        size_t lowbuf = 0;
        for (int32_t x : xs) lowbuf += !gone[size_t(x)].empty() && gone[size_t(x)].front() < KMIN;
#pragma omp parallel for schedule(dynamic, 8) num_threads(threads)
        for (size_t i = 0; i < xs.size(); i++) {
            size_t x = size_t(xs[i]);
            std::vector<float> dx;
            dx.reserve(n);
            for (size_t y = 0; y < n; y++) if (pres[y] && y != x) dx.push_back(df(X.data() + x * d, X.data() + y * d, dfp));
            std::partial_sort(dx.begin(), dx.begin() + 10, dx.end());
            double r[10];
            size_t u[10];
            for (int k = 1; k <= 10; k++) {
                double t = std::max(std::sqrt(double(dx[k - 1])), fl), v = served(x, k);
                if (dx[k - 1] == 0 && v == 0) v = t;  // a duplicate's radius 0 served as 0: exact
                r[k - 1] = v / t; u[k - 1] = v < t * (1 - 1e-6);
            }
#pragma omp critical
            for (int k = 0; k < 10; k++) { rat[k] += r[k]; uns[k] += u[k]; }
        }
        std::cout << "low-rank check " << nm << " on " << xs.size() << " present rows (" << lowbuf << " with a buffered rank below 8): served / true r_k, k = 1..10:";
        for (int k = 0; k < 10; k++) std::cout << " " << std::setprecision(4) << rat[k] / double(xs.size());
        std::cout << "; unsafe (served below true):";
        for (int k = 0; k < 10; k++) std::cout << " " << uns[k];
        std::cout << std::endl;
        js << ", \"lowchk_" << nm << "\": {\"rows\": " << xs.size() << ", \"rows_low_buffer\": " << lowbuf << ", \"ratio\": [";
        for (int k = 0; k < 10; k++) js << (k ? ", " : "") << rat[k] / double(xs.size());
        js << "], \"unsafe\": [";
        for (int k = 0; k < 10; k++) js << (k ? ", " : "") << uns[k];
        js << "]}";
    }
};

int main(int argc, char* argv[]) {
    std::string dir, base_path, pdc, split, out_path, tag_s, gcache, xdir, buf_s, lowk_path, eks_s;
    size_t ndel, E, Lseeds, nchk_max, exact_every, kq, ef_re;
    int pat, threads, compact, dump;
    po::options_description desc("Arc-lift RkNN index under single deletions");
    desc.add_options()("help,h", "Show help")
        ("dir", po::value<std::string>(&dir)->required(), "export directory of rankdomain/del_export.py (data/cache/del/<set>)")
        ("base", po::value<std::string>(&base_path)->required(), "base vectors of the full set (.fbin)")
        ("pdc", po::value<std::string>(&pdc)->required(), "lists of the full set, CSR prefix (<pdc>.off int64 n+1, <pdc>.i32), k_pd and W of params.txt")
        ("split", po::value<std::string>(&split)->default_value("uni"), "split: <dir>/<split>_A.bin (stay), <split>_B.bin (deleted, in order)")
        ("ndel", po::value<size_t>(&ndel)->default_value(0), "points of B deleted (0: all)")
        ("kq", po::value<size_t>(&kq)->default_value(384), "self-query depth (K + guard)")
        ("E", po::value<size_t>(&E)->default_value(256), "self-query: beam width")
        ("L", po::value<size_t>(&Lseeds)->default_value(3), "self-query: list seeds")
        ("pat", po::value<int>(&pat)->default_value(64), "self-query: continuation patience")
        ("buf", po::value<std::string>(&buf_s)->default_value("rank"), "buffer entry: rank | dist")
        ("ef_re", po::value<size_t>(&ef_re)->default_value(1000), "re-encode: beam width of the search for the row's KX + 1 nearest")
        ("threads", po::value<int>(&threads)->default_value(16), "threads of the graph build and of the parallel compaction")
        ("compact", po::value<int>(&compact)->default_value(1), "compaction after the deletions (every buffered row re-encoded from its served curve)")
        ("dump", po::value<int>(&dump)->default_value(1), "state dumps for del_export.py eval")
        ("nchk", po::value<size_t>(&nchk_max)->default_value(4096), "Viterbi self-check rows (0: off)")
        ("exact_every", po::value<size_t>(&exact_every)->default_value(0), "untimed brute-force check on every N-th deletion and re-encode (0: off)")
        ("tag", po::value<std::string>(&tag_s)->default_value(""), "suffix of the state dumps")
        ("export", po::value<std::string>(&xdir)->default_value(""), "after the compaction: the index in arc_search's input formats into this directory")
        ("graph_cache", po::value<std::string>(&gcache)->default_value(""), "graph of the full set: loaded if the file exists, else built and saved there")
        ("lowk", po::value<std::string>(&lowk_path)->default_value(""), "stored r_1..r_7 of the full set (n x 7 uint16, rankdomain/lowk.py; del_export.py lowk): served, shifted, rewritten and exported")
        ("eks", po::value<std::string>(&eks_s)->default_value("10,50,100,256"), "k of the served radii in the state dumps")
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
    a.n = pi("n"); a.d = pi("d"); a.J = pi("J"); a.Q = pi("Q"); a.KMIN = pi("KMIN"); a.KH = pi("KH"); a.KX = pi("KX"); a.K = pi("K"); a.KQ = kq;
    a.KPD = pi("KPD"); a.W = pi("W");
    a.eta = pf("eta"); a.lam = pf("lam"); a.fl = pf("fl"); a.R = pf("R"); a.th_max = pf("th_max");
    if (buf_s != "rank" && buf_s != "dist") throw std::runtime_error("--buf rank|dist");
    a.bufmode = buf_s == "dist";
    if (a.KQ < a.K || a.KQ > a.KX) throw std::runtime_error("--kq outside [K, KX]");
    const size_t n = a.n, d = a.d, J = a.J, W = a.W, dl = d + 2, KX = a.KX;
    {
        auto Xf = load_fbin(base_path);
        if (Xf.n != n || Xf.d != d) throw std::runtime_error("base size");
        a.X = std::move(Xf.data);
    }
    auto A = rd<int32_t>(dir + "/" + split + "_A.bin", 0), B = rd<int32_t>(dir + "/" + split + "_B.bin", 0);
    if (A.size() + B.size() != n) throw std::runtime_error("split size");
    a.I = rd<int32_t>(dir + "/I.bin", n * J); a.gh = rd<int32_t>(dir + "/gh.bin", n * (a.KH - 7)); a.cls = rd<uint8_t>(dir + "/cls.bin", n);
    a.cen = rd<double>(dir + "/cen.bin", 0); a.ks = rd<int32_t>(dir + "/ks.bin", J); a.w = rd<double>(dir + "/w.bin", size_t(a.ks[J - 1] - a.ks[0] + 1));
    a.Fs = rd<double>(dir + "/Fs.bin", n);
    if (size_t(a.ks[J - 1]) != KX) throw std::runtime_error("last knot != KX");
    a.boff = rd<int64_t>(dir + "/boff.bin", J);
    {
        auto bl = rd<int64_t>(dir + "/blen.bin", J);
        auto bt = rd<double>(dir + "/btab.bin", 0);
        size_t o = 0;
        for (size_t j = 0; j < J; j++) { a.btab.emplace_back(bt.begin() + o, bt.begin() + o + bl[j]); o += bl[j]; }
    }
    {
        auto off = rd<int64_t>(pdc + ".off", n + 1);
        auto ids = rd<int32_t>(pdc + ".i32", size_t(off[n]));
        a.Lst.assign(n * W, -1); a.lcnt.assign(n, 0);
        for (size_t x = 0; x < n; x++) {
            a.lcnt[x] = int32_t(std::min<int64_t>(off[x + 1] - off[x], int64_t(W)));
            std::copy(ids.begin() + off[x], ids.begin() + off[x] + a.lcnt[x], a.Lst.begin() + x * W);
        }
    }
    const bool lk = !lowk_path.empty();
    if (lk) {
        if (a.KMIN != 8 || a.bufmode) throw std::runtime_error("--lowk needs KMIN = 8 and --buf rank");
        a.low = rd<uint16_t>(lowk_path, n * 7);
        std::cout << "lowk " << lowk_path << ": 14 B/pt, stored r_1..r_7" << std::endl;
    }
    a.gone.resize(n); a.bufd.resize(n); a.r100.assign(n, 0); a.rk2.assign(n, 0); a.rq2.assign(n, 0); a.ee.assign(n, 0); a.pres.assign(n, 1); a.tag.assign(n, 0);
    a.xs = std::make_unique<hnswlib::L2Space>(d); a.ls = std::make_unique<hnswlib::L2Space>(dl);
    a.df = a.xs->get_dist_func(); a.dfp = a.xs->get_dist_func_param();
    for (size_t x = 0; x < n; x++) a.cache(x);
    std::cout << "arc_delete: n " << n << " split " << split << " |B| " << B.size() << " J " << J << " Q " << a.Q << " KX " << KX << " K " << a.K << " KQ " << a.KQ
              << " buf " << buf_s << std::endl;

    std::ostringstream js;
    js << std::setprecision(6) << "{\"dir\": \"" << dir << "\", \"split\": \"" << split << "\", \"E\": " << E << ", \"L\": " << Lseeds << ", \"pat\": " << pat
       << ", \"kq\": " << kq << ", \"buf\": \"" << buf_s << "\", \"ef_re\": " << ef_re << ", \"K\": " << a.K << ", \"KX\": " << KX;
    if (lk) js << ", \"lowk\": 1";
    {  // self-checks
        auto cr = rd<double>(dir + "/chk_r.bin", 4 * n);
        const int ck[4] = {int(a.KPD), int(a.K), 384, int(KX)};
        double mx = 0;
        for (size_t x = 0; x < n; x++)
            for (int t = 0; t < 4; t++) mx = std::max(mx, std::fabs(a.served(x, ck[t]) / cr[4 * x + t] - 1));
        size_t nchk = std::min(nchk_max, pi("nchk")), same = 0, maxd = 0;
        auto rows = rd<int32_t>(dir + "/chk_rows.bin", pi("nchk"));
        auto L = rd<double>(dir + "/chk_L.bin", pi("nchk") * KX);
        auto Ie = rd<int32_t>(dir + "/chk_I.bin", pi("nchk") * J);
        std::vector<int32_t> o(J);
        auto t0 = Clock::now();
        for (size_t i = 0; i < nchk; i++) {
            a.viterbi(L.data() + i * KX, a.cen[a.cls[rows[i]]], o.data());
            bool eq = true;
            for (size_t j = 0; j < J; j++) { size_t dj = size_t(std::abs(o[j] - Ie[i * J + j])); maxd = std::max(maxd, dj); eq &= dj == 0; }
            same += eq;
        }
        double vus = nchk ? 1e6 * sec(t0, Clock::now()) / double(nchk) : 0;
        std::cout << "selfcheck: served r_100 / r_256 / r_384 / r_500 vs Python max rel diff " << mx << "; Viterbi rows equal " << same << " / " << nchk
                  << ", max level diff " << maxd << ", " << std::fixed << std::setprecision(1) << vus << " us/row" << std::endl;
        js << ", \"chk_served_maxrel\": " << mx << ", \"chk_vit_equal\": " << same << ", \"chk_vit_rows\": " << nchk << ", \"chk_vit_maxdiff\": " << maxd
           << ", \"viterbi_us\": " << vus;
    }

    auto t0 = Clock::now();
    bool loaded = !gcache.empty() && std::filesystem::exists(gcache);
    if (loaded) a.G = std::make_unique<hnswlib::HierarchicalNSW<float>>(a.ls.get(), gcache, false, n);
    else a.G = std::make_unique<hnswlib::HierarchicalNSW<float>>(a.ls.get(), n, pi("M"), pi("efC"), 1);
    if (!loaded) {
        std::vector<float> blk(n * dl);
        for (size_t x = 0; x < n; x++) {
            std::copy(a.X.begin() + x * d, a.X.begin() + (x + 1) * d, blk.begin() + x * dl);
            a.lift(a.r100[x], blk.data() + x * dl + d);
        }
        a.G->addPoint(blk.data(), labeltype(0));
#pragma omp parallel for schedule(dynamic, 1024) num_threads(threads)
        for (long long i = 1; i < (long long)n; i++) a.G->addPoint(blk.data() + i * dl, labeltype(i));
        if (!gcache.empty()) a.G->saveIndex(gcache);
    }
    if (a.G->cur_element_count != n || a.G->getDeletedCount() != 0) throw std::runtime_error("graph size or deleted points in the cache");
    double build_s = sec(t0, Clock::now());
    a.labof.assign(n, -1); a.intof.assign(n, -1);
    for (size_t t = 0; t < n; t++) { a.labof[t] = int32_t(a.G->getExternalLabel(tableint(t))); a.intof[a.labof[t]] = int32_t(t); }
    std::cout << "graph of the full set " << (loaded ? "loaded from " + gcache : "built") << " in " << std::fixed << std::setprecision(0) << build_s << "s" << std::endl;
    js << ", \"build_s\": " << build_s;

    // ---- deletions, one thread ----
    size_t nd = ndel ? std::min(ndel, B.size()) : B.size();
    const char* PH[4] = {"search", "rows", "mark", "reenc"};
    std::vector<double> tph[4], tot, re_ms;
    double nd_search = 0, nd_re = 0, aff_sum = 0, ev_sum = 0, lrem = 0, dropped = 0;
    size_t nre = 0;
    std::vector<uint32_t> recnt(n, 0);
    std::vector<Ev> ev;
    std::vector<std::pair<int32_t, float>> mem;
    std::vector<int32_t> todo;
    std::vector<float> kd, exd;
    std::vector<double> T(KX + 1);
    double ex_n = 0, ex_tq = 0, ex_tk = 0, ex_fq = 0, ex_fk = 0, ex_clean = 0, ex_maxmiss = 0, re_n = 0, re_rk = 0, re_rx = 0, re_short = 0;
    double ex_tl = 0, ex_fl = 0, re_low = 0;  // --lowk: rows holding p within their served r_7 (true / found); re-encodes with r_1..r_7 exact
    auto r7sq = [&](size_t x) { double r = a.served(x, int(a.KMIN) - 1); return r * r; };
    for (size_t i = 0; i < nd; i++) {
        int32_t p = B[i];
        const float* q = a.X.data() + size_t(p) * d;
        bool chk = exact_every && i % exact_every == 0;
        size_t tq = 0, tk = 0, fk = 0, tl = 0, fl = 0;
        if (chk)  // untimed brute force on the state before the deletion: rows within their served radius at KQ / at K (--lowk: at 7)
            for (size_t x = 0; x < n; x++) {
                if (!a.pres[x] || x == size_t(p)) continue;
                double dd = a.df(q, a.X.data() + x * d, a.dfp);
                tq += dd <= a.rq2[x]; tk += dd <= a.rk2[x];
                if (lk && dd <= a.rk2[x]) tl += dd <= r7sq(x);
            }
        auto c0 = Clock::now();
        size_t nd0 = a.ndc;
        a.collect(q, ev, E, Lseeds, W, pat);
        nd_search += double(a.ndc - nd0); ev_sum += double(ev.size());
        auto c1 = Clock::now();
        mem.clear(); todo.clear();
        for (auto& e : ev)
            if (e.x != p && double(e.d2) <= a.rq2[e.x]) mem.push_back({e.x, e.d2});
        if (chk)
            for (auto& [x, dd] : mem) { fk += double(dd) <= a.rk2[x]; if (lk) fl += double(dd) <= r7sq(size_t(x)); }
        for (auto& [x, dd] : mem) {
            if (!a.add(size_t(x), dd)) dropped++;
            a.cache(size_t(x));
            if (a.over(size_t(x))) todo.push_back(x);
        }
        aff_sum += double(mem.size());
        auto c2 = Clock::now();
        a.G->markDelete(labeltype(p));
        a.pres[p] = 0; a.rk2[p] = -1; a.rq2[p] = -1;
        a.clear(size_t(p));
        size_t m = std::min(ev.size(), 2 * a.KPD);
        std::partial_sort(ev.begin(), ev.begin() + m, ev.end(), [](const Ev& u, const Ev& v) { return u.d2 < v.d2; });
        for (size_t t = 0; t < m; t++) lrem += a.list_remove(ev[t].x, p);
        auto c3 = Clock::now();
        for (int32_t x : todo) {
            auto r0 = Clock::now();
            nd0 = a.ndc;
            a.reencode(size_t(x), ef_re, kd, T);
            nd_re += double(a.ndc - nd0);
            re_ms.push_back(1e3 * sec(r0, Clock::now()));
            re_short += kd.size() < KX + 1;
            if (exact_every && nre % exact_every == 0) {  // untimed: the row's exact r_K and r_KX among the present points
                exd.clear();
                for (size_t y = 0; y < n; y++)
                    if (a.pres[y] && y != size_t(x)) exd.push_back(a.df(a.X.data() + size_t(x) * d, a.X.data() + y * d, a.dfp));
                std::nth_element(exd.begin(), exd.begin() + a.K - 1, exd.end());
                float ek = exd[a.K - 1];
                std::nth_element(exd.begin(), exd.begin() + KX - 1, exd.end());
                re_n++; re_rk += T[a.K - 1] / std::sqrt(double(ek)); re_rx += T[KX - 1] / std::sqrt(double(exd[KX - 1]));
                if (lk) {  // the search's r_1..r_7 (the stored radii's input) equal the exact ones
                    std::partial_sort(exd.begin(), exd.begin() + 7, exd.begin() + KX - 1);
                    bool eq = kd.size() >= 7;
                    for (size_t k = 0; eq && k < 7; k++) eq = kd[k] == exd[k];
                    re_low += eq;
                }
            }
            nre++; recnt[x]++;
        }
        auto c4 = Clock::now();
        if (chk) {
            ex_n++; ex_tq += double(tq); ex_tk += double(tk); ex_fq += double(mem.size()); ex_fk += double(fk); ex_tl += double(tl); ex_fl += double(fl);
            ex_clean += mem.size() == tq; ex_maxmiss = std::max(ex_maxmiss, double(tq) - double(mem.size()));
        }
        Clock::time_point cs[5] = {c0, c1, c2, c3, c4};
        for (int f = 0; f < 4; f++) tph[f].push_back(1e3 * sec(cs[f], cs[f + 1]));
        tot.push_back(1e3 * sec(c0, c4));
        if ((i + 1) % 10000 == 0 || i + 1 == nd) {
            std::cout << "deleted " << i + 1 << " / " << nd << ": " << std::setprecision(3) << mean(tot) << " ms/deletion mean, self-query ndc " << std::setprecision(0)
                      << nd_search / double(i + 1) << ", affected rows " << std::setprecision(1) << aff_sum / double(i + 1) << ", re-encodes " << nre;
            if (ex_n) std::cout << ", affected-rows recall " << std::setprecision(4) << ex_fq / ex_tq << " (KQ) " << ex_fk / ex_tk << " (K)";
            std::cout << std::endl;
        }
    }
    double nD = double(nd);
    js << std::setprecision(6) << ", \"deleted\": " << nd << ", \"ms_mean\": " << mean(tot) << ", \"ms_p50\": " << pct(tot, 0.5) << ", \"ms_p95\": " << pct(tot, 0.95)
       << ", \"ms_p99\": " << pct(tot, 0.99) << ", \"phase_ms\": {";
    for (int f = 0; f < 4; f++) js << (f ? ", " : "") << "\"" << PH[f] << "\": " << mean(tph[f]);
    size_t bent = 0, brows = 0, bmax = 0, npres = 0, redist = 0, stale = 0;
    for (size_t x = 0; x < n; x++) {
        size_t c = a.entries(x);
        bent += c; brows += c > 0; bmax = std::max(bmax, c); npres += a.pres[x]; redist += recnt[x] > 0;
        for (int32_t j = 0; j < a.lcnt[x]; j++) stale += !a.pres[a.Lst[x * W + j]];
    }
    double bpp = (a.bufmode ? 32.0 : 9.0) * double(bent) / 8.0 / double(npres);
    js << "}, \"sq_ndc\": " << nd_search / nD << ", \"evaluated\": " << ev_sum / nD << ", \"affected\": " << aff_sum / nD << ", \"no_free_rank\": " << dropped
       << ", \"list_removals\": " << lrem / nD << ", \"stale_list_entries\": " << stale << ", \"present\": " << npres << ", \"buf_entries\": " << bent
       << ", \"buf_rows\": " << brows << ", \"buf_max\": " << bmax << ", \"buf_bits_per_entry\": " << (a.bufmode ? 32 : 9) << ", \"buf_bytes_per_point\": " << bpp
       << ", \"reenc\": " << nre << ", \"reenc_rows\": " << redist << ", \"reenc_ms_row\": " << mean(re_ms) << ", \"reenc_ms_row_p95\": " << pct(re_ms, 0.95)
       << ", \"reenc_ndc\": " << (nre ? nd_re / double(nre) : 0) << ", \"reenc_short\": " << re_short;
    if (ex_n) {
        js << ", \"exact_checked\": " << ex_n << ", \"affected_true_kq\": " << ex_tq / ex_n << ", \"affected_recall_kq\": " << ex_fq / ex_tq
           << ", \"affected_recall_k\": " << ex_fk / ex_tk << ", \"deletions_without_miss\": " << ex_clean / ex_n << ", \"max_missed_rows\": " << ex_maxmiss;
        std::cout << "exact check on " << std::setprecision(0) << ex_n << " deletions: affected rows " << std::setprecision(1) << ex_tq / ex_n << " true at KQ, recall "
                  << std::setprecision(5) << ex_fq / ex_tq << " (KQ), " << ex_fk / ex_tk << " (rows within r_K); deletions without a miss " << std::setprecision(3)
                  << ex_clean / ex_n << ", most rows missed " << std::setprecision(0) << ex_maxmiss << std::endl;
        if (lk) {
            js << ", \"affected_true_low\": " << ex_tl / ex_n << ", \"affected_recall_low\": " << (ex_tl ? ex_fl / ex_tl : 1.0);
            std::cout << "exact check, rows holding p within their served r_7: " << std::setprecision(1) << ex_tl / ex_n << " per deletion, recall " << std::setprecision(5)
                      << (ex_tl ? ex_fl / ex_tl : 1.0) << std::endl;
        }
    }
    if (re_n) {
        js << ", \"reenc_checked\": " << re_n << ", \"reenc_rK_ratio\": " << re_rk / re_n << ", \"reenc_rKX_ratio\": " << re_rx / re_n;
        if (lk) js << ", \"reenc_low_exact\": " << re_low / re_n;
        std::cout << "re-encode check on " << std::setprecision(0) << re_n << " rows: search / exact r_K " << std::setprecision(5) << re_rk / re_n << ", r_KX " << re_rx / re_n;
        if (lk) std::cout << "; r_1..r_7 exact in a share of " << re_low / re_n;
        std::cout << std::endl;
    }
    std::cout << "deletions: " << std::setprecision(3) << mean(tot) << " ms mean, p95 " << pct(tot, 0.95) << "; phases";
    for (int f = 0; f < 4; f++) std::cout << " " << PH[f] << " " << mean(tph[f]);
    std::cout << "; buffers: " << bent << " entries in " << brows << " rows, max " << bmax << ", " << std::setprecision(1) << bpp << " B per present point at "
              << (a.bufmode ? 32 : 9) << " bits; re-encodes " << nre << " (" << redist << " rows, " << std::setprecision(2) << mean(re_ms) << " ms each, "
              << std::setprecision(0) << re_short << " with fewer than KX + 1 found); list entries removed " << std::setprecision(1) << lrem / nD
              << " per deletion, deleted ids left in lists " << stale << "; entries without a free rank " << std::setprecision(0) << dropped << std::endl;

    std::vector<int> eks;
    {
        std::stringstream ss(eks_s);
        for (std::string t; std::getline(ss, t, ',');) eks.push_back(std::stoi(t));
    }
    std::vector<int32_t> lrows;  // --lowk check: every 997th present row
    if (lk && exact_every) {
        for (size_t x = 0; x < n; x += 997) if (a.pres[x]) lrows.push_back(int32_t(x));
        a.lowcheck(lrows, threads, js, "del");
    }
    if (dump) { a.dump(dir + "/state_del_" + split + tag_s, eks); std::cout << "state -> " << dir << "/state_del_" << split << tag_s << std::endl; }
    if (compact) {
        std::vector<int32_t> rows;
        for (size_t x = 0; x < n; x++)
            if (a.entries(x)) rows.push_back(int32_t(x));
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
        std::cout << "compaction: " << rows.size() << " rows, " << std::setprecision(1) << us1 << " us/row on one thread (" << std::setprecision(3)
                  << us1 * double(rows.size()) / nD / 1e3 << " ms per deletion amortised), the rest in " << std::setprecision(1) << sp << "s on " << threads
                  << " threads" << std::endl;
        js << ", \"compact_rows\": " << rows.size() << ", \"compact_us_row_1t\": " << us1 << ", \"compact_ms_per_deletion_1t\": " << us1 * double(rows.size()) / nD / 1e3
           << ", \"compact_par_s\": " << sp;
        if (!lrows.empty()) a.lowcheck(lrows, threads, js, "cmp");
        if (dump) { a.dump(dir + "/state_cmp_" + split + tag_s, eks); std::cout << "state -> " << dir << "/state_cmp_" << split << tag_s << std::endl; }
    }
    if (!xdir.empty()) {
        if (!compact || nd != B.size()) throw std::runtime_error("export needs every deletion and the compaction");
        std::filesystem::create_directories(xdir);
        const std::string c = xdir + "/code_c2m48";  // the 52-knot code under the file name of the c2m48 code (arc_search --filters c2m48)
        std::vector<int32_t> hi = a.I, hd = a.gh;
        for (size_t x = 0; x < n; x++) {  // a deleted point: its row lowered by ceil(40 / u) lattice steps
            if (a.pres[x]) continue;
            int32_t dn = int32_t(std::ceil(40.0 * a.cen[a.cls[x]] / a.eta));
            for (size_t j = 0; j < J; j++) hi[x * J + j] -= dn;
            for (size_t k = 0; k < a.KH - 7; k++) hd[x * (a.KH - 7) + k] -= dn;
        }
        size_t j0 = size_t(std::upper_bound(a.ks.begin(), a.ks.end(), int32_t(a.KH)) - a.ks.begin()) - 1;  // codepack.j0_of(ks, KH, drop)
        int32_t dmn = INT32_MAX, dmx = INT32_MIN, rng = 0;
        for (size_t j = j0 + 1; j < J; j++) {
            int32_t mn = INT32_MAX, mx = INT32_MIN;
            for (size_t x = 0; x < n; x++) { int32_t v = hi[x * J + j] - hi[x * J + j - 1]; mn = std::min(mn, v); mx = std::max(mx, v); }
            dmn = std::min(dmn, mn); dmx = std::max(dmx, mx); rng = std::max(rng, mx - mn);
        }
        const char* fm = rng <= 255 ? "P1" : "P2";
        wr(c + "_ks.bin", a.ks); wr(c + "_hi.bin", hi); wr(c + "_hd.bin", hd); wr(c + "_cls.bin", a.cls); wr(c + "_cen.bin", a.cen);
        wr(c + "_eta.bin", std::vector<double>{a.eta}); wr(c + "_bits.bin", std::vector<double>{0.0});
        std::ofstream(c + "_fmt.txt") << "format " << fm << "\nJ " << J << "\nj0 " << j0 << "\nKH " << a.KH << "\nn " << n << "\n";
        std::vector<float> ex(2 * n);
        for (size_t x = 0; x < n; x++) a.lift(a.r100[x], ex.data() + 2 * x);  // a deleted point keeps the lift of its last r_100
        wr(xdir + "/extra.bin", ex);
        std::vector<int64_t> off(n + 1, 0);
        std::vector<int32_t> ids;
        for (size_t x = 0; x < n; x++) {
            for (int32_t j = 0; j < a.lcnt[x]; j++) ids.push_back(a.Lst[x * W + j]);
            off[x + 1] = int64_t(ids.size());
        }
        wr(xdir + "/pdc100.off", off); wr(xdir + "/pdc100.i32", ids);
        wr(xdir + "/pres.bin", a.pres);
        if (lk) wr(xdir + "/lowk_c2m48.bin", a.low);  // arc_search --lowk; a deleted point's offsets are read against its lowered g_8
        a.G->saveIndex(xdir + "/graph.hnsw");
        std::cout << "export -> " << xdir << ": tail " << fm << " (j0 " << j0 << ", knot deltas " << dmn << ".." << dmx << ", widest range " << rng
                  << "), lists " << ids.size() << " entries" << std::endl;
        js << ", \"export\": \"" << xdir << "\", \"export_fmt\": \"" << fm << "\", \"export_delta_range\": " << rng;
    }
    js << "}\n";
    std::ofstream(out_path) << js.str();
    std::cout << "-> " << out_path << std::endl;
}
