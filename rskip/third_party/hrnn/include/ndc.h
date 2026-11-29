// Distance-computation counter (not upstream). Swap an index's fstdistfunc_ for
// ndc::dist in a separate counting pass (the indirect call would distort a timed pass); same wrapper for HRNN and arc.
#pragma once
#include <hnswlib/hnswlib.h>

namespace ndc {
inline hnswlib::DISTFUNC<float> base = nullptr;
inline thread_local size_t count = 0;  // per thread: the counting passes run OpenMP over queries
inline float dist(const void* a, const void* b, const void* p) { ++count; return base(a, b, p); }
}
