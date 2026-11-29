// Brute-force RkNN by a linear scan with stored exact k-distances (exact anchor of the overall comparison).
// For every query q and base point x: x is returned iff ||q - x||^2 <= r_k(x)^2, with r_k(x)^2 read from a float32 column (the index stores
// one such column per supported k, 4 bytes per point and k). Single thread; the caller pins CPU and memory (numactl).
//   bf_scan <base.fbin> <query.fbin> <r2_col.f32> <rknn_gt.bin> <nq> <passes> <out.csv> <label>
// fbin: u32 n, u32 d, n*d f32. r2_col: n f32. rknn_gt: u32 nq, u32 offsets[nq+1], u32 ids[total], f32 dists[total].
// Output row (appended): label,n,d,nq,passes,ms_min_pass,ms_median_pass,recall_macro,precision_macro,avg_results,mean_gt
// ms_min_pass = lowest of the pass means (the statistic of arc_search); recall over queries with a non-empty truth, precision over queries
// that returned something.
// Build: g++ -O3 -march=native -ffast-math -std=c++17 -o bf_scan bf_scan.cpp
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

static std::vector<float> read_fbin(const char* p, uint32_t& n, uint32_t& d) {
  FILE* f = std::fopen(p, "rb"); if (!f) { std::perror(p); std::exit(2); }
  if (std::fread(&n, 4, 1, f) != 1 || std::fread(&d, 4, 1, f) != 1) { std::fprintf(stderr, "%s: header\n", p); std::exit(2); }
  std::vector<float> v((size_t)n * d);
  if (std::fread(v.data(), 4, v.size(), f) != v.size()) { std::fprintf(stderr, "%s: short read\n", p); std::exit(2); }
  std::fclose(f); return v;
}

static inline float l2sq(const float* a, const float* b, uint32_t d) {
  float s = 0.f;
  for (uint32_t i = 0; i < d; ++i) { float t = a[i] - b[i]; s += t * t; }
  return s;
}

int main(int argc, char** argv) {
  if (argc != 9) { std::fprintf(stderr, "usage: bf_scan base.fbin query.fbin r2_col.f32 rknn_gt.bin nq passes out.csv label\n"); return 2; }
  uint32_t n, d, nq_all, dq;
  std::vector<float> X = read_fbin(argv[1], n, d), Q = read_fbin(argv[2], nq_all, dq);
  if (dq != d) { std::fprintf(stderr, "dimension mismatch %u %u\n", d, dq); return 2; }
  std::vector<float> R2(n);
  { FILE* f = std::fopen(argv[3], "rb"); if (!f || std::fread(R2.data(), 4, n, f) != n) { std::fprintf(stderr, "%s: need %u floats\n", argv[3], n); return 2; } std::fclose(f); }
  uint32_t gnq; std::vector<uint32_t> off, gid;
  { FILE* f = std::fopen(argv[4], "rb"); if (!f || std::fread(&gnq, 4, 1, f) != 1) { std::perror(argv[4]); return 2; }
    off.resize(gnq + 1); if (std::fread(off.data(), 4, gnq + 1, f) != gnq + 1) return 2;
    gid.resize(off[gnq]); if (std::fread(gid.data(), 4, gid.size(), f) != gid.size()) return 2; std::fclose(f); }
  uint32_t nq = std::min<uint32_t>({(uint32_t)std::atoi(argv[5]), nq_all, gnq});
  int passes = std::atoi(argv[6]);
  std::vector<std::vector<uint32_t>> res(nq);
  std::vector<double> pass_ms;
  volatile size_t sink = 0;
  for (int p = 0; p < passes; ++p) {
    auto t0 = std::chrono::steady_clock::now();
    for (uint32_t qi = 0; qi < nq; ++qi) {
      const float* q = Q.data() + (size_t)qi * d;
      std::vector<uint32_t>& r = res[qi]; r.clear();
      for (uint32_t x = 0; x < n; ++x)
        if (l2sq(q, X.data() + (size_t)x * d, d) <= R2[x]) r.push_back(x);
      sink += r.size();
    }
    double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / nq;
    pass_ms.push_back(ms); std::fprintf(stderr, "pass %d: %.4f ms/query\n", p, ms);
  }
  double rec = 0, prec = 0, avg = 0, mgt = 0; uint32_t nr = 0, np = 0;
  for (uint32_t qi = 0; qi < nq; ++qi) {
    std::vector<uint32_t> g(gid.begin() + off[qi], gid.begin() + off[qi + 1]); std::sort(g.begin(), g.end());
    const std::vector<uint32_t>& r = res[qi];  // ascending by construction
    size_t hit = 0; for (size_t i = 0, j = 0; i < r.size() && j < g.size();) { if (r[i] == g[j]) { ++hit; ++i; ++j; } else if (r[i] < g[j]) ++i; else ++j; }
    if (!g.empty()) { rec += (double)hit / g.size(); ++nr; }
    if (!r.empty()) { prec += (double)hit / r.size(); ++np; }
    avg += r.size(); mgt += g.size();
  }
  std::vector<double> s = pass_ms; std::sort(s.begin(), s.end());
  FILE* o = std::fopen(argv[7], "a"); if (!o) { std::perror(argv[7]); return 2; }
  std::fprintf(o, "%s,%u,%u,%u,%d,%.6f,%.6f,%.6f,%.6f,%.3f,%.3f\n", argv[8], n, d, nq, passes, s.front(), s[s.size() / 2],
               nr ? rec / nr : -1.0, np ? prec / np : -1.0, avg / nq, mgt / nq);
  std::fclose(o);
  std::fprintf(stderr, "%s: ms %.4f (min pass) recall %.6f precision %.6f (sink %zu)\n", argv[8], s.front(), nr ? rec / nr : -1.0, np ? prec / np : -1.0, (size_t)sink);
  return 0;
}
