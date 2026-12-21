// Arc-lift RkNN search (not upstream). Same vendored hnswlib,
// compiler and flags as hrnn_search, so the arc and HRNN are compared on one code base. Inputs from
// rankdomain/arc_export.py. One index per run: HNSW (M, efC, seed 1, all threads) over [x, e1, e2], e = the arc's two
// extra coordinates. Query (q, 0, 0), top-m by lifted distance D = d(q,x)^2 + |e(x)|^2, then d^2 = D - |e|^2 against
// the radius: col = exact r_k column, <code> = decoded knot code (codepack.Code). d(q,x) is recomputed only within
// float32 error of the threshold ("rechecked"). Per k, filter and m: the round with the lowest mean of ROUNDS
// single-threaded passes (as lift_same_node.py), then one counting pass (distance computations per query, ndc.h).
// Output: JSON in lift_same_node.py's layout.
// Best-first: --patience adds best-first runs ("<key>:bf", knob = patience instead of m). From the
// greedy descent's entry point, pop the queued node of lowest lifted distance, evaluate its unvisited level-0 neighbours
// (plus its first P power-distance edges, "<key>:bf_pd<P>k<kpd>", lists from rankdomain/pd_lists.py), test every evaluated
// node for membership, stop after <patience> pops in a row without a new member. No ef, the queue is unbounded.
// Seeded lists: ef search in the lifted graph at ef = E (beam as
// searchBaseLayerST) with every evaluated node tested for membership, then the first P entries of the untruncated (CSR,
// capped at W) power-distance list at k_pd of each of the beam's L closest nodes ("<key>:sl_k<kpd>_e<E>_l<L>", knob = P).
// --kkey 1 orders both searches by d^2 - r_k(x)^2 at the asked k (decoded code), not by the k_ref lifted distance (suffix ":kk").
// --kkey 2: plain distance d^2 (suffix ":pl"), the arc graph navigated as HRNN navigates its own. Continuation (as
// rankdomain/sim_search.py "mix"): --slcont P2pPAT[,...] and --slck 0,1 add, after the lists, a best-first search over every node
// evaluated so far in lifted (0) or k-key (1) order, popped nodes expand their level-0 neighbours and the first P2 entries of the
// fixed-width --pd list (kpds[0]), stop after PAT pops in a row without a new member (key suffix "_c<P2>p<PAT><D|kk>"; order 2 = plain d^2, --slck 2 or --slcfg suffix "pl", key suffix "pl", family "... +opl" / "+cpl").
// --slcfg lists configurations explicitly instead of the cross product (--slkey sets the navigation order of all of them).
// Continuation edges can also come from the seeded list itself ("o<P2>p<PAT>": the first P2 entries of the popped
// node's CSR list, no second list; "c" keeps the --pd list); "@pl" / "@D" / "@kk" on a --slcfg entry sets its navigation order.
// --index_cache saves the graph once and loads it in later runs (one graph per data set for every number; the 32-thread build
// is not deterministic: recall moved by up to 0.006 between two builds). --explore_nq N: first an untimed
// counting pass over every configuration on the first N queries, then per k, family and target the --select lowest-ndc cells
// with recall >= target are timed (rounds) and counted on all queries (top 3 by ndc held the time winner in all six earlier
// runs). Logged for the comparability checks (rankdomain/check_timing.py): clock overhead and ns per distance (lifted d+2 vs
// plain d, HRNN's), round means, per-query result hashes (rounds and counting pass must agree), an independent recall,
// distance computations and members per phase of the seeded-list search, per-query records of the timed cells (_pq.bin).
// --graph_from (insertion experiment): instead of a build, the topology of another hnswlib file over
// the d+2 lifted floats (arc_insert.cpp --export, same M, every label present) is copied, internal ids unchanged; the blocks are this
// run's. The cache then holds that graph and later runs load it as any cache; the search path is unchanged.
// --lowk: k below 8. File of rankdomain/lowk.py, n x 7 uint16: offset of the lattice value of r_k below the
// head's g_8 (65535: radius 0). At k < 8 the membership radius is exp((g_8 - offset) eta / m), g_8 and the class from the code row in
// the block, in place of the exact column (filter col) or of the code; at k >= 8 nothing changes.
#include "utils.h"
#include "ndc.h"

#include <cmath>
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <iomanip>
#include <limits>
#include <map>
#include <queue>
#include <random>
#include <set>
#include <array>
#include <tuple>
#include <sstream>
#include <sched.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>

using hnswlib::labeltype;
using hnswlib::tableint;

template <class T>
std::vector<T> read_raw(const std::string& path) {
    std::ifstream f(path, std::ios::binary | std::ios::ate);
    if (!f) throw std::runtime_error("Cannot open: " + path);
    size_t nb = static_cast<size_t>(f.tellg());
    f.seekg(0);
    std::vector<T> v(nb / sizeof(T));
    f.read(reinterpret_cast<char*>(v.data()), static_cast<std::streamsize>(nb));
    if (!f) throw std::runtime_error("Read error: " + path);
    return v;
}

std::vector<std::string> split(const std::string& s) {
    std::vector<std::string> out;
    std::stringstream ss(s);
    std::string it;
    while (std::getline(ss, it, ','))
        if (!it.empty()) out.push_back(it);
    return out;
}

std::string with_k_(std::string pat, const std::string& ph, const std::string& v) {
    auto p = pat.find(ph);
    if (p == std::string::npos) throw std::runtime_error("pattern without " + ph + ": " + pat);
    return pat.replace(p, ph.size(), v);
}
std::string with_k(const std::string& pat, int k) { return with_k_(pat, "{k}", std::to_string(k)); }

// codepack.Code (array decode of the two-sided knot code) plus the block row (block layout as written by arc_export.py):
// row = [F format byte][cls][tail: knots j0..J-1 in format F & 3][head if F & 4: int16 off8, uint8 inc[KH - 8]]. Tail formats:
// 0 U int32 h_j0 + int16 (h_j - h_j0); 1 P1 int32 h_j0 + uint8 (h_j - h_{j-1} - lo_j); 2 P2 bit fields of w_j bits, LSB first,
// field j0 = h_j0 - lo_j0, field j = h_j - h_{j-1} - lo_j. Head: g_k = ceil(ln r_k / u) on the code's lattice u = eta / cen[cls],
// off8 = g_8 - h_j0, inc_k = min(255, g_k - g^_{k-1}) with g^ the reconstruction (error feedback); r^_k = exp(u g^_k) for k <= KH.
// Layout parameters from <prefix>_fmt.txt (written by arc_export.py); without it: U, j0 = 0, no head (legacy inputs).
struct Code {
    std::vector<int32_t> ks, hi, hd;  // hd: n x (KH - 7) reconstructed head lattice values (reference of the self-check)
    std::vector<uint8_t> cls, blk;    // blk: the export's rows (n x R), compared with the rows packed here when present
    std::vector<double> cen;
    double eta, bits;
    size_t J;
    int fmt = 0, j0 = 0, KH = 0;      // tail format, first stored knot, head depth (0: none)
    size_t Jt = 0, T = 0, H = 0, R = 0;  // stored knots, tail bytes, head bytes, row bytes
    std::vector<int> lo, w;           // per stored knot (index i = j - j0)
    std::vector<int32_t> lop;         // lop[i] = sum of lo[1..i]
    std::vector<int> wp;              // wp[i] = bit offset of field i (P2)
    struct At { size_t j; double s; int k; bool head; const double* L = nullptr; const uint16_t* low = nullptr; };  // L: --fast_tail table of this k (P1 only); low: --lowk column of this k < 8
    explicit Code(const std::string& p, const std::string& fmt_override)
        : ks(read_raw<int32_t>(p + "_ks.bin")), hi(read_raw<int32_t>(p + "_hi.bin")),
          cls(read_raw<uint8_t>(p + "_cls.bin")), cen(read_raw<double>(p + "_cen.bin")),
          eta(read_raw<double>(p + "_eta.bin").at(0)), bits(read_raw<double>(p + "_bits.bin").at(0)), J(ks.size()) {
        size_t n = cls.size();
        std::ifstream f(p + "_fmt.txt");
        if (f) {
            std::string key;
            while (f >> key) {
                if (key == "format") { std::string v; f >> v; fmt = v == "P1" ? 1 : v == "P2" ? 2 : 0; }
                else if (key == "J") { size_t v; f >> v; if (v != J) throw std::runtime_error("fmt J"); }
                else if (key == "j0") f >> j0;
                else if (key == "KH") f >> KH;
                else if (key == "row_bytes") f >> R;
                else if (key == "n") { size_t v; f >> v; if (v != n) throw std::runtime_error("fmt n"); }
                else if (key == "lo" || key == "w") { auto& v = key == "lo" ? lo : w; v.assign(J - j0, 0); for (auto& x : v) f >> x; }
                else throw std::runtime_error("fmt key " + key);
            }
            if (KH) hd = read_raw<int32_t>(p + "_hd.bin");
            std::ifstream b(p + "_blk.bin", std::ios::binary);
            if (b) blk = read_raw<uint8_t>(p + "_blk.bin");
        }
        if (!fmt_override.empty()) {  // widths derived from the data below (lossless), --code_fmt
            fmt = fmt_override == "P1" ? 1 : fmt_override == "P2" ? 2 : 0;
            lo.clear(); w.clear(); blk.clear();
        }
        Jt = J - j0;
        if (KH && (KH < 9 || hd.size() != n * (KH - 7))) throw std::runtime_error("head array size");
        if (KH && j0 && ks[j0] > KH) throw std::runtime_error("knot-drop j0 above KH");
        if (lo.empty() || w.empty()) derive_widths(n);
        lop.assign(Jt, 0);
        for (size_t i = 1; i < Jt; i++) lop[i] = lop[i - 1] + lo[i];
        wp.assign(Jt + 1, 0);
        for (size_t i = 0; i < Jt; i++) { if (w[i] > 24 && fmt == 2) throw std::runtime_error("P2 field width > 24"); wp[i + 1] = wp[i] + w[i]; }
        T = fmt == 0 ? 4 + 2 * Jt : fmt == 1 ? 4 + Jt - 1 : (size_t(wp[Jt]) + 7) / 8;
        H = KH ? 2 + size_t(KH - 8) : 0;
        size_t r = 2 + T + H;
        if (R && R != r) throw std::runtime_error("fmt row_bytes " + std::to_string(R) + " != " + std::to_string(r));
        R = r;
        if (!blk.empty() && blk.size() != n * R) throw std::runtime_error("blk size");
    }
    void derive_widths(size_t n) {  // lo = min, w = bits of (max - min) per stored field; P1 fixes w = 8 and checks the range
        std::vector<int32_t> mn(Jt, INT32_MAX), mx(Jt, INT32_MIN);
        for (size_t x = 0; x < n; x++) {
            const int32_t* h = hi.data() + x * J + j0;
            for (size_t i = 0; i < Jt; i++) { int32_t v = i ? h[i] - h[i - 1] : h[0]; mn[i] = std::min(mn[i], v); mx[i] = std::max(mx[i], v); }
        }
        lo.assign(Jt, 0); w.assign(Jt, 0);
        for (size_t i = 0; i < Jt; i++) {
            lo[i] = i ? mn[i] : 0;
            uint32_t range = uint32_t(int64_t(mx[i]) - int64_t(lo[i]));
            w[i] = range ? 32 - __builtin_clz(range) : 1;
            if (fmt == 2 && !i) { lo[0] = mn[0]; range = uint32_t(mx[0] - mn[0]); w[0] = range ? 32 - __builtin_clz(range) : 1; }
            if (fmt != 2 && !i) w[0] = 32;
            if (fmt == 1 && i) { if (w[i] > 8) throw std::runtime_error("P1: knot delta range exceeds uint8 at stored knot " + std::to_string(i)); w[i] = 8; }
            if (fmt == 0 && i) w[i] = 16;
        }
    }
    At at(int k) const {
        size_t j = std::max<size_t>(static_cast<size_t>(std::lower_bound(ks.begin(), ks.end(), k) - ks.begin()), 1);
        if (k > KH && j - 1 < size_t(j0)) throw std::runtime_error("k below the first stored knot");
        return {j, double(k - ks[j - 1]) / double(ks[j] - ks[j - 1]), k, k <= KH};
    }
    double operator()(size_t x, const At& a) const {  // array decode (codepack.Code.hi)
        double mq = cen[cls[x]], q = eta / mq;
        if (a.head) return std::exp(hd[x * (KH - 7) + a.k - 8] * q);
        double A = hi[x * J + a.j - 1] * q, B = hi[x * J + a.j] * q;
        return std::exp(A + std::log((1 - a.s) + a.s * std::exp(mq * (B - A))) / mq);
    }
    static double interp(double A, double B, double mq, double s) { return std::exp(A + std::log((1 - s) + s * std::exp(mq * (B - A))) / mq); }
    // pack the row of point x in format f (the index uses fmt; the self-check and the microbenchmark pack the others)
    void pack(size_t x, int f, uint8_t* c) const {
        const int32_t* h = hi.data() + x * J + j0;
        std::memset(c, 0, 2 + (f == 0 ? 4 + 2 * Jt : f == 1 ? 4 + Jt - 1 : (size_t(wp[Jt]) + 7) / 8) + H);
        c[0] = uint8_t(f | (KH ? 4 : 0));
        c[1] = cls[x];
        uint8_t* t = c + 2;
        if (f == 0) {
            std::memcpy(t, h, 4);
            for (size_t i = 0; i < Jt; i++) {
                int32_t dj = h[i] - h[0];
                if (dj < INT16_MIN || dj > INT16_MAX) throw std::runtime_error("U: knot offset outside int16");
                int16_t s = int16_t(dj);
                std::memcpy(t + 4 + 2 * i, &s, 2);
            }
        } else if (f == 1) {
            std::memcpy(t, h, 4);
            for (size_t i = 1; i < Jt; i++) {
                int32_t v = h[i] - h[i - 1] - lo[i];
                if (v < 0 || v > 255) throw std::runtime_error("P1: knot delta outside uint8");
                t[4 + i - 1] = uint8_t(v);
            }
        } else {
            for (size_t i = 0; i < Jt; i++) {
                int64_t v = (i ? h[i] - h[i - 1] : h[0]) - lo[i];
                if (v < 0 || v >= (int64_t(1) << w[i])) throw std::runtime_error("P2: field outside its width");
                for (int b = 0; b < w[i]; b++)
                    if ((v >> b) & 1) t[(wp[i] + b) >> 3] |= uint8_t(1 << ((wp[i] + b) & 7));
            }
        }
        if (KH) {
            const int32_t* g = hd.data() + x * (KH - 7);
            uint8_t* hb = c + 2 + (f == 0 ? 4 + 2 * Jt : f == 1 ? 4 + Jt - 1 : (size_t(wp[Jt]) + 7) / 8);
            int32_t o = g[0] - h[0];
            if (o < INT16_MIN || o > INT16_MAX) throw std::runtime_error("head: off8 outside int16");
            int16_t s = int16_t(o);
            std::memcpy(hb, &s, 2);
            for (int k = 9; k <= KH; k++) {
                int32_t inc = g[k - 8] - g[k - 9];
                if (inc < 0 || inc > 255) throw std::runtime_error("head: increment outside uint8 (hd is not an error-feedback reconstruction)");
                hb[2 + k - 9] = uint8_t(inc);
            }
        }
    }
    // --- block decode (the timed path reads only these) ---
    // lattice values at the stored knots i-1 and i (i = at.j - j0 >= 1) of the row c (c[0] = F)
    inline void tail2(const uint8_t* c, size_t i, int32_t& ha, int32_t& hb) const {
        const uint8_t* t = c + 2;
        if (fmt == 0) {
            int32_t b0;
            int16_t da, db;
            std::memcpy(&b0, t, 4);
            std::memcpy(&da, t + 4 + 2 * (i - 1), 2);
            std::memcpy(&db, t + 4 + 2 * i, 2);
            ha = b0 + da; hb = b0 + db;
        } else if (fmt == 1) {
            int32_t b0;
            std::memcpy(&b0, t, 4);
            uint32_t s = 0;
            for (size_t u = 0; u + 1 < i; u++) s += t[4 + u];
            ha = b0 + int32_t(s) + lop[i - 1];
            hb = ha + t[4 + i - 1] + lo[i];
        } else {
            int32_t s = lo[0] + int32_t(field(t, 0));
            for (size_t u = 1; u < i; u++) s += int32_t(field(t, u)) + lo[u];
            ha = s; hb = s + int32_t(field(t, i)) + lo[i];
        }
    }
    inline uint32_t field(const uint8_t* t, size_t i) const {  // P2 field i (w[i] <= 24 bits) from the LSB-first bit stream
        uint32_t v;
        std::memcpy(&v, t + (wp[i] >> 3), 4);
        return (v >> (wp[i] & 7)) & ((uint32_t(1) << w[i]) - 1);
    }
    inline int32_t headg(const uint8_t* c, int k) const {  // reconstructed head lattice value g^_k, 8 <= k <= KH
        const uint8_t* hb = c + 2 + T;
        int16_t o;
        std::memcpy(&o, hb, 2);
        uint32_t s = 0;
        for (int u = 0; u < k - 8; u++) s += hb[2 + u];
        return head_b0(c) + o + int32_t(s);
    }
    inline int32_t tail_p1(const uint8_t* c, size_t i, uint8_t& b) const {  // --fast_tail (P1): h at stored knot i-1 and the byte of knot i
        const uint8_t* t = c + 2;
        int32_t b0;
        std::memcpy(&b0, t, 4);
        uint32_t s = 0;
        for (size_t u = 0; u + 1 < i; u++) s += t[4 + u];
        b = t[4 + i - 1];
        return b0 + int32_t(s) + lop[i - 1];
    }
    inline int32_t head_b0(const uint8_t* c) const {  // h_j0: int32 in U and P1, the first bit field in P2
        if (fmt != 2) { int32_t b0; std::memcpy(&b0, c + 2, 4); return b0; }
        return lo[0] + int32_t(field(c + 2, 0));
    }
};

class LiftSpace : public hnswlib::SpaceInterface<float> {  // L2 over the first dl floats of a larger block
    hnswlib::L2Space l2;
    size_t bytes;
 public:
    LiftSpace(size_t dl, size_t bytes) : l2(dl), bytes(bytes) {}
    size_t get_data_size() override { return bytes; }
    hnswlib::DISTFUNC<float> get_dist_func() override { return l2.get_dist_func(); }
    void* get_dist_func_param() override { return l2.get_dist_func_param(); }
};

struct Rec { double macro = 0, micro = 0, full = 0, p1 = 0, p5 = 0, min = 0; };
struct Stats {
    double recall = 0, mean = 0, p50 = 0, p95 = 0, p99 = 0, returned = 0, rechecked = 0, ndc = 0, pops = 0;
    double ndc50 = 0, ndc95 = 0, ndc99 = 0, ph_ndc[3] = {0, 0, 0}, ph_mem[3] = {0, 0, 0};
    Rec rec;
    int recall_ok = -1;                 // own recall == compute_rknn_recall (full query set only)
    size_t det_mismatch = 0, cnt_mismatch = 0;  // per-query result hashes: later rounds / counting pass vs round 0
    std::vector<double> rmeans;         // mean ms of every round
    std::vector<float> tq, rq;          // per query: ms (best round), recall (-1: empty truth)
    std::vector<uint32_t> nd, ret;      // per query: distance computations, results
    std::vector<uint32_t> ph, popq;     // per query (counting pass only): distance computations per phase (3), pops
    std::vector<uint64_t> hash;
    std::vector<double> rcpu;           // per round: thread CPU time / wall time of the pass
    std::vector<long> rivcsw;           // per round: involuntary context switches of the timed thread
    std::vector<double> rforeign;       // per round: CPUs busy on the node during the pass besides the timed thread
};

// timed thread's own CPU time (ms) and involuntary context switches: a pass whose CPU time falls short of its wall time was
// preempted or waited (one smoke run was 2.3x slower than the final runs at equal ndc)
double thread_cpu_ms() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return t.tv_sec * 1e3 + t.tv_nsec * 1e-6; }
long thread_ivcsw() { rusage r; getrusage(RUSAGE_THREAD, &r); return r.ru_nivcsw; }
// busy jiffies of the whole node (user, nice, system, irq, softirq, steal of /proc/stat's "cpu" line). A node idle
// in SLURM's view carried 14 busy CPUs, which lowers the boost clock of the timed core; logged per pass.
double node_busy_jiffies() {
    std::ifstream f("/proc/stat");
    std::string cpu;
    double v[8] = {0, 0, 0, 0, 0, 0, 0, 0};
    f >> cpu;
    for (int i = 0; i < 8 && (f >> v[i]); i++) {}
    return v[0] + v[1] + v[2] + v[5] + v[6] + v[7];
}
std::string cpu0_mhz() {  // first "cpu MHz" of /proc/cpuinfo = CPU 0
    std::ifstream f("/proc/cpuinfo");
    std::string line;
    while (std::getline(f, line))
        if (line.rfind("cpu MHz", 0) == 0) return line.substr(line.find(':') + 2);
    return "?";
}

double pct(const std::vector<double>& s, double p) {  // s sorted
    double r = p * double(s.size() - 1);
    size_t lo = size_t(std::floor(r)), hi = size_t(std::ceil(r));
    return s[lo] + (s[hi] - s[lo]) * (r - double(lo));
}

// recall over the first nq queries, written independently of utils.h (sorted truth, binary search); per-query values into rq
Rec recall_of(const RknnGroundtruth& gt, const std::vector<std::vector<hnswlib::labeltype>>& res, size_t nq, std::vector<float>& rq,
              std::vector<uint32_t>& fq) {  // fq: per query the results that are in the truth (precision = fq / returned)
    Rec r;
    std::vector<double> v;
    size_t found = 0, tot = 0;
    rq.assign(nq, -1.0f);
    fq.assign(nq, 0);
    std::vector<uint32_t> t;
    for (size_t q = 0; q < nq; q++) {
        size_t c = gt.count(q);
        if (!c) continue;
        t.assign(gt.ids_for(q), gt.ids_for(q) + c);
        std::sort(t.begin(), t.end());
        size_t f = 0;
        for (auto l : res[q]) f += std::binary_search(t.begin(), t.end(), uint32_t(l));
        fq[q] = uint32_t(f);
        found += f;
        tot += c;
        v.push_back(double(f) / double(c));
        rq[q] = float(v.back());
    }
    if (v.empty()) return r;
    for (double x : v) { r.macro += x; r.full += x >= 1.0; }
    r.macro /= double(v.size());
    r.full /= double(v.size());
    r.micro = double(found) / double(tot);
    std::sort(v.begin(), v.end());
    r.min = v[0]; r.p1 = pct(v, 0.01); r.p5 = pct(v, 0.05);
    return r;
}

uint64_t hash_of(std::vector<hnswlib::labeltype> v) {  // FNV-1a over the sorted labels
    std::sort(v.begin(), v.end());
    uint64_t h = 1469598103934665603ull;
    for (auto x : v) { h ^= uint64_t(x); h *= 1099511628211ull; }
    return h ^ v.size();
}

uint64_t fnv_bytes(const void* p, size_t n, uint64_t h = 1469598103934665603ull) {
    auto* c = (const unsigned char*)p;
    for (size_t i = 0; i < n; i++) { h ^= c[i]; h *= 1099511628211ull; }
    return h;
}

int main(int argc, char* argv[]) {
    std::string base_path, query_path, gt_pat, extra_path, name, filters_str, col_pat, code_pre, rows_str, ks_str, mgrid_str, out_path, tmp_dir;
    std::string pd_pat, kpds_str, pdp_str, pat_str, pdc_pat, slk_str, sle_str, sll_str, slp_str, kk_str, slc_str, slck_str, slkey_str, slcfg_str;
    std::string cache_path, targets_str, code_fmt, bextra_path, cells_path, bench_path, gfrom_path, lowk_path;
    int M, efC, seed, rounds, threads, fixed, pin, pq, cthreads, build_only, count_only, tp_threads, fast_tail;
    double tp_min_ms;
    size_t bfcap, explore_nq, select_n, selfcheck;
    po::options_description desc("Arc-lift RkNN search");
    desc.add_options()("help,h", "Show help")
        ("base", po::value<std::string>(&base_path)->required(), "base vectors (.fbin), HRNN's")
        ("query", po::value<std::string>(&query_path)->required(), "queries (.fbin), HRNN's")
        ("gt", po::value<std::string>(&gt_pat)->required(), "RkNN groundtruth, {k} in the path")
        ("extra", po::value<std::string>(&extra_path)->required(), "n x 2 float32 arc coordinates")
        ("name", po::value<std::string>(&name)->required(), "index name in the JSON")
        ("ks", po::value<std::string>(&ks_str)->default_value("10,50,100"), "k values")
        ("filters", po::value<std::string>(&filters_str)->default_value("col"), "col and/or a code name (one code)")
        ("col", po::value<std::string>(&col_pat)->default_value(""), "exact r_k column, float64, {k} in the path")
        ("code", po::value<std::string>(&code_pre)->default_value(""), "code file prefix without _<filter>")
        ("rows", po::value<std::string>(&rows_str)->default_value(""), "code whose rows the blocks hold when no code is among --filters: the graph cache of a run with that code is loaded, the filters do not read the rows (used with --filters col at k below 8)")
        ("M", po::value<int>(&M)->default_value(16), "HNSW M")
        ("efC", po::value<int>(&efC)->default_value(200), "HNSW ef_construction")
        ("seed", po::value<int>(&seed)->default_value(1), "HNSW level-generator seed (build variance runs; part of the cache key when not 1)")
        ("mgrid", po::value<std::string>(&mgrid_str)->default_value("10,20,50,100,200,500,1000"), "m values (ef = max(m, 16))")
        ("fixed", po::value<int>(&fixed)->default_value(1), "run the fixed-m runs (top-m by lifted distance, then filter)")
        ("patience", po::value<std::string>(&pat_str)->default_value(""), "best-first runs: patience values in pops (empty: none)")
        ("pd", po::value<std::string>(&pd_pat)->default_value(""), "power-distance lists, int32 n x W, -1 padded, {kpd} in the path")
        ("kpds", po::value<std::string>(&kpds_str)->default_value(""), "k_pd values of the lists (empty: no power-distance runs)")
        ("pdp", po::value<std::string>(&pdp_str)->default_value("16"), "power-distance edges per popped node, P <= W")
        ("bfcap", po::value<size_t>(&bfcap)->default_value(100000), "best-first: max pops per query")
        ("pdc", po::value<std::string>(&pdc_pat)->default_value(""), "CSR power-distance lists <pdc>.off (int64 n+1) / <pdc>.i32, {kpd} in the path")
        ("slkpd", po::value<std::string>(&slk_str)->default_value(""), "seeded-list runs: k_pd values of the CSR lists (empty: none)")
        ("sle", po::value<std::string>(&sle_str)->default_value("10"), "seeded-list runs: navigation ef values")
        ("sll", po::value<std::string>(&sll_str)->default_value("3"), "seeded-list runs: seed counts L (closest of the beam)")
        ("slp", po::value<std::string>(&slp_str)->default_value("8,16,32"), "seeded-list runs: list prefix lengths P (the grid)")
        ("kkey", po::value<std::string>(&kk_str)->default_value("0"), "best-first / seeded-list order: 0 lifted distance, 1 k-key d^2 - r_k^2, 2 plain d^2 (list: 0,1,2)")
        ("slkey", po::value<std::string>(&slkey_str)->default_value(""), "seeded-list order (list as --kkey; empty: --kkey)")
        ("slcfg", po::value<std::string>(&slcfg_str)->default_value(""), "explicit seeded-list configs <kpd>e<E>l<L>[c<P2>p<PAT><D|kk>] (replaces the cross product)")
        ("slcont", po::value<std::string>(&slc_str)->default_value(""), "seeded-list continuation P2pPAT list, edges from --pd kpds[0] (empty: none)")
        ("slck", po::value<std::string>(&slck_str)->default_value("0"), "continuation order: 0 lifted distance, 1 k-key (list)")
        ("rounds", po::value<int>(&rounds)->default_value(3), "timed passes, lowest mean kept")
        ("pin", po::value<int>(&pin)->default_value(-1), "pin the timed thread to this CPU after the build (-1: no)")
        ("threads", po::value<int>(&threads)->default_value(32), "build threads")
        ("tmp", po::value<std::string>(&tmp_dir)->default_value("/tmp"), "where the index is saved once to measure its size")
        ("index_cache", po::value<std::string>(&cache_path)->default_value(""), "graph file: loaded if present and built from the same inputs, else built and saved")
        ("explore_nq", po::value<size_t>(&explore_nq)->default_value(0), "untimed counting pass over all configurations on the first N queries, then time the selection (0: time everything)")
        ("select", po::value<size_t>(&select_n)->default_value(5), "cells timed per k, family and target: the lowest ndc with recall >= target")
        ("targets", po::value<std::string>(&targets_str)->default_value("0.9,0.93,0.95,0.96,0.965,0.97,0.98,0.985,0.99,0.993,0.995"), "recall targets of the selection")
        ("pq", po::value<int>(&pq)->default_value(1), "write per-query records of the timed cells (<out>_pq.bin)")
        ("code_fmt", po::value<std::string>(&code_fmt)->default_value(""), "tail format of the block rows U|P1|P2 (empty: the export's _fmt.txt, else U)")
        ("selfcheck", po::value<size_t>(&selfcheck)->default_value(997), "block decode vs array decode on every N-th point, k = 8..max(256, last knot), all tail formats and the head (0: off)")
        ("build_extra", po::value<std::string>(&bextra_path)->default_value(""), "build the graph on these n x 2 extra coordinates, then store --extra in the blocks")
        ("graph_from", po::value<std::string>(&gfrom_path)->default_value(""), "copy the topology of this hnswlib file over d+2 floats instead of building (arc_insert --export)")
        ("build_only", po::value<int>(&build_only)->default_value(0), "stop after the build (and the cache save); the JSON holds the build record")
        ("count_threads", po::value<int>(&cthreads)->default_value(0), "OpenMP threads of the counting passes (0: --threads)")
        ("count_only", po::value<int>(&count_only)->default_value(0), "count every cell on every query (explore_nq = nq), select, write, stop: no timed rounds")
        ("cells_from", po::value<std::string>(&cells_path)->default_value(""), "time these cells (lines 'k key g', the _sel.txt of a counting run) instead of exploring")
        ("decode_bench", po::value<std::string>(&bench_path)->default_value(""), "ns per head / tail decode (U, P1, P2) and per distance, written to this JSON")
        // multi-thread throughput mode; off (0) nothing below changes
        ("tp_threads", po::value<int>(&tp_threads)->default_value(0), "throughput mode: instead of the timed rounds and the counting pass, "
         "--rounds passes over the --cells_from cells on this many OpenMP threads, each answering whole queries (0: off; needs --pin -1). "
         "Per cell, two untimed passes over the queries before round 0 (warm-up, calibration: reps = ceil(tp_min_ms / its wall)); every timed pass "
         "answers the query set reps times in one loop (query i % nq); results of the first repetition are evaluated. Lines in <out>_tp.csv")
        ("tp_min_ms", po::value<double>(&tp_min_ms)->default_value(2000.0), "minimum wall time of a timed pass in throughput mode (sets reps)")
        // table decode of the tail: off (0) nothing below changes
        ("fast_tail", po::value<int>(&fast_tail)->default_value(0), "tail decode (P1, k > KH) as exp(h_{j-1} eta / m + L[b] / m) with a per-k table "
         "L[b] = log((1 - s) + s exp(eta (b + lo))) over the knot byte b: one exp per decode instead of exp, log, exp and the bracket exp; same radii up to rounding")
        ("lowk", po::value<std::string>(&lowk_path)->default_value(""), "n x 7 uint16 stored first radii (rankdomain/lowk.py); the membership radius at k < 8 "
         "in place of --col or the code; needs the code rows in the blocks (a code filter or --rows) with a head; k >= 8 is not touched")
        ("out", po::value<std::string>(&out_path)->required(), "output JSON");
    po::variables_map vm;
    po::store(po::parse_command_line(argc, argv, desc), vm);
    if (vm.count("help")) { std::cout << desc << std::endl; return 0; }
    po::notify(vm);

    auto base = load_fbin(base_path);
    auto query = load_fbin(query_path);
    const size_t n = base.n, d = base.d, dl = d + 2, nq = query.n;
    auto extra = read_raw<float>(extra_path);
    if (extra.size() != 2 * n || query.d != d) throw std::runtime_error("shape mismatch: extra / query vs base");
    std::cout << "arc_search " << name << ": n=" << n << " d=" << d << " nq=" << nq << " M=" << M << " efC=" << efC << std::endl;
    std::cout << "inputs: base " << base_path << " query " << query_path << " gt " << gt_pat << " extra " << extra_path << std::endl;

    auto ks = split(ks_str), filters = split(filters_str), ms = split(mgrid_str);
    std::map<int, std::vector<double>> col;
    std::unique_ptr<Code> code;
    std::string code_name;
    for (auto& f : filters) {
        if (f == "col") {
            for (auto& ks_ : ks) {
                int k = std::stoi(ks_);
                col[k] = read_raw<double>(with_k(col_pat, k));
                if (col[k].size() != n) throw std::runtime_error("col size");
            }
        } else {
            if (code) throw std::runtime_error("one code filter per run");
            code = std::make_unique<Code>(code_pre + "_" + f, code_fmt);
            code_name = f;
            if (code->cls.size() != n) throw std::runtime_error("code size");
            std::cout << "code " << f << ": J " << code->J << " stored knots " << code->Jt << " (j0 " << code->j0 << ") tail format "
                      << "UP"[std::min(code->fmt, 1)] << (code->fmt ? std::to_string(code->fmt) : "") << " head KH " << code->KH << ": row "
                      << code->R << " B (tail " << code->T << ", head " << code->H << ")" << (code->blk.empty() ? "" : ", export rows checked") << std::endl;
        }
    }

    const bool code_filter = bool(code);
    if (!code && !rows_str.empty()) {  // blocks as with the code filter, membership from --col alone
        code = std::make_unique<Code>(code_pre + "_" + rows_str, code_fmt);
        code_name = rows_str;
        if (code->cls.size() != n) throw std::runtime_error("code size");
        std::cout << "code " << rows_str << ": rows in the blocks only (row " << code->R << " B), not a filter" << std::endl;
    }
    std::vector<uint16_t> lowk;  // stored r_1 .. r_7, label order
    if (!lowk_path.empty()) {
        if (!code || !code->KH) throw std::runtime_error("--lowk needs code rows with a head in the blocks (code filter or --rows)");
        lowk = read_raw<uint16_t>(lowk_path);
        if (lowk.size() != 7 * n) throw std::runtime_error("lowk size");
        std::cout << "lowk " << lowk_path << ": 14 B/pt, used at k < 8" << std::endl;
    }

    // The code row sits in the point's HNSW block behind the lifted vector, so a membership test reads no
    // other array; the distance still sees only the d+2 floats. Row layout: Code (format byte, class, packed tail, head).
    const size_t cbytes = code ? code->R : 0, bytes = dl * 4 + cbytes;
    LiftSpace space(dl, bytes);
    hnswlib::L2Space xspace(d);
    auto t0 = Clock::now();
    std::unique_ptr<hnswlib::HierarchicalNSW<float>> index;
    double build_s = 0;
    int build_threads = threads;
    bool loaded = false;
    {
        std::vector<char> v(n * bytes, 0);
        std::vector<float> bextra;  // the graph is built on these extra coordinates, the blocks then hold --extra
        if (!bextra_path.empty()) {
            bextra = read_raw<float>(bextra_path);
            if (bextra.size() != 2 * n) throw std::runtime_error("build_extra size");
        }
        for (size_t i = 0; i < n; i++) {
            float* f = (float*)(v.data() + i * bytes);
            std::copy(base.data.begin() + i * d, base.data.begin() + (i + 1) * d, f);
            f[d] = extra[2 * i];
            f[d + 1] = extra[2 * i + 1];
            if (!code) continue;
            uint8_t* c = (uint8_t*)(f + dl);
            code->pack(i, code->fmt, c);
            if (!code->blk.empty() && std::memcmp(c, code->blk.data() + i * cbytes, cbytes))
                throw std::runtime_error("export row differs from the row packed here at point " + std::to_string(i));
        }
        if (code) std::vector<uint8_t>().swap(code->blk);
        // graph cache: the sidecar holds the inputs' checksum (vectors, arc coordinates, code bytes, build coordinates) and the build time
        std::ostringstream key;
        key << "n " << n << " bytes " << bytes << " M " << M << " efC " << efC;
        if (seed != 1) key << " seed " << seed;
        key << " fnv " << std::hex << fnv_bytes(v.data(), v.size());
        if (!bextra.empty()) key << " build_extra " << fnv_bytes(bextra.data(), bextra.size() * 4);
        if (!cache_path.empty() && std::filesystem::exists(cache_path) && std::filesystem::exists(cache_path + ".sum")) {
            std::ifstream s(cache_path + ".sum");
            std::string k1, w;
            std::getline(s, k1);
            if (k1 == key.str()) {
                s >> w >> build_s >> w >> build_threads;
                index = std::make_unique<hnswlib::HierarchicalNSW<float>>(&space, cache_path);
                for (size_t t = 0; t < n; t++)  // exact check: every stored block equals the one built from this run's inputs
                    if (std::memcmp(index->getDataByInternalId(tableint(t)), v.data() + index->getExternalLabel(tableint(t)) * bytes, bytes))
                        throw std::runtime_error("graph cache: stored vector differs from the inputs");
                loaded = true;
                std::cout << "graph loaded from " << cache_path << " (" << std::fixed << std::setprecision(0)
                          << std::chrono::duration<double>(Clock::now() - t0).count() << "s; built in " << build_s << "s on " << build_threads
                          << " threads)" << std::endl;
            } else {
                std::cout << "graph cache " << cache_path << " was built from other inputs, rebuilding" << std::endl;
            }
        }
        if (!loaded && !gfrom_path.empty()) {
            hnswlib::L2Space gs(dl);
            hnswlib::HierarchicalNSW<float> g(&gs, gfrom_path, false, n);
            index = std::make_unique<hnswlib::HierarchicalNSW<float>>(&space, n, M, efC, seed);
            auto& h = *index;
            if (g.cur_element_count != n || g.maxM0_ != h.maxM0_ || g.size_links_level0_ != h.size_links_level0_ || g.size_links_per_element_ != h.size_links_per_element_)
                throw std::runtime_error("graph_from: element count or M differs");
            for (size_t t = 0; t < n; t++) {
                labeltype lab = g.getExternalLabel(tableint(t));
                if (lab >= n || h.label_lookup_.count(lab)) throw std::runtime_error("graph_from: label out of range or repeated");
                std::memcpy(h.get_linklist0(tableint(t)), g.get_linklist0(tableint(t)), h.size_links_level0_);
                std::memcpy(h.getDataByInternalId(tableint(t)), v.data() + lab * bytes, bytes);
                h.setExternalLabel(tableint(t), lab);
                int lv = g.element_levels_[t];
                h.element_levels_[t] = lv;
                if (lv > 0) {
                    h.linkLists_[t] = (char*)malloc(h.size_links_per_element_ * lv + 1);
                    std::memcpy(h.linkLists_[t], g.linkLists_[t], h.size_links_per_element_ * lv);
                }
                h.label_lookup_[lab] = tableint(t);
            }
            h.cur_element_count = n; h.maxlevel_ = g.maxlevel_; h.enterpoint_node_ = g.enterpoint_node_;
            build_s = 0;
            std::cout << "graph copied from " << gfrom_path << " (" << n << " elements, max level " << h.maxlevel_ << ")" << std::endl;
            if (!cache_path.empty()) {
                index->saveIndex(cache_path + ".part");
                std::filesystem::rename(cache_path + ".part", cache_path);
                std::ofstream(cache_path + ".sum") << key.str() << "\nbuild_s " << build_s << " threads " << threads << "\n";
                std::cout << "graph saved to " << cache_path << std::endl;
            }
            loaded = true;
        }
        if (!loaded) {
            if (!bextra.empty())
                for (size_t i = 0; i < n; i++) { float* f = (float*)(v.data() + i * bytes); f[d] = bextra[2 * i]; f[d + 1] = bextra[2 * i + 1]; }
            index = std::make_unique<hnswlib::HierarchicalNSW<float>>(&space, n, M, efC, seed);
            index->addPoint(v.data(), 0);
#pragma omp parallel for schedule(dynamic, 1024) num_threads(threads)
            for (long long i = 1; i < (long long)n; i++) index->addPoint(v.data() + i * bytes, (labeltype)i);
            build_s = std::chrono::duration<double>(Clock::now() - t0).count();
            if (!bextra.empty()) {  // the topology is built; the blocks (and v, for the cache key check) get the arc coordinates
                for (size_t i = 0; i < n; i++) { float* f = (float*)(v.data() + i * bytes); f[d] = extra[2 * i]; f[d + 1] = extra[2 * i + 1]; }
                for (size_t t = 0; t < n; t++) {
                    size_t i = index->getExternalLabel(tableint(t));
                    float* f = (float*)index->getDataByInternalId(tableint(t));
                    f[d] = extra[2 * i]; f[d + 1] = extra[2 * i + 1];
                }
                std::cout << "graph built on " << bextra_path << ", blocks hold " << extra_path << std::endl;
            }
            if (!cache_path.empty()) {
                index->saveIndex(cache_path + ".part");
                std::filesystem::rename(cache_path + ".part", cache_path);
                std::ofstream(cache_path + ".sum") << key.str() << "\nbuild_s " << build_s << " threads " << threads << "\n";
                std::cout << "graph saved to " << cache_path << std::endl;
            }
        }
    }
    std::vector<float>().swap(base.data);
    std::string tmp = cache_path.empty() ? tmp_dir + "/" + name + ".idx" : cache_path;
    if (cache_path.empty()) index->saveIndex(tmp);
    double index_bpt = double(std::filesystem::file_size(tmp)) / double(n);
    if (cache_path.empty()) std::filesystem::remove(tmp);
    std::cout << (loaded ? "loaded " : "built ") << name << ": " << std::fixed << std::setprecision(0) << build_s << "s on " << build_threads
              << " threads, " << index_bpt << " B/pt on disk (code in block: " << cbytes << " B)" << std::endl;
    size_t lvl_nodes = 0, deg0 = 0;  // graph statistics for the paper
    for (size_t t = 0; t < n; t++) {
        lvl_nodes += index->element_levels_[t] > 0;
        deg0 += index->getListCount(index->get_linklist0(tableint(t)));
    }
    std::cout << "graph: max level " << index->maxlevel_ << ", nodes above level 0 " << lvl_nodes << ", mean level-0 degree "
              << std::setprecision(2) << double(deg0) / double(n) << std::endl;
    if (build_only) {  // the unpinned build step; the pinned timing process loads the cache
        std::ofstream o(out_path);
        o << std::setprecision(10) << "{\"meta\": {\"" << name << "\": {\"build_s\": " << build_s << ", \"index_B_pt\": " << index_bpt
          << "}, \"M\": " << M << ", \"efC\": " << efC << ", \"impl\": \"cpp\", \"code_in_index_B_pt\": " << cbytes << ", \"build_threads\": " << build_threads
          << ", \"graph_loaded\": " << loaded << ", \"graph_max_level\": " << index->maxlevel_ << ", \"graph_upper_nodes\": " << lvl_nodes
          << ", \"graph_deg0_mean\": " << double(deg0) / double(n) << ", \"build_extra\": \"" << bextra_path << "\"}, \"env\": {\"stage\": \"build_only\"}}\n";
        std::cout << "build_only: done" << std::endl;
        return 0;
    }

    print_thp("arc_search");
    if (pin >= 0) {  // 8 NUMA nodes per machine; unpinned, the query thread read a 32-thread-built index remotely
        cpu_set_t cs;
        CPU_ZERO(&cs);
        CPU_SET(pin, &cs);
        if (sched_setaffinity(0, sizeof(cs), &cs)) throw std::runtime_error("sched_setaffinity");
        std::cout << "timed thread pinned to CPU " << pin << std::endl;
    }
    std::vector<float> ql(nq * dl, 0.0f);
    for (size_t q = 0; q < nq; q++) std::copy(query.data.begin() + q * d, query.data.begin() + (q + 1) * d, ql.begin() + q * dl);

    // comparability, on the timed CPU: cost of one timer pair (each driver takes one per query) and ns per distance,
    // lifted (this index's function, d+2 floats) and plain (L2Space(d), the function HRNN's index uses), on 64 cache-resident
    // blocks (hot) and on random blocks of the index (cold, memory-bound as in a search)
    double clock_ns, dns[2][2];
    {
        using HC = std::chrono::high_resolution_clock;
        const size_t R = 2000000;
        double sink = 0;
        auto a = HC::now();
        for (size_t i = 0; i < R; i++) { auto x = HC::now(); sink += std::chrono::duration<double, std::milli>(HC::now() - x).count(); }
        clock_ns = std::chrono::duration<double, std::nano>(HC::now() - a).count() / double(R);
        std::mt19937_64 rng(7);
        std::vector<tableint> hot(64), cold(1 << 20);
        for (auto& t : hot) t = tableint(rng() % n);
        for (auto& t : cold) t = tableint(rng() % n);
        auto ldist = index->fstdistfunc_;
        void* lparam = index->dist_func_param_;
        auto pdist = xspace.get_dist_func();
        void* pparam = xspace.get_dist_func_param();
        for (int w = 0; w < 2; w++)
            for (int s = 0; s < 2; s++) {
                const float* q = ql.data() + (size_t(w * 2 + s) % nq) * dl;
                auto b = HC::now();
                for (size_t i = 0; i < R; i++) {
                    const void* v = index->getDataByInternalId(s ? cold[i & (cold.size() - 1)] : hot[i & 63]);
                    sink += w ? pdist(q, v, pparam) : ldist(q, v, lparam);
                }
                dns[w][s] = std::chrono::duration<double, std::nano>(HC::now() - b).count() / double(R);
            }
        std::cout << "bench: timer pair " << std::setprecision(1) << clock_ns << " ns; ns per distance lifted (d+2) hot " << dns[0][0]
                  << " cold " << dns[0][1] << ", plain (d) hot " << dns[1][0] << " cold " << dns[1][1] << " (sink " << std::scientific
                  << sink << std::defaultfloat << ")" << std::endl;
    }

    // power-distance lists, row x -> internal ids (outside every timed pass)
    const tableint NONE = std::numeric_limits<tableint>::max();
    std::vector<tableint> lab2int(n);
    for (size_t i = 0; i < n; i++) lab2int[index->getExternalLabel(tableint(i))] = tableint(i);
    auto kpds = split(kpds_str), pdps = split(pdp_str), pats = split(pat_str);
    std::vector<std::vector<tableint>> pd(kpds.size());
    size_t pdw = 0;
    for (size_t i = 0; i < kpds.size(); i++) {
        auto raw = read_raw<int32_t>(with_k_(pd_pat, "{kpd}", kpds[i]));
        if (raw.size() % n) throw std::runtime_error("pd size");
        if (pdw && raw.size() / n != pdw) throw std::runtime_error("pd lists of different width");
        pdw = raw.size() / n;
        pd[i].reserve(n * pdw);
        hnswlib::advise_huge(pd[i].data(), n * pdw * sizeof(tableint));
        pd[i].assign(n * pdw, NONE);
        for (size_t x = 0; x < n; x++)
            for (size_t j = 0; j < pdw; j++)
                if (int32_t y = raw[x * pdw + j]; y >= 0) pd[i][lab2int[x] * pdw + j] = lab2int[y];
        std::cout << "pd k_pd=" << kpds[i] << ": width " << pdw << std::endl;
    }
    for (auto& p : pdps)
        if (!kpds.empty() && std::stoul(p) > pdw) throw std::runtime_error("pdp > list width");
    struct CSR { std::vector<uint64_t> off; std::vector<tableint> ids; double bpt; };
    auto slks = split(slk_str);
    std::vector<CSR> pdc(slks.size());
    for (size_t i = 0; i < slks.size(); i++) {  // rows by external label -> segments by internal id
        auto off = read_raw<int64_t>(with_k_(pdc_pat, "{kpd}", slks[i]) + ".off");
        auto raw = read_raw<int32_t>(with_k_(pdc_pat, "{kpd}", slks[i]) + ".i32");
        if (off.size() != n + 1 || size_t(off[n]) != raw.size()) throw std::runtime_error("pdc size");
        auto& c = pdc[i];
        c.off.assign(n + 1, 0);
        for (size_t t = 0; t < n; t++) { auto x = index->getExternalLabel(tableint(t)); c.off[t + 1] = c.off[t] + uint64_t(off[x + 1] - off[x]); }
        c.ids.reserve(raw.size());
        hnswlib::advise_huge(c.ids.data(), raw.size() * sizeof(tableint));
        c.ids.resize(raw.size());
        for (size_t t = 0; t < n; t++) {
            auto x = index->getExternalLabel(tableint(t));
            for (int64_t j = off[x]; j < off[x + 1]; j++) c.ids[c.off[t] + uint64_t(j - off[x])] = lab2int[raw[j]];
        }
        c.bpt = double(raw.size() * 4 + (n + 1) * 8) / double(n);
        std::cout << "pdc k_pd=" << slks[i] << ": " << raw.size() << " entries, " << std::setprecision(1) << c.bpt << " B/pt" << std::endl;
    }

    const auto dist = index->fstdistfunc_;
    const auto xdist = xspace.get_dist_func();
    void* xparam = xspace.get_dist_func_param();
    auto knots = [&](const float* v, const Code::At& at, double& A, double& B, double& mq) {  // log radii at the bracketing knots
        const uint8_t* c = (const uint8_t*)(v + dl);
        int32_t ha, hb;
        code->tail2(c, at.j - code->j0, ha, hb);
        mq = code->cen[c[1]];
        double qq = code->eta / mq;
        A = ha * qq;
        B = hb * qq;
    };
    auto headr = [&](const float* v, int k) {  // r^_k from the exact head, k <= KH
        const uint8_t* c = (const uint8_t*)(v + dl);
        return std::exp(code->headg(c, k) * (code->eta / code->cen[c[1]]));
    };
    auto lowr = [&](const float* v, tableint id, const Code::At& at) {  // --lowk, k < 8: stored offset below g_8; as rankdomain/lowk.py decode, with the margin of the col filter
        const uint16_t o = at.low[7 * size_t(index->getExternalLabel(id))];
        if (o == 65535) return 0.0;
        const uint8_t* c = (const uint8_t*)(v + dl);
        return std::exp(double(code->headg(c, 8) - int32_t(o)) * (code->eta / code->cen[c[1]])) * (1 + 1e-6);
    };
    auto fastr = [&](const float* v, const Code::At& at) {  // --fast_tail: r^_k = exp(A + L[b] / m), A = h_{j-1} eta / m (as knots)
        const uint8_t* c = (const uint8_t*)(v + dl);
        uint8_t b;
        int32_t ha = code->tail_p1(c, at.j - code->j0, b);
        double mq = code->cen[c[1]];
        return std::exp(ha * (code->eta / mq) + at.L[b] / mq);
    };
    // block decode (as the search reads it) against the array decode (codepack.Code), every selfcheck-th point, k = 8..max(256, last knot):
    // the index's rows for the head and its own tail format, and rows packed on the fly in the other two tail formats
    if (code && selfcheck) {
        double dev[4] = {0, 0, 0, 0};  // head, U, P1, P2
        size_t nchk = 0;
        for (int f = 0; f < 3; f++) {
            Code alt = *code;  // same arrays, other tail format (widths derived from the data)
            if (f != code->fmt) {
                alt.fmt = f; alt.lo.clear(); alt.w.clear();
                try { alt.derive_widths(n); } catch (const std::exception& e) { std::cout << "selfcheck: tail format " << f << " skipped (" << e.what() << ")" << std::endl; continue; }
                alt.lop.assign(alt.Jt, 0);
                for (size_t i = 1; i < alt.Jt; i++) alt.lop[i] = alt.lop[i - 1] + alt.lo[i];
                alt.wp.assign(alt.Jt + 1, 0);
                for (size_t i = 0; i < alt.Jt; i++) alt.wp[i + 1] = alt.wp[i] + alt.w[i];
                alt.T = f == 0 ? 4 + 2 * alt.Jt : f == 1 ? 4 + alt.Jt - 1 : (size_t(alt.wp[alt.Jt]) + 7) / 8;
                alt.R = 2 + alt.T + alt.H;
            }
            std::vector<uint8_t> row(alt.R + 8, 0);
            for (size_t x = 0; x < n; x += selfcheck) {
                const uint8_t* c = (const uint8_t*)index->getDataByInternalId(lab2int[x]) + dl * 4;
                if (f != code->fmt) { alt.pack(x, f, row.data()); c = row.data(); }
                double mq = alt.cen[c[1]], qq = alt.eta / mq;
                for (int k = 8, kmax = std::max(256, int(alt.ks.back())); k <= kmax; k++) {   // codes whose knots reach k = 500
                    auto at = alt.at(k);
                    double r, r0 = alt(x, at);
                    int which;
                    if (at.head) { r = std::exp(alt.headg(c, k) * qq); which = 0; if (alt.headg(c, k) != alt.hd[x * (alt.KH - 7) + k - 8]) throw std::runtime_error("head integer mismatch"); }
                    else { int32_t ha, hb; alt.tail2(c, at.j - alt.j0, ha, hb); r = Code::interp(ha * qq, hb * qq, mq, at.s); which = 1 + f; }
                    dev[which] = std::max(dev[which], std::abs(r - r0) / r0);
                    if (std::abs(r - r0) > 1e-9 * r0) throw std::runtime_error("block decode differs from the array decode (format " + std::to_string(f) + ", k " + std::to_string(k) + ")");
                    nchk += f == code->fmt || !at.head;
                }
            }
        }
        std::cout << "selfcheck: " << nchk << " decodes ok; max rel dev head " << std::scientific << dev[0] << " tail U " << dev[1] << " P1 " << dev[2]
                  << " P2 " << dev[3] << std::defaultfloat << " (index format " << code->fmt << ", KH " << code->KH << ")" << std::endl;
    }
    // membership of an evaluated node from its lifted distance D: d^2 = D - |e|^2 against the radius, exact d within float32 error.
    // Code filter: r_k lies between the bracketing knots' radii, so d^2 above exp(2 max(A, B)) rejects with one exp.
    // Before that, without touching the code bytes: R2 - |e|^2 is the reference radius squared (R2 >= every |e|^2), and
    // rho = max_x r_k(x)^2 / (R2 - |e(x)|^2), computed per k over all points, bounds r_k(x)^2 <= rho (R2 - |e(x)|^2) exactly.
    double R2 = 0, rho = 0;
    if (code) {
        auto a32 = code->at(32);
        for (size_t x = 0; x < n; x++) {
            const float* v = (const float*)index->getDataByInternalId(lab2int[x]);
            double r = (*code)(x, a32);
            R2 = std::max(R2, double(v[d]) * v[d] + double(v[d + 1]) * v[d + 1] + r * r);
        }
    }
    if (code && !bench_path.empty()) {  // ns per head decode (k = KH), per tail decode (knots of k = 256 and 100) in U, P1, P2, per distance
        using HC = std::chrono::high_resolution_clock;
        const size_t R = 2000000;
        std::mt19937_64 rng(11);
        std::vector<size_t> hot(64), cold(1 << 20);
        for (auto& t : hot) t = rng() % n;
        for (auto& t : cold) t = rng() % n;
        std::ofstream o(bench_path);
        o << std::setprecision(6) << "{\"n\": " << n << ", \"d\": " << d << ", \"KH\": " << code->KH << ", \"index_format\": " << code->fmt
          << ", \"dist_ns\": {\"lifted_hot\": " << dns[0][0] << ", \"lifted_cold\": " << dns[0][1] << ", \"plain_hot\": " << dns[1][0] << ", \"plain_cold\": " << dns[1][1] << "}";
        double sink = 0;
        auto run = [&](const char* what, const std::vector<uint8_t>& rows, size_t RB, auto&& fn) {
            double ns[2];
            for (int s_ = 0; s_ < 2; s_++) {
                auto b = HC::now();
                for (size_t i = 0; i < R; i++) sink += fn(rows.data() + (s_ ? cold[i & (cold.size() - 1)] : hot[i & 63]) * RB);
                ns[s_] = std::chrono::duration<double, std::nano>(HC::now() - b).count() / double(R);
            }
            o << ", \"" << what << "\": {\"hot\": " << ns[0] << ", \"cold\": " << ns[1] << "}";
            std::cout << "bench " << what << ": hot " << std::setprecision(2) << ns[0] << " ns cold " << ns[1] << " ns" << std::endl;
        };
        for (int f = 0; f < 3; f++) {  // rows of every format in their own array (the index holds one); same widths rule as the self-check
            Code alt = *code;
            if (f != code->fmt) {
                alt.fmt = f; alt.lo.clear(); alt.w.clear();
                try { alt.derive_widths(n); } catch (const std::exception& e) { std::cout << "bench: tail format " << f << " skipped (" << e.what() << ")" << std::endl; continue; }
                alt.lop.assign(alt.Jt, 0);
                for (size_t i = 1; i < alt.Jt; i++) alt.lop[i] = alt.lop[i - 1] + alt.lo[i];
                alt.wp.assign(alt.Jt + 1, 0);
                for (size_t i = 0; i < alt.Jt; i++) alt.wp[i + 1] = alt.wp[i] + alt.w[i];
                alt.T = f == 0 ? 4 + 2 * alt.Jt : f == 1 ? 4 + alt.Jt - 1 : (size_t(alt.wp[alt.Jt]) + 7) / 8;
                alt.R = 2 + alt.T + alt.H;
            }
            const size_t RB = alt.R;
            std::vector<uint8_t> rows(n * RB + 8, 0);
            for (size_t x = 0; x < n; x++) alt.pack(x, f, rows.data() + x * RB);
            o << ", \"row_bytes_" << "UP"[std::min(f, 1)] << (f ? std::to_string(f) : "") << "\": " << RB;
            for (int k : {256, 100}) {
                if (k <= alt.KH) continue;
                auto at = alt.at(k);
                std::string what = std::string("tail_") + "UP"[std::min(f, 1)] + (f ? std::to_string(f) : "") + "_k" + std::to_string(k);
                run(what.c_str(), rows, RB, [&](const uint8_t* c) { int32_t ha, hb; alt.tail2(c, at.j - alt.j0, ha, hb); double qq = alt.eta / alt.cen[c[1]]; return Code::interp(ha * qq, hb * qq, alt.cen[c[1]], at.s); });
                run((what + "_knots").c_str(), rows, RB, [&](const uint8_t* c) { int32_t ha, hb; alt.tail2(c, at.j - alt.j0, ha, hb); return double(ha + hb); });  // without the interpolation (exp, log, exp)
            }
            if (f == code->fmt && alt.KH) {
                run("head_kKH", rows, RB, [&](const uint8_t* c) { return std::exp(alt.headg(c, alt.KH) * (alt.eta / alt.cen[c[1]])); });
                run("head_k10", rows, RB, [&](const uint8_t* c) { return std::exp(alt.headg(c, 10) * (alt.eta / alt.cen[c[1]])); });
                run("head_kKH_knots", rows, RB, [&](const uint8_t* c) { return double(alt.headg(c, alt.KH)); });
            }
        }
        o << ", \"sink\": " << sink << "}\n";
        std::cout << "decode bench written to " << bench_path << std::endl;
    }
    auto member = [&](tableint id, float D, const float* q, const double* colk, const Code::At& at, size_t& rech) {
        const float* v = (const float*)index->getDataByInternalId(id);
        double zz = double(v[d]) * v[d] + double(v[d + 1]) * v[d + 1];
        double d2 = double(D) - zz, tol = 2e-6 * double(D), r;
        if (colk) {
            r = colk[index->getExternalLabel(id)] * (1 + 1e-6);
        } else {
            if (d2 - tol > rho * (R2 - zz)) return false;
            if (at.head) {
                r = headr(v, at.k);
            } else if (at.L) {
                r = fastr(v, at);
            } else if (at.low) {
                r = lowr(v, id, at);
            } else {
                double A, B, mq;
                knots(v, at, A, B, mq);
                if (d2 > std::exp(2 * std::max(A, B)) * (1 + 1e-9) + tol) return false;
                r = std::exp(A + std::log((1 - at.s) + at.s * std::exp(mq * (B - A))) / mq);
            }
        }
        double t2 = r * r;
        if (d2 <= t2 - tol) return true;
        if (d2 > t2 + tol) return false;
        ++rech;
        return double(xdist(q, v, xparam)) <= t2;
    };
    // k-key: search priority d^2 - r_k(x)^2 with r_k decoded (or the column) for every evaluated node, in place of
    // the lifted distance d^2 - r_ref(x)^2 + R^2: the exact membership order at the asked k, from the same graph. Order kk:
    // 0 lifted D, 1 k-key, 2 plain d^2. o2 >= 0: the key in a second order as well (s2, for the continuation).
    auto score = [&](tableint id, float D, const float* q, const double* colk, const Code::At& at, size_t& rech, int kk, bool& mem,
                     int o2, float& s2) {
        const float* v = (const float*)index->getDataByInternalId(id);
        double zz = double(v[d]) * v[d] + double(v[d + 1]) * v[d + 1];
        double d2 = double(D) - zz, tol = 2e-6 * double(D), r;
        if (kk != 1 && o2 != 1) {
            mem = member(id, D, q, colk, at, rech);
            s2 = o2 == 2 ? float(d2) : D;
            return kk == 2 ? float(d2) : D;
        }
        if (colk) {
            r = colk[index->getExternalLabel(id)] * (1 + 1e-6);
        } else if (at.head) {
            r = headr(v, at.k);
        } else if (at.L) {
            r = fastr(v, at);
        } else if (at.low) {
            r = lowr(v, id, at);
        } else {
            double A, B, mq;
            knots(v, at, A, B, mq);
            r = std::exp(A + std::log((1 - at.s) + at.s * std::exp(mq * (B - A))) / mq);
        }
        double t2 = r * r;
        if (d2 <= t2 - tol) mem = true;
        else if (d2 > t2 + tol) mem = false;
        else { ++rech; mem = double(xdist(q, v, xparam)) <= t2; }
        auto key = [&](int o) { return o == 1 ? float(d2 - t2) : o == 2 ? float(d2) : D; };
        s2 = key(o2);
        return key(kk);
    };
    static thread_local float desc_d = 0;  // the counting passes run queries on OpenMP threads; these per-query buffers are per thread
    auto descend = [&](const float* q) {  // searchKnn's greedy descent to level 0 (desc_d: lifted distance of the result)
        tableint cur = index->enterpoint_node_;
        float curd = index->fstdistfunc_(q, index->getDataByInternalId(cur), index->dist_func_param_);
        for (int level = index->maxlevel_; level > 0; level--) {
            bool changed = true;
            while (changed) {
                changed = false;
                auto* data = (unsigned int*)index->get_linklist(cur, level);
                int size = index->getListCount(data);
                auto* datal = (tableint*)(data + 1);
                for (int i = 0; i < size; i++) {
                    float dd = index->fstdistfunc_(q, index->getDataByInternalId(datal[i]), index->dist_func_param_);
                    if (dd < curd) { curd = dd; cur = datal[i]; changed = true; }
                }
            }
        }
        desc_d = curd;
        return cur;
    };
    // top-m by lifted distance (base layer at ef = max(m, 16)), then the filter
    auto query_one = [&](const float* q, size_t m, const double* colk, const Code::At& at, std::vector<labeltype>& out) {
        auto top = index->searchBaseLayerST<true>(descend(q), q, std::max(index->ef_, m));
        while (top.size() > m) top.pop();
        out.clear();
        size_t rech = 0;
        for (; !top.empty(); top.pop())
            if (member(top.top().second, top.top().first, q, colk, at, rech)) out.push_back(index->getExternalLabel(top.top().second));
        return rech;
    };
    // best-first in lifted distance, every evaluated node tested, stop after `pat` pops in a row without a new member
    using DI = std::pair<float, tableint>;
    static thread_local std::priority_queue<DI, std::vector<DI>, std::greater<DI>> cand;
    auto query_bf = [&](const float* q, size_t pat, const tableint* pdl, size_t P, const double* colk, const Code::At& at,
                        std::vector<labeltype>& out, size_t& pops, int kk) {
        auto* vl = index->visited_list_pool_->getFreeVisitedList();
        auto* mass = vl->mass;
        auto tag = vl->curV;
        cand = {};
        out.clear();
        size_t rech = 0;
        auto visit = [&](tableint id) {
            mass[id] = tag;
            float D = index->fstdistfunc_(q, index->getDataByInternalId(id), index->dist_func_param_), s2;
            bool mem;
            cand.emplace(score(id, D, q, colk, at, rech, kk, mem, -1, s2), id);
            if (!mem) return false;
            out.push_back(index->getExternalLabel(id));
            return true;
        };
        visit(descend(q));
        size_t since = 0, np = 0;
        while (!cand.empty() && since < pat && np < bfcap) {
            tableint c = cand.top().second;
            cand.pop();
            ++np;
            bool found = false;
            auto* data = (unsigned int*)index->get_linklist0(c);
            size_t size = index->getListCount(data);
            auto* nb = (tableint*)(data + 1);
            const tableint* py = P ? pdl + c * pdw : nullptr;
            if (py) __builtin_prefetch(py);
            for (size_t j = 0; j < size; j++) {  // prefetch the next block as searchBaseLayerST does
                if (j + 1 < size) __builtin_prefetch(index->getDataByInternalId(nb[j + 1]));
                if (mass[nb[j]] != tag) found |= visit(nb[j]);
            }
            for (size_t j = 0; j < P && py[j] != NONE; j++) {
                if (j + 1 < P && py[j + 1] != NONE) __builtin_prefetch(index->getDataByInternalId(py[j + 1]));
                if (mass[py[j]] != tag) found |= visit(py[j]);
            }
            since = found ? 0 : since + 1;
        }
        index->visited_list_pool_->releaseVisitedList(vl);
        pops += np;
        return rech;
    };

    // seeded lists: beam at ef = E in lifted distance, every evaluated node tested, then P entries of the L closest nodes' lists.
    // pdl == nullptr with P2 > 0: continuation edges from the seeded list itself (first P2 entries of the popped node's list).
    // phn / phm: distance computations (in a counting pass) and members found per phase: beam, lists, continuation.
    static thread_local std::priority_queue<DI> beam;
    static thread_local std::vector<DI> seeds, hk;
    static thread_local size_t phn[3] = {0, 0, 0}, phm[3] = {0, 0, 0}, qph[3] = {0, 0, 0};  // qph: the last query's phases
    auto query_sl = [&](const float* q, size_t E, size_t L, const CSR& lst, size_t P, const double* colk, const Code::At& at,
                        std::vector<labeltype>& out, int kk, const tableint* pdl, size_t P2, size_t pat, int kk2, size_t& pops) {
        auto* vl = index->visited_list_pool_->getFreeVisitedList();
        auto* mass = vl->mass;
        auto tag = vl->curV;
        cand = {};
        beam = {};
        hk.clear();
        out.clear();
        size_t rech = 0, n0 = ndc::count;
        auto test = [&](tableint id, float D) {  // priority in order kk; members go to out; every node to hk in order kk2
            bool mem;
            float s2, s = score(id, D, q, colk, at, rech, kk, mem, pat ? kk2 : -1, s2);
            if (mem) out.push_back(index->getExternalLabel(id));
            if (pat) hk.emplace_back(s2, id);
            return s;
        };
        tableint ep = descend(q);
        mass[ep] = tag;
        float s0 = test(ep, desc_d);
        cand.emplace(s0, ep);
        beam.emplace(s0, ep);
        while (!cand.empty()) {
            auto [Dc, c] = cand.top();
            if (Dc > beam.top().first && beam.size() >= E) break;
            cand.pop();
            auto* data = (unsigned int*)index->get_linklist0(c);
            size_t size = index->getListCount(data);
            auto* nb = (tableint*)(data + 1);
            for (size_t j = 0; j < size; j++) {
                if (j + 1 < size) __builtin_prefetch(index->getDataByInternalId(nb[j + 1]));
                tableint y = nb[j];
                if (mass[y] == tag) continue;
                mass[y] = tag;
                float s = test(y, index->fstdistfunc_(q, index->getDataByInternalId(y), index->dist_func_param_));
                if (beam.size() < E || s < beam.top().first) {
                    cand.emplace(s, y);
                    beam.emplace(s, y);
                    if (beam.size() > E) beam.pop();
                }
            }
        }
        size_t n1 = ndc::count + rech, m1 = out.size();
        phn[0] += qph[0] = n1 - n0;
        phm[0] += m1;
        seeds.clear();
        for (; !beam.empty(); beam.pop()) seeds.push_back(beam.top());
        std::reverse(seeds.begin(), seeds.end());  // ascending key
        if (seeds.size() > L) seeds.resize(L);
        for (auto& [Ds, y] : seeds) {
            uint64_t b = lst.off[y], e = std::min<uint64_t>(lst.off[y + 1], b + P);
            for (uint64_t j = b; j < e; j++) {
                if (j + 1 < e) __builtin_prefetch(index->getDataByInternalId(lst.ids[j + 1]));
                tableint x = lst.ids[j];
                if (mass[x] == tag) continue;
                mass[x] = tag;
                test(x, index->fstdistfunc_(q, index->getDataByInternalId(x), index->dist_func_param_));
            }
        }
        size_t n2 = ndc::count + rech, m2 = out.size();
        phn[1] += qph[1] = n2 - n1;
        phm[1] += m2 - m1;
        if (pat) {  // continuation: best-first over everything evaluated, in order kk2, as query_bf
            std::make_heap(hk.begin(), hk.end(), std::greater<DI>());
            auto visit = [&](tableint y) {
                mass[y] = tag;
                float D = index->fstdistfunc_(q, index->getDataByInternalId(y), index->dist_func_param_), s2;
                bool mem;
                hk.emplace_back(score(y, D, q, colk, at, rech, kk2, mem, -1, s2), y);
                std::push_heap(hk.begin(), hk.end(), std::greater<DI>());
                if (mem) out.push_back(index->getExternalLabel(y));
                return mem;
            };
            size_t since = 0;
            while (!hk.empty() && since < pat) {
                std::pop_heap(hk.begin(), hk.end(), std::greater<DI>());
                tableint c = hk.back().second;
                hk.pop_back();
                ++pops;
                bool found = false;
                auto* data = (unsigned int*)index->get_linklist0(c);
                size_t size = index->getListCount(data);
                auto* nb = (tableint*)(data + 1);
                const tableint* py = nullptr;
                size_t np2 = 0;
                if (P2 && !pdl) { py = lst.ids.data() + lst.off[c]; np2 = std::min<uint64_t>(P2, lst.off[c + 1] - lst.off[c]); }
                else if (P2) { py = pdl + c * pdw; np2 = P2; }
                if (py) __builtin_prefetch(py);
                for (size_t j = 0; j < size; j++) {
                    if (j + 1 < size) __builtin_prefetch(index->getDataByInternalId(nb[j + 1]));
                    if (mass[nb[j]] != tag) found |= visit(nb[j]);
                }
                for (size_t j = 0; j < np2 && py[j] != NONE; j++) {
                    if (j + 1 < np2 && py[j + 1] != NONE) __builtin_prefetch(index->getDataByInternalId(py[j + 1]));
                    if (mass[py[j]] != tag) found |= visit(py[j]);
                }
                since = found ? 0 : since + 1;
            }
        }
        phn[2] += qph[2] = ndc::count + rech - n2;
        phm[2] += out.size() - m2;
        index->visited_list_pool_->releaseVisitedList(vl);
        return rech;
    };

    std::map<std::string, std::map<std::string, std::map<int, Stats>>> runs, explore;  // k -> key -> grid value
    const size_t nqx = !cells_path.empty() ? 0 : (explore_nq || count_only) ? std::min(explore_nq ? explore_nq : nq, nq) : 0;
    if (cthreads <= 0) cthreads = threads;
    std::string stage = "start";

    // one run configuration: filter f, fixed-m (grid = m) or best-first (grid = patience) with P edges of list kp
    struct Cfg {
        std::string key, f; bool bf; size_t kp, P; std::vector<size_t> grid; bool sl = false; size_t E = 0, L = 0; int kk = 0;
        size_t P2 = 0, pat = 0; int kk2 = 0; bool own = false; std::string fam;
    };
    std::vector<Cfg> cfgs;
    auto key_of = [&](const std::string& f) { return f == "col" ? name : name + ":" + f; };
    auto nums = [](const std::vector<std::string>& v) { std::vector<size_t> o; for (auto& x : v) o.push_back(std::stoul(x)); return o; };
    auto kks = nums(split(kk_str));  // 0: lifted distance order, 1: k-key order (key suffix ":kk"), 2: plain distance (":pl")
    auto sfx = [](size_t kk) { return std::string(kk == 1 ? ":kk" : kk == 2 ? ":pl" : ""); };
    for (auto& f : filters) {
        if (fixed) cfgs.push_back({key_of(f), f, false, 0, 0, nums(ms)});
        if (pats.empty()) continue;
        for (size_t kk : kks) {
            cfgs.push_back({key_of(f) + ":bf" + sfx(kk), f, true, 0, 0, nums(pats), false, 0, 0, int(kk)});
            for (size_t i = 0; i < kpds.size(); i++)
                for (auto& p : pdps) cfgs.push_back({key_of(f) + ":bf_pd" + p + "k" + kpds[i] + sfx(kk), f, true, i, std::stoul(p), nums(pats), false, 0, 0, int(kk)});
        }
    }
    // seeded-list configurations: the cross product of --slkpd, --sle, --sll, --slcont, --slck, or the explicit list --slcfg
    // ("<kpd>e<E>l<L>[c|o<P2>p<PAT>[kk]][@pl|@D|@kk]", e.g. 256e16l3o32p8@pl; every k_pd among --slkpd; c: edges of the --pd
    // list, o: of the seeded list itself; @: navigation order of this entry, else --slkey)
    struct SL { size_t i, E, L, P2, pat; int kk2; std::string ct; bool own; int nav; };
    std::vector<SL> sls;
    if (!slcfg_str.empty()) {
        for (auto& t : split(slcfg_str)) {
            size_t kp, E, L, P2 = 0, pat = 0;
            int nav = -1;
            std::string b = t;
            if (auto a = t.find('@'); a != std::string::npos) {
                std::string nv = t.substr(a + 1);
                b = t.substr(0, a);
                if (nv == "pl") nav = 2; else if (nv == "kk") nav = 1; else if (nv == "D") nav = 0; else throw std::runtime_error("slcfg: " + t);
            }
            if (sscanf(b.c_str(), "%zue%zul%zu", &kp, &E, &L) != 3) throw std::runtime_error("slcfg: " + t);
            auto c = b.find_first_of("co");
            bool own = c != std::string::npos && b[c] == 'o';
            if (c != std::string::npos && sscanf(b.c_str() + c + 1, "%zup%zu", &P2, &pat) != 2) throw std::runtime_error("slcfg: " + t);
            auto it = std::find(slks.begin(), slks.end(), std::to_string(kp));
            if (it == slks.end()) throw std::runtime_error("slcfg k_pd not in --slkpd: " + t);
            int kk2 = b.size() > 2 && b.compare(b.size() - 2, 2, "kk") == 0 ? 1 : pat && b.size() > 2 && b.compare(b.size() - 2, 2, "pl") == 0 ? 2 : 0;
            sls.push_back({size_t(it - slks.begin()), E, L, P2, pat, kk2, pat ? std::to_string(P2) + "p" + std::to_string(pat) : "", own, nav});
        }
    } else {
        auto conts = split(slc_str);  // "[o]P2pPAT"; none given: no continuation
        if (conts.empty()) conts.push_back("0");
        auto ck = nums(split(slck_str));
        for (size_t i = 0; i < slks.size(); i++)
            for (size_t E : nums(split(sle_str)))
                for (size_t L : nums(split(sll_str)))
                    for (auto& ct0 : conts)
                        for (size_t kk2 : ck) {
                            bool own = ct0[0] == 'o';
                            std::string ct = own ? ct0.substr(1) : ct0;
                            auto p = ct.find('p');
                            size_t P2 = std::stoul(ct.substr(0, p)), pat = p == std::string::npos ? 0 : std::stoul(ct.substr(p + 1));
                            if (!pat && kk2 != ck[0]) continue;
                            sls.push_back({i, E, L, P2, pat, int(kk2), pat ? ct : "", own, -1});
                        }
    }
    for (auto& t : sls)
        if (t.P2 && !t.own && (kpds.empty() || t.P2 > pdw)) throw std::runtime_error("continuation P2 needs --pd lists of width >= P2");
    auto slkeys = slkey_str.empty() ? kks : nums(split(slkey_str));
    for (auto& f : filters)
        for (auto& t : sls)
            for (size_t kk : t.nav >= 0 ? std::vector<size_t>{size_t(t.nav)} : slkeys) {
                std::string cs = t.pat ? std::string("_") + (t.own ? "o" : "c") + t.ct + (t.kk2 == 2 ? "pl" : t.kk2 ? "kk" : "D") : "";
                cfgs.push_back({key_of(f) + ":sl_k" + slks[t.i] + "_e" + std::to_string(t.E) + "_l" + std::to_string(t.L) + cs + sfx(kk),
                                f, false, t.i, 0, nums(split(slp_str)), true, t.E, t.L, int(kk), t.P2, t.pat, t.kk2, t.own});
            }
    for (auto& c : cfgs)  // family: the selection takes its timed cells per family, so every family gets a timed frontier
        c.fam = c.sl ? std::string("sl") + (c.kk == 2 ? " pl" : c.kk == 1 ? " kk" : " D") + (c.pat ? std::string(c.own ? " +o" : " +c") + (c.kk2 == 2 ? "pl" : "") : "")
                     : c.bf ? std::string(c.P ? "bf_pd" : "bf") + sfx(c.kk) : "fixed";
    {
        std::map<std::string, size_t> nf;
        for (auto& c : cfgs) nf[c.fam] += c.grid.size();
        std::cout << "configurations: " << cfgs.size() << ", cells per k:";
        for (auto& [f, c] : nf) std::cout << " " << f << " " << c << ";";
        std::cout << std::endl;
    }

    using HRC = std::chrono::high_resolution_clock;
    std::vector<std::vector<labeltype>> res(nq);
    std::vector<double> tms(nq);
    // per k: truth, knot position, ratio gate (outside every timed pass)
    std::vector<RknnGroundtruth> gts;
    std::vector<Code::At> ats;
    std::vector<std::array<double, 256>> ltabs;  // --fast_tail tables, one per k (reserved: At::L points into it)
    ltabs.reserve(ks.size());
    std::vector<double> rhos;
    std::vector<std::array<double, 4>> gtst;  // truth per k: total, mean, max, share of queries with an empty answer
    for (auto& ks_ : ks) {
        int k = std::stoi(ks_);
        gts.push_back(load_rknn_groundtruth(with_k(gt_pat, k)));
        auto& gt = gts.back();
        if (gt.nq != nq) throw std::runtime_error("groundtruth nq != queries");
        double mx = 0, em = 0;
        for (size_t q = 0; q < nq; q++) { mx = std::max(mx, double(gt.count(q))); em += gt.count(q) == 0; }
        gtst.push_back({double(gt.total()), double(gt.total()) / double(nq), mx, em / double(nq)});
        std::cout << "k=" << k << ": truth total=" << gt.total() << " mean " << std::setprecision(2) << gtst.back()[1] << " max " << mx
                  << " empty " << std::setprecision(4) << gtst.back()[3] << std::endl;
        ats.push_back(code ? code->at(k) : Code::At{1, 0.0, k, false});
        const bool low = !lowk.empty() && k < 8;
        if (low) ats.back() = Code::At{1, 0.0, k, false, nullptr, lowk.data() + (k - 1)};
        if (fast_tail && code && code->fmt == 1 && !ats.back().head && !low) {
            auto& a = ats.back();
            auto& T = ltabs.emplace_back();
            int lo = code->lo[a.j - code->j0];
            for (int v = 0; v < 256; v++) T[v] = std::log((1 - a.s) + a.s * std::exp(code->eta * double(v + lo)));
            a.L = T.data();
        }
        double rk = 0;
        if (low) {  // the same bound from the stored radii (every filter: the col cells take the code path at this k)
            for (size_t x = 0; x < n; x++) {
                const float* v = (const float*)index->getDataByInternalId(lab2int[x]);
                double r = lowr(v, lab2int[x], ats.back());
                rk = std::max(rk, r * r / (R2 - (double(v[d]) * v[d] + double(v[d + 1]) * v[d + 1])));
            }
            rk *= 1 + 1e-9;
            std::cout << "k=" << k << ": rho " << std::setprecision(4) << rk << " (stored r_k, --lowk)" << std::endl;
        } else if (code_filter) {  // not with --rows: the array decode has no value at k below 8
            for (size_t x = 0; x < n; x++) {
                const float* v = (const float*)index->getDataByInternalId(lab2int[x]);
                double r = (*code)(x, ats.back());
                rk = std::max(rk, r * r / (R2 - (double(v[d]) * v[d] + double(v[d + 1]) * v[d + 1])));
            }
            rk *= 1 + 1e-9;
            std::cout << "k=" << k << ": rho " << std::setprecision(4) << rk << " (r_k^2 <= rho r_ref^2)" << std::endl;
        }
        rhos.push_back(rk);
    }

    // per k the timed cells (configuration index, grid value); per-query records file
    std::vector<std::vector<std::pair<size_t, size_t>>> sel(ks.size());
    std::string pq_path = out_path.substr(0, out_path.rfind(".json")) + "_pq.bin";
    auto jarr = [](std::ostream& o, const double* a, size_t m) { o << "["; for (size_t i = 0; i < m; i++) o << (i ? ", " : "") << a[i]; o << "]"; };
    auto write_json = [&]() {
        std::ofstream o(out_path + ".part");
        o << std::setprecision(10) << "{\"meta\": {\"" << name << "\": {\"build_s\": " << build_s << ", \"index_B_pt\": " << index_bpt
          << "}, \"M\": " << M << ", \"efC\": " << efC << ", \"rounds\": " << rounds << ", \"impl\": \"cpp\", \"code_in_index_B_pt\": " << cbytes << ", \"codes_B_pt\": {";
        if (code) o << "\"" << code_name << "\": " << code->bits / 8;
        o << "}, \"code_layout\": {";
        if (code) o << "\"format\": " << code->fmt << ", \"KH\": " << code->KH << ", \"j0\": " << code->j0 << ", \"row_bytes\": " << code->R
                    << ", \"tail_bytes\": " << code->T << ", \"head_bytes\": " << code->H << ", \"stored_knots\": " << code->Jt;
        o << "}, \"pd_B_pt\": {";
        bool fp = true;
        for (auto& kp : kpds)
            for (auto& p : pdps) { o << (fp ? "" : ", ") << "\"bf_pd" << p << "k" << kp << "\": " << 4 * std::stoul(p); fp = false; }
        for (size_t i = 0; i < slks.size(); i++) { o << (fp ? "" : ", ") << "\"sl_k" << slks[i] << "\": " << pdc[i].bpt; fp = false; }
        o << "}}, \"env\": {\"stage\": \"" << stage << "\", \"n\": " << n << ", \"d\": " << d << ", \"nq\": " << nq << ", \"explore_nq\": " << nqx
          << ", \"select\": " << select_n << ", \"targets\": \"" << targets_str << "\", \"graph_loaded\": " << loaded << ", \"build_threads\": "
          << build_threads << ", \"count_threads\": " << cthreads << ", \"build_extra\": \"" << bextra_path << "\", \"cells_from\": \"" << cells_path << "\"" << ", \"fast_tail\": " << fast_tail << ", \"graph_max_level\": " << index->maxlevel_ << ", \"graph_upper_nodes\": " << lvl_nodes
          << ", \"graph_deg0_mean\": " << double(deg0) / double(n) << ", \"pin\": " << pin << ", \"timer_pair_ns\": " << clock_ns
          << ", \"dist_ns\": {\"lifted_hot\": " << dns[0][0] << ", \"lifted_cold\": " << dns[0][1] << ", \"plain_hot\": " << dns[1][0]
          << ", \"plain_cold\": " << dns[1][1] << "}, \"R2\": " << R2 << ", \"truth\": {";
        for (size_t ki = 0; ki < ks.size() && ki < gtst.size(); ki++)
            o << (ki ? ", " : "") << "\"" << ks[ki] << "\": {\"total\": " << gtst[ki][0] << ", \"mean\": " << gtst[ki][1] << ", \"max\": "
              << gtst[ki][2] << ", \"empty\": " << gtst[ki][3] << ", \"rho\": " << rhos[ki] << "}";
        o << "}}, \"families\": {";
        for (size_t i = 0; i < cfgs.size(); i++) o << (i ? ", " : "") << "\"" << cfgs[i].key << "\": \"" << cfgs[i].fam << "\"";
        o << "}, \"runs\": {";
        bool fk = true;
        for (auto& [k, keys] : runs) {
            o << (fk ? "" : ", ") << "\"" << k << "\": {";
            fk = false;
            bool fn = true;
            for (auto& [key, mm] : keys) {
                o << (fn ? "" : ", ") << "\"" << key << "\": {";
                fn = false;
                bool fm = true;
                for (auto& [m, s] : mm) {
                    o << (fm ? "" : ", ") << "\"" << m << "\": {\"macro_recall\": " << s.recall << ", \"ms_mean\": " << s.mean
                      << ", \"ms_p50\": " << s.p50 << ", \"ms_p95\": " << s.p95 << ", \"ms_p99\": " << s.p99 << ", \"returned\": "
                      << s.returned << ", \"verified\": 0, \"rechecked\": " << s.rechecked << ", \"ndc\": " << s.ndc << ", \"pops\": " << s.pops
                      << ", \"ndc_p50\": " << s.ndc50 << ", \"ndc_p95\": " << s.ndc95 << ", \"ndc_p99\": " << s.ndc99
                      << ", \"micro_recall\": " << s.rec.micro << ", \"recall_full_frac\": " << s.rec.full << ", \"recall_p1\": " << s.rec.p1
                      << ", \"recall_p5\": " << s.rec.p5 << ", \"recall_min\": " << s.rec.min << ", \"recall_ok\": " << s.recall_ok
                      << ", \"det_mismatch\": " << s.det_mismatch << ", \"cnt_mismatch\": " << s.cnt_mismatch << ", \"ph_ndc\": ";
                    jarr(o, s.ph_ndc, 3);
                    o << ", \"ph_mem\": ";
                    jarr(o, s.ph_mem, 3);
                    o << ", \"rounds_ms\": ";
                    jarr(o, s.rmeans.data(), s.rmeans.size());
                    o << ", \"rounds_cpu_wall\": ";
                    jarr(o, s.rcpu.data(), s.rcpu.size());
                    o << ", \"rounds_foreign_cpus\": ";
                    jarr(o, s.rforeign.data(), s.rforeign.size());
                    o << ", \"rounds_ivcsw\": [";
                    for (size_t i = 0; i < s.rivcsw.size(); i++) o << (i ? ", " : "") << s.rivcsw[i];
                    o << "]";
                    o << "}";
                    fm = false;
                }
                o << "}";
            }
            o << "}";
        }
        o << "}, \"explore\": {";
        fk = true;
        for (auto& [k, keys] : explore) {
            o << (fk ? "" : ", ") << "\"" << k << "\": {";
            fk = false;
            bool fn = true;
            for (auto& [key, mm] : keys) {
                o << (fn ? "" : ", ") << "\"" << key << "\": {";
                fn = false;
                bool fm = true;
                for (auto& [m, s] : mm) {
                    o << (fm ? "" : ", ") << "\"" << m << "\": {\"r\": " << s.recall << ", \"ndc\": " << s.ndc << ", \"ndc95\": " << s.ndc95
                      << ", \"pops\": " << s.pops << ", \"ret\": " << s.returned << ", \"micro\": " << s.rec.micro << ", \"full\": " << s.rec.full
                      << ", \"p5\": " << s.rec.p5 << ", \"ph_ndc\": ";
                    jarr(o, s.ph_ndc, 3);
                    o << ", \"ph_mem\": ";
                    jarr(o, s.ph_mem, 3);
                    o << "}";
                    fm = false;
                }
                o << "}";
            }
            o << "}";
        }
        o << "}, \"selected\": {";
        for (size_t ki = 0; ki < ks.size(); ki++) {
            o << (ki ? ", " : "") << "\"" << ks[ki] << "\": [";
            for (size_t j = 0; j < sel[ki].size(); j++) o << (j ? ", " : "") << "\"" << cfgs[sel[ki][j].first].key << "|" << sel[ki][j].second << "\"";
            o << "]";
        }
        o << "}, \"pq\": {\"file\": \"" << std::filesystem::path(pq_path).filename().string() << "\", \"nq\": " << nq
          << ", \"record\": \"f32 ms (best round), u32 ndc, f32 recall (-1: empty truth), u32 returned; cells in the order of selected, k as in ks\"}, "
          << "\"pqc\": {\"file\": \"" << std::filesystem::path(out_path.substr(0, out_path.rfind(".json")) + "_pqc.bin").filename().string()
          << "\", \"cells\": \"" << std::filesystem::path(out_path.substr(0, out_path.rfind(".json")) + "_cells.csv").filename().string()
          << "\", \"record\": \"u32 cell, u32 q, f32 recall (-1: empty truth), f32 precision (-1: nothing returned), u32 returned, u32 truth, u32 ndc, u32 ndc_nav, u32 ndc_list, u32 ndc_cont, u32 pops, f32 ms (-1: untimed); 48 B, every counted cell, cells in _cells.csv\"}}\n";
        o.close();
        std::filesystem::rename(out_path + ".part", out_path);
    };

    auto pass = [&](size_t ki, const Cfg& c, size_t g, size_t& rech, size_t& pops, bool timed, size_t nqp, uint32_t* ndq, uint32_t* ph, uint32_t* popq) {
        const double* cp = c.f == "col" && !ats[ki].low ? col[std::stoi(ks[ki])].data() : nullptr;
        const tableint* pdl = c.P ? pd[c.kp].data() : nullptr;
        const tableint* cpd = c.P2 && !c.own ? pd[0].data() : nullptr;
        const Code::At& at = ats[ki];
        rho = rhos[ki];
        if (!c.bf && !c.sl) index->setEf(std::max<size_t>(g, 16));
        if (!timed) {
            // counting pass on OpenMP threads, one query per iteration; the per-query search state (visited list, heaps, phase
            // counters, ndc::count) is per thread, the per-query outputs (res, ndq, ph, popq) are indexed by q, the totals are reduced
            size_t ph_tot[3] = {0, 0, 0}, phm_tot[3] = {0, 0, 0};
#pragma omp parallel num_threads(cthreads)
            {
                std::fill(phn, phn + 3, 0);
                std::fill(phm, phm + 3, 0);
                size_t rech_t = 0, pops_t = 0;
#pragma omp for schedule(dynamic, 4)
                for (size_t q = 0; q < nqp; q++) {
                    size_t c0 = ndc::count, p0 = pops_t;
                    size_t r = c.sl ? query_sl(ql.data() + q * dl, c.E, c.L, pdc[c.kp], g, cp, at, res[q], c.kk, cpd, c.P2, c.pat, c.kk2, pops_t)
                             : c.bf ? query_bf(ql.data() + q * dl, g, pdl, c.P, cp, at, res[q], pops_t, c.kk) : query_one(ql.data() + q * dl, g, cp, at, res[q]);
                    rech_t += r;
                    ndq[q] = uint32_t(ndc::count - c0 + r);
                    if (!c.sl) { qph[0] = ndq[q]; qph[1] = qph[2] = 0; }  // query_sl set qph itself (beam, lists, continuation; rechecks counted in the beam)
                    for (int i = 0; i < 3; i++) ph[3 * q + i] = uint32_t(qph[i]);
                    popq[q] = uint32_t(pops_t - p0);
                }
#pragma omp critical
                {
                    for (int i = 0; i < 3; i++) { ph_tot[i] += phn[i]; phm_tot[i] += phm[i]; }
                    rech += rech_t; pops += pops_t;
                }
            }
            std::copy(ph_tot, ph_tot + 3, phn);
            std::copy(phm_tot, phm_tot + 3, phm);
            return;
        }
        for (size_t q = 0; q < nqp; q++) {
            size_t c0 = ndc::count;
            auto ta = HRC::now();
            size_t r = c.sl ? query_sl(ql.data() + q * dl, c.E, c.L, pdc[c.kp], g, cp, at, res[q], c.kk, cpd, c.P2, c.pat, c.kk2, pops)
                     : c.bf ? query_bf(ql.data() + q * dl, g, pdl, c.P, cp, at, res[q], pops, c.kk) : query_one(ql.data() + q * dl, g, cp, at, res[q]);
            if (timed) tms[q] = std::chrono::duration<double, std::milli>(HRC::now() - ta).count();
            rech += r;
            if (ndq) ndq[q] = uint32_t(ndc::count - c0 + r);
        }
    };
    // per-query records of every counted cell: <out>_pqc.bin, 48-byte records (u32 cell, u32 q, f32 recall, f32 precision,
    // u32 returned, u32 truth, u32 ndc, u32 ndc_nav, u32 ndc_list, u32 ndc_cont, u32 pops, f32 ms), cells listed in <out>_cells.csv
    std::ofstream pqc_f(out_path.substr(0, out_path.rfind(".json")) + "_pqc.bin", std::ios::binary);
    std::ofstream cells_f(out_path.substr(0, out_path.rfind(".json")) + "_cells.csv");
    cells_f << "cell,k,key,g,family,stage,nq\n";
    uint32_t ncell = 0;
    auto write_records = [&](size_t ki, const Cfg& c, size_t g, size_t nqp, const Stats& s, const std::vector<float>& rq,
                             const std::vector<uint32_t>& fq, const std::vector<float>* tq) {
        cells_f << ncell << "," << ks[ki] << "," << c.key << "," << g << "," << c.fam << "," << stage << "," << nqp << "\n";
        for (size_t q = 0; q < nqp; q++) {
            uint32_t ret = uint32_t(res[q].size()), tr = uint32_t(gts[ki].count(q));
            float pr = ret ? float(fq[q]) / float(ret) : -1.0f, ms = tq ? (*tq)[q] : -1.0f;
            uint32_t u[12] = {ncell, uint32_t(q), 0, 0, ret, tr, s.nd[q], s.ph[3 * q], s.ph[3 * q + 1], s.ph[3 * q + 2], s.popq[q], 0};
            std::memcpy(u + 2, &rq[q], 4); std::memcpy(u + 3, &pr, 4); std::memcpy(u + 11, &ms, 4);
            pqc_f.write((const char*)u, 48);
        }
        ++ncell;
    };
    // counting pass over the first nqp queries (ndc::dist installed): distance computations per query and per phase, recall, hashes
    auto count_cell = [&](size_t ki, const Cfg& c, size_t g, size_t nqp, Stats& s, const std::vector<float>* tq = nullptr) {
        size_t rech = 0, pops = 0, ret = 0;
        s.nd.assign(nqp, 0);
        s.ph.assign(3 * nqp, 0);
        s.popq.assign(nqp, 0);
        pass(ki, c, g, rech, pops, false, nqp, s.nd.data(), s.ph.data(), s.popq.data());
        std::vector<double> v(s.nd.begin(), s.nd.end());
        double sum = 0;
        for (double x : v) sum += x;
        std::sort(v.begin(), v.end());
        s.ndc = sum / double(nqp);
        s.ndc50 = pct(v, 0.5); s.ndc95 = pct(v, 0.95); s.ndc99 = pct(v, 0.99);
        for (int i = 0; i < 3; i++) { s.ph_ndc[i] = double(phn[i]) / double(nqp); s.ph_mem[i] = double(phm[i]) / double(nqp); }
        s.hash.resize(nqp);
        for (size_t q = 0; q < nqp; q++) { ret += res[q].size(); s.hash[q] = hash_of(res[q]); }
        std::vector<float> rq;
        std::vector<uint32_t> fq;
        s.rec = recall_of(gts[ki], res, nqp, rq, fq);
        s.recall = s.rec.macro;
        s.returned = double(ret) / double(nqp); s.rechecked = double(rech) / double(nqp); s.pops = double(pops) / double(nqp);
        write_records(ki, c, g, nqp, s, rq, fq, tq);
        s.ph.clear(); s.ph.shrink_to_fit(); s.popq.clear(); s.popq.shrink_to_fit();
    };

    // stage 1 (--explore_nq): every configuration counted on the first nqx queries, then the selection
    if (nqx) {
        stage = "explore";
        ndc::base = dist;
        index->fstdistfunc_ = ndc::dist;
        auto tw = HRC::now(), t1 = HRC::now();
        for (size_t ki = 0; ki < ks.size(); ki++) {
            for (auto& c : cfgs) {
                for (size_t g : c.grid) {
                    auto& s = explore[ks[ki]][c.key][int(g)];
                    count_cell(ki, c, g, nqx, s);
                    if (nqx < nq) { s.nd.clear(); s.hash.clear(); s.nd.shrink_to_fit(); s.hash.shrink_to_fit(); }
                    std::cout << "x k=" << ks[ki] << " " << c.key << " g=" << g << std::fixed << std::setprecision(4) << " recall " << s.recall
                              << std::setprecision(1) << " ndc " << s.ndc << " p95 " << s.ndc95 << " ph " << s.ph_ndc[0] << "/" << s.ph_ndc[1] << "/"
                              << s.ph_ndc[2] << " found " << s.ph_mem[0] << "/" << s.ph_mem[1] << "/" << s.ph_mem[2] << std::endl;
                }
                if (std::chrono::duration<double>(HRC::now() - tw).count() > 60) { write_json(); tw = HRC::now(); }
            }
            std::cout << "explore k=" << ks[ki] << " done after " << std::setprecision(0) << std::chrono::duration<double>(HRC::now() - t1).count() << "s" << std::endl;
        }
        index->fstdistfunc_ = dist;
        std::vector<double> targets;
        for (auto& t : split(targets_str)) targets.push_back(std::stod(t));
        for (size_t ki = 0; ki < ks.size(); ki++) {
            std::map<std::string, std::vector<std::tuple<double, double, size_t, size_t>>> byf;  // (ndc, recall, cfg, g)
            for (size_t ci = 0; ci < cfgs.size(); ci++)
                for (size_t g : cfgs[ci].grid) {
                    auto& s = explore[ks[ki]][cfgs[ci].key][int(g)];
                    byf[cfgs[ci].fam].emplace_back(s.ndc, s.recall, ci, g);
                }
            std::set<std::pair<size_t, size_t>> S;
            std::cout << "selected k=" << ks[ki] << ":";
            for (auto& [f, v] : byf) {
                std::sort(v.begin(), v.end());
                size_t before = S.size();
                for (double t : targets) {
                    size_t taken = 0;
                    for (auto& [nd_, r, ci, g] : v)
                        if (r >= t && taken < select_n) { S.insert({ci, g}); ++taken; }
                }
                auto top = *std::max_element(v.begin(), v.end(), [](auto& a, auto& b) { return std::get<1>(a) < std::get<1>(b); });
                S.insert({std::get<2>(top), std::get<3>(top)});  // the family's highest recall, so its frontier ends in a timed cell
                std::cout << " " << f << " " << S.size() - before << ";";
            }
            std::cout << " total " << S.size() << std::endl;
            sel[ki].assign(S.begin(), S.end());
        }
        std::ofstream sf(out_path.substr(0, out_path.rfind(".json")) + "_sel.txt");  // read by --cells_from of the timing process
        for (size_t ki = 0; ki < ks.size(); ki++)
            for (auto& [ci, g] : sel[ki]) sf << ks[ki] << " " << cfgs[ci].key << " " << g << "\n";
        print_thp("arc_search after the exploration");
    } else if (!cells_path.empty()) {  // the cells a counting run selected (counted on the tuning half, timed here on the test half)
        std::ifstream cf(cells_path);
        std::string k, key;
        size_t g;
        size_t skipped = 0;
        while (cf >> k >> key >> g) {
            auto ki = std::find(ks.begin(), ks.end(), k);
            if (ki == ks.end()) { ++skipped; continue; }  // the counting run covers more k than are timed
            auto ci = std::find_if(cfgs.begin(), cfgs.end(), [&](const Cfg& c) { return c.key == key; });
            if (ci == cfgs.end()) throw std::runtime_error("cells_from: unknown key (other configuration flags?): " + key);
            sel[ki - ks.begin()].push_back({size_t(ci - cfgs.begin()), g});
        }
        for (size_t ki = 0; ki < ks.size(); ki++) std::cout << "cells k=" << ks[ki] << ": " << sel[ki].size() << " from " << cells_path << std::endl;
        std::cout << "cells_from: " << skipped << " lines of other k skipped" << std::endl;
    } else {
        for (size_t ki = 0; ki < ks.size(); ki++)
            for (size_t ci = 0; ci < cfgs.size(); ci++)
                for (size_t g : cfgs[ci].grid) sel[ki].push_back({ci, g});
    }
    write_json();
    if (count_only) {
        stage = "done";
        write_json();
        std::cout << "count_only: " << ncell << " cells counted on " << nqx << " queries with " << cthreads << " threads, done" << std::endl;
        return 0;
    }

    if (tp_threads > 0) {  // multi-thread throughput: replaces stages 2 and 3; the query functions as in the counting pass
        if (pin >= 0) throw std::runtime_error("--tp_threads: the threads are placed by numactl / OMP_PLACES, use --pin -1");
        stage = "throughput";
        std::ofstream tf(out_path.substr(0, out_path.rfind(".json")) + "_tp.csv");
        tf << "k,key,g,family,round,nq,threads,reps,wall_ms,qps,macro_recall,micro_recall,macro_precision,returned,res_hash\n";
        auto tp_run = [&](size_t ki, const Cfg& c, size_t g, size_t reps) {  // reps x nq queries, wall ms; repetition 0 writes res
            const double* cp = c.f == "col" && !ats[ki].low ? col[std::stoi(ks[ki])].data() : nullptr;
            const tableint* pdl = c.P ? pd[c.kp].data() : nullptr;
            const tableint* cpd = c.P2 && !c.own ? pd[0].data() : nullptr;
            const Code::At& at = ats[ki];
            rho = rhos[ki];
            if (!c.bf && !c.sl) index->setEf(std::max<size_t>(g, 16));
            auto w0 = HRC::now();
#pragma omp parallel num_threads(tp_threads)
            {
                std::vector<labeltype> scratch;
                size_t pops_t = 0;
#pragma omp for schedule(dynamic, 1)
                for (size_t i = 0; i < reps * nq; i++) {
                    const size_t q = i % nq;
                    auto& out = i < nq ? res[q] : scratch;
                    if (c.sl) query_sl(ql.data() + q * dl, c.E, c.L, pdc[c.kp], g, cp, at, out, c.kk, cpd, c.P2, c.pat, c.kk2, pops_t);
                    else if (c.bf) query_bf(ql.data() + q * dl, g, pdl, c.P, cp, at, out, pops_t, c.kk);
                    else query_one(ql.data() + q * dl, g, cp, at, out);
                }
            }
            return std::chrono::duration<double, std::milli>(HRC::now() - w0).count();
        };
        std::map<std::pair<size_t, size_t>, size_t> reps_of;
        for (int rnd = 0; rnd < rounds; rnd++)
            for (size_t ki = 0; ki < ks.size(); ki++)
                for (size_t j = 0; j < sel[ki].size(); j++) {
                    const Cfg& c = cfgs[sel[ki][j].first];
                    const size_t g = sel[ki][j].second;
                    size_t& reps = reps_of[{ki, j}];
                    if (!reps) { tp_run(ki, c, g, 1); reps = std::max<size_t>(1, size_t(std::ceil(tp_min_ms / tp_run(ki, c, g, 1)))); }  // warm-up, calibration
                    double wall = tp_run(ki, c, g, reps), ps = 0, ret = 0;
                    std::vector<float> rq;
                    std::vector<uint32_t> fq;
                    auto rec = recall_of(gts[ki], res, nq, rq, fq);
                    size_t pc = 0;
                    uint64_t h = 1469598103934665603ull;
                    for (size_t q = 0; q < nq; q++) {
                        ret += double(res[q].size());
                        if (!res[q].empty()) { ps += double(fq[q]) / double(res[q].size()); ++pc; }
                        h ^= hash_of(res[q]); h *= 1099511628211ull;
                    }
                    double qps = double(reps * nq) * 1000.0 / wall;
                    tf << ks[ki] << "," << c.key << "," << g << "," << c.fam << "," << rnd << "," << nq << "," << tp_threads << "," << reps << ","
                       << std::setprecision(6) << wall << "," << qps << "," << std::setprecision(8) << rec.macro << "," << rec.micro << ","
                       << (pc ? ps / double(pc) : 0.0) << "," << ret / double(nq) << "," << std::hex << h << std::dec << "\n" << std::flush;
                    std::cout << "tp r" << rnd << " k=" << ks[ki] << " " << c.key << " g=" << g << " threads " << tp_threads << " reps " << reps
                              << std::fixed << std::setprecision(4) << " recall " << rec.macro << std::setprecision(1) << " wall ms " << wall
                              << " qps " << qps << std::endl;
                }
        stage = "done";
        write_json();
        std::cout << "throughput done" << std::endl;
        return 0;
    }

    // stage 2: timed rounds over the selected cells (all queries). Rounds are the outer loop: a drift after the build
    // (NUMA page migration) lands in round 0 of every k alike, and each cell keeps its fastest round.
    for (int rnd = 0; rnd < rounds; rnd++) {
        stage = "timed round " + std::to_string(rnd);
        std::cout << "round " << rnd << ": cpu0 " << cpu0_mhz() << " MHz, timed thread on CPU " << sched_getcpu() << std::endl;
        for (size_t ki = 0; ki < ks.size(); ki++) {
            for (auto& [ci, g] : sel[ki]) {
                const Cfg& c = cfgs[ci];
                size_t rech = 0, pops = 0, ret = 0;
                double cpu0 = thread_cpu_ms(), nb0 = node_busy_jiffies();
                long iv0 = thread_ivcsw();
                auto w0 = HRC::now();
                pass(ki, c, g, rech, pops, true, nq, nullptr, nullptr, nullptr);
                double wall = std::chrono::duration<double, std::milli>(HRC::now() - w0).count(), cpu = thread_cpu_ms() - cpu0;
                long iv = thread_ivcsw() - iv0;
                double foreign = (node_busy_jiffies() - nb0) / double(sysconf(_SC_CLK_TCK)) / (wall * 1e-3) - cpu / wall;
                double mean = 0;
                for (double t : tms) mean += t;
                mean /= double(nq);
                auto& s = runs[ks[ki]][c.key][int(g)];
                s.rmeans.push_back(mean);
                s.rcpu.push_back(cpu / wall);
                s.rivcsw.push_back(iv);
                s.rforeign.push_back(foreign);
                if (rnd == 0) {
                    s.hash.resize(nq);
                    s.ret.resize(nq);
                    for (size_t q = 0; q < nq; q++) { s.hash[q] = hash_of(res[q]); s.ret[q] = uint32_t(res[q].size()); ret += res[q].size(); }
                    std::vector<uint32_t> fq;
                    s.rec = recall_of(gts[ki], res, nq, s.rq, fq);
                    s.recall = compute_rknn_recall(gts[ki], res);
                    s.recall_ok = std::abs(s.recall - s.rec.macro) < 1e-12;
                    s.returned = double(ret) / double(nq); s.rechecked = double(rech) / double(nq); s.pops = double(pops) / double(nq);
                } else {
                    for (size_t q = 0; q < nq; q++) s.det_mismatch += hash_of(res[q]) != s.hash[q];
                }
                if (rnd == 0 || mean < s.mean) {
                    std::vector<double> st(tms);
                    std::sort(st.begin(), st.end());
                    s.mean = mean; s.p50 = pct(st, 0.5); s.p95 = pct(st, 0.95); s.p99 = pct(st, 0.99);
                    s.tq.assign(tms.begin(), tms.end());
                }
                std::cout << "t r" << rnd << " k=" << ks[ki] << " " << c.key << " g=" << g << std::fixed << std::setprecision(4) << " recall "
                          << s.recall << " ms " << mean << " cpu/wall " << std::setprecision(3) << cpu / wall << " ivcsw " << iv << " foreign cpus " << std::setprecision(2) << foreign << std::endl;
            }
            std::cout << "  k=" << ks[ki] << " round " << rnd << " done" << std::endl;
            write_json();
        }
    }
    print_thp("arc_search after the timed rounds");

    // stage 3: counting pass over the selected cells on all queries (taken from stage 1 when it covered all queries); the
    // results must equal the timed pass's per query (hashes), else the count does not describe the timed search
    stage = "count";
    ndc::base = dist;
    index->fstdistfunc_ = ndc::dist;
    for (size_t ki = 0; ki < ks.size(); ki++) {
        for (auto& [ci, g] : sel[ki]) {
            const Cfg& c = cfgs[ci];
            auto& s = runs[ks[ki]][c.key][int(g)];
            Stats tmp;
            Stats* e = &tmp;
            if (nqx == nq) e = &explore[ks[ki]][c.key][int(g)];
            else count_cell(ki, c, g, nq, tmp, &s.tq);
            s.ndc = e->ndc; s.ndc50 = e->ndc50; s.ndc95 = e->ndc95; s.ndc99 = e->ndc99; s.nd = e->nd;
            std::copy(e->ph_ndc, e->ph_ndc + 3, s.ph_ndc);
            std::copy(e->ph_mem, e->ph_mem + 3, s.ph_mem);
            for (size_t q = 0; q < nq; q++) s.cnt_mismatch += e->hash[q] != s.hash[q];
        }
        write_json();
    }
    index->fstdistfunc_ = dist;

    if (pq) {  // per-query records of the timed cells
        std::ofstream o(pq_path, std::ios::binary);
        for (size_t ki = 0; ki < ks.size(); ki++)
            for (auto& [ci, g] : sel[ki]) {
                auto& s = runs[ks[ki]][cfgs[ci].key][int(g)];
                for (size_t q = 0; q < nq; q++) {
                    float t = s.tq[q], r = s.rq[q];
                    uint32_t nd_ = s.nd[q], rt = s.ret[q];
                    o.write((const char*)&t, 4); o.write((const char*)&nd_, 4); o.write((const char*)&r, 4); o.write((const char*)&rt, 4);
                }
            }
    }
    size_t bad = 0;
    for (auto& ks_ : ks)
        for (auto& [key, mm] : runs[ks_]) {
            std::cout << "k=" << ks_ << " " << key << std::endl;
            for (auto& [m, s] : mm) {
                bad += s.det_mismatch + s.cnt_mismatch + (s.recall_ok != 1);
                std::cout << "   m=" << std::setw(5) << m << std::fixed << std::setprecision(4) << " macro recall " << s.recall
                          << std::setprecision(3) << "  " << s.mean << " ms/q mean  p50 " << s.p50 << "  p95 " << s.p95
                          << std::setprecision(1) << "  returned " << s.returned << "  rechecked " << std::setprecision(2)
                          << s.rechecked << "  ndc " << std::setprecision(0) << s.ndc << "  pops " << std::setprecision(1) << s.pops << std::endl;
            }
        }
    std::cout << "self-checks (round-to-round and count-vs-timed result hashes, recall implementations): " << (bad ? "FAIL " : "ok ") << bad << std::endl;
    stage = "done";
    write_json();
    std::cout << "done" << std::endl;
    return 0;
}
