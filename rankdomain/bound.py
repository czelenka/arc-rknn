# One-sided lower bound (Theorem 3'): for any subset S of k's,
#   B >= h(Gamma_S) - sum_{k in S} log2(e * mu_k),  mu_k = E[hi_k - Gamma_k] in rank units,
# h(Gamma_S) = h(Gamma(k1)) + sum h(Gamma(k_{i+1}-k_i)). Best S by DP.
import numpy as np
from scipy.special import gammaln, digamma

def h_gamma(a):  # differential entropy of Gamma(a,1) in bits
    return (a + gammaln(a) + (1 - a) * digamma(a)) / np.log(2)

def lower_bound(mu, kmin, two_sided=False):
    """mu[i] = mean one-sided excess in rank units at k = kmin+i. Returns bits.
    two_sided: mu[i] is the mean interval width in rank units; the uniform law maximises entropy at
    fixed support, so the penalty is log2(w) instead of log2(e mu)."""
    n = len(mu); ks = np.arange(kmin, kmin + n)
    pen = np.log2((1.0 if two_sided else np.e) * np.maximum(mu, 1e-12))
    best = h_gamma(ks.astype(float)) - pen          # chain starting at k
    hd = h_gamma(np.arange(1, n + 1, dtype=float))   # h of increment Gamma(d)
    f = best.copy()
    for i in range(n):
        if i:
            f[i] = max(best[i], np.max(f[:i] + hd[i - np.arange(i) - 1]) - pen[i])
    return max(0.0, f.max())

if __name__ == "__main__":
    for eps in (0.03, 0.07, 0.15, 0.3):
        for kmin in (2, 8, 32):
            mu = eps * np.arange(kmin, 257)
            print(f"eps={eps:.2f} kmin={kmin:2d}  B >= {lower_bound(mu, kmin):6.1f} bits   (asymptotic 0.61/(eps^2 kmin) = {0.613/(eps**2*kmin):6.1f})")
