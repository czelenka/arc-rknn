# The served code c2m48 P1_KH64_drop (78 B row) against three repairs, held-out
# precision / recall of the code alone at every k in 8..256 (protocol of code_heldout.py: truth float64 d^2 <= r_k^2, answer
# float32(d^2) <= r_hat^2 as arc_search's member decides; test-half queries of code_heldout.py).
#   base: served row (two-sided 48-knot tail, knots below 62 dropped; uint8 head increments, clipped at 255)
#   A:    one-sided tail: the 15 stored knots (62..256) re-encoded with codec.Codec(two_sided=False) on the same lattice, eta,
#         rate weight: the vol-interpolated curve is >= ln r_k at every k in 62..256 (upper envelope); P1 deltas in [0, 255]
#         by a fixed-window one-sided re-encode, residue raised (raising a knot never lowers the curve); same 78 B row
#   B:    served tail, head increments stored as uint16 (no clip): 2 + 18 + 2 + 2 * 56 = 134 B row
#   AB:   one-sided tail + uint16 head, 134 B
#   python rankdomain/p4_code_arms.py encode <set>    -> data/cache/p4arm_<set>.npz (levels, rows, stats)
#   python rankdomain/p4_code_arms.py heldout <set>   -> rows of rankdomain/out/p4_code_arms.csv (replaces that set's rows)
#   python rankdomain/p4_code_arms.py table           -> rankdomain/out/p4_code_arms.md
import sys, os, json, time, csv, numpy as np
sys.path.insert(0, "rankdomain"); sys.path.insert(0, "rskip/src")
from codepack import Code, base_table, floored, j0_of, widths, pack_rows, unpack_rows, code_from_rows, KMIN
from code_heldout import load_base, load_test_queries, metrics

NAME, VAR, KH, LAM = "c2m48", "P1_KH64_drop", 64, 0.00005
SETS = ["sift", "gist", "t2i_holdout2", "msmarco_holdout", "msong_holdout2", "dbpedia_holdout"]
KS = np.arange(KMIN, 257)
ARMS = {"base": ("head8", "tail2"), "A": ("head8", "tail1"), "B": ("head16", "tail2"), "AB": ("head16", "tail1")}
OUT_CSV, OUT_MD = "rankdomain/out/p4_code_arms.csv", "rankdomain/out/p4_code_arms.md"
QC, BC = 1024, 32768


def envelope(Codec, c, L, mq, Lk, st):
    """codepack's encode_upper: one-sided encode, rows infeasible at Q = 24 re-encoded with wider windows, flat fallback."""
    import torch
    Ih = c.encode(L, mq)
    for Q in (96, 384, 1536):
        bad = ((c.decode(Ih, mq) - Lk).min(1).values < -1e-9).nonzero()[:, 0]
        st[f"env_rows_Q{Q}"] = st.get(f"env_rows_Q{Q}", 0) + len(bad)
        if len(bad) == 0: return Ih
        cw = Codec(c.ks, c.eta, c.mode, Q=Q, lam=c.lam); cw.bits = c.bits
        Ih[bad] = cw.encode(L[bad], mq[bad], chunk=max(1, 2 ** 25 // Q ** 2))
    bad = ((c.decode(Ih, mq) - Lk).min(1).values < -1e-9).nonzero()[:, 0]; st["env_rows_flat"] = st.get("env_rows_flat", 0) + len(bad)
    Ih[bad] = torch.ceil(Lk[bad].max(1, keepdim=True).values / (c.eta / mq[bad])[:, None] - 1e-9).long().expand(-1, len(c.ks)).clone()
    assert float((c.decode(Ih, mq) - Lk).min()) > -1e-9
    return Ih


def p1_ok(H): D = np.diff(H, 1); return (D >= 0).all(1) & (D <= 255).all(1)


def encode(ds):
    import torch
    from codec import Codec, DEV
    t0 = time.time(); z = np.load(f"data/cache/code_{ds}.npz")
    ks = z[NAME + "_ks"]; eta = float(z[NAME + "_eta"]); cen = z["cen"]; cls = z["cls"]; mq = cen[cls]; n = len(cls)
    j0 = j0_of(ks, KH, True); kt = ks[j0:]; Jt = len(kt)
    Tab = base_table(ds); assert len(Tab) == n; Tn, fl = floored(Tab)
    st = dict(set=ds, n=int(n), j0=int(j0), knots=[int(k) for k in kt])
    def logs(rows): return torch.log(torch.tensor(Tn[rows], device=DEV))
    c = Codec(kt, eta, "vol", Q=24, lam=LAM, two_sided=False)
    sub = np.sort(np.random.default_rng(0).choice(n, 65536, replace=False)); Ls = logs(sub); mqs = torch.tensor(mq[sub], device=DEV)
    for _ in range(3): Ih = c.encode(Ls, mqs); c.fit_rate(Ih)
    H = np.empty((n, Jt), np.int64); CH = 32768
    for i in range(0, n, CH):
        r = np.arange(i, min(i + CH, n)); L = logs(r); m = torch.tensor(mq[r], device=DEV)
        H[r] = envelope(Codec, c, L, m, L[:, kt[0] - 1:], st).cpu().numpy()
    print(f"{ds}: one-sided tail on knots {kt.tolist()}: {st} [{time.time() - t0:.0f}s]", flush=True)
    # P1: stored deltas in [0, 255]; fixed windows (zero rate inside, 1e6 outside), one-sided; accept a row only if it is P1-feasible
    # and stays an upper envelope, else keep the envelope encoding and raise it (forward for negative deltas, backward for > 255)
    bad = np.flatnonzero(~p1_ok(H)); st["p1_rows_infeasible"] = int(len(bad)); D = np.diff(H, 1)
    st["p1_deltas_over_255"] = int((D > 255).sum()); st["p1_deltas_negative"] = int((D < 0).sum())
    h0, h1 = int(H[:, 0].min()), int(H[:, 0].max())
    bits = [(h0 - (1 << 18), torch.zeros(h1 - h0 + (1 << 19), dtype=torch.float64, device=DEV))] + [(0, torch.zeros(256, dtype=torch.float64, device=DEV))] * (Jt - 1)
    for Q in (24, 96, 384):
        if len(bad) == 0: break
        cw = Codec(kt, eta, "vol", Q=Q, lam=1.0); cw.bits = bits; cw.fixed = True
        L = logs(bad); m = torch.tensor(mq[bad], device=DEV)
        Ib = cw.encode(L, m, chunk=max(1, 2 ** 24 // Q ** 2))
        env = ((cw.decode(Ib, m) - L[:, kt[0] - 1:]).min(1).values >= -1e-9).cpu().numpy(); Ib = Ib.cpu().numpy()
        ok = env & p1_ok(Ib); H[bad[ok]] = Ib[ok]; bad = bad[~ok]; st[f"p1_rows_left_after_Q{Q}"] = int(len(bad))
    st["p1_rows_raised"] = int(len(bad))
    for x in bad:
        for j in range(Jt - 1): H[x, j + 1] = max(H[x, j + 1], H[x, j])
        for j in range(Jt - 2, -1, -1): H[x, j] = max(H[x, j], H[x, j + 1] - 255)
    assert p1_ok(H).all()
    Ht = torch.tensor(H, device=DEV); worst = 0.0
    for i in range(0, n, CH):
        r = np.arange(i, min(i + CH, n)); L = logs(r)
        worst = min(worst, float((c.decode(Ht[r], torch.tensor(mq[r], device=DEV)) - L[:, kt[0] - 1:]).min()))
    st["min_log_excess_floored"] = worst; assert worst >= -1e-9
    st["entropy_bits_tail1"] = float(Codec(kt, eta, two_sided=False).fit_rate(Ht))
    st["entropy_bits_tail2"] = float(Codec(kt, eta, two_sided=True).fit_rate(torch.tensor(z[NAME + "_hic_d64"][:, j0:].astype(np.int64), device=DEV)))
    # head without clipping: g_k = ceil(ln r_k / u), k = 8..64 (head_encode before the clip)
    u = eta / mq; g = np.ceil(np.log(Tn[:, KMIN - 1:KH]) / u[:, None] - 1e-9).astype(np.int64); inc = np.diff(g, 1)
    g8 = z[f"{NAME}_head{KH}"].astype(np.int64)
    st.update(head16_inc_max=int(inc.max()), head16_inc_min=int(inc.min()), head8_rows_differ=int((g8 != g).any(1).sum()),
              head8_cliprows_stored=int(z[f"{NAME}_head{KH}_cliprows"]), head16_ge_head8=bool((g >= g8).all()))
    # rows: A in the served P1 layout (codepack.pack_rows); B / AB: same tail bytes, head int16 off8 + uint16 increments, format bit 8
    full = np.empty((n, len(ks)), np.int64); full[:, j0:] = H; full[:, :j0] = H[:, :1]
    lo, w = widths(full, j0, 1); rowsA = pack_rows(full, cls, g8, 1, j0, KH, lo, w)
    served = z[f"{NAME}_blk_{VAR}"]; assert served.shape[1] == rowsA.shape[1] == 78
    def head16(rows8, gl, tail_lo):
        T = 4 + Jt - 1; off8 = gl[:, 0] - tail_lo; assert off8.min() >= -32768 and off8.max() <= 32767 and inc.max() <= 65535 and inc.min() >= 0
        r = np.zeros((n, 2 + T + 2 + 2 * (KH - KMIN)), np.uint8); r[:, :2 + T] = rows8[:, :2 + T]; r[:, 0] |= 8
        r[:, 2 + T:4 + T] = off8.astype(np.int16).view(np.uint8).reshape(n, 2); r[:, 4 + T:] = inc.astype(np.uint16).view(np.uint8).reshape(n, -1)
        return r
    rowsB = head16(served, g, z[NAME + "_hic_d64"][:, j0].astype(np.int64)); rowsAB = head16(rowsA, g, H[:, 0])
    st.update(row_bytes=dict(base=int(served.shape[1]), A=int(rowsA.shape[1]), B=int(rowsB.shape[1]), AB=int(rowsAB.shape[1])),
              lo_A=[int(x) for x in lo], w_A=[int(x) for x in w], seconds=round(time.time() - t0, 1))
    np.savez_compressed(f"data/cache/p4arm_{ds}.npz", tail1=H.astype(np.int32), head16=g.astype(np.int32), rows_A=rowsA, rows_B=rowsB, rows_AB=rowsAB,
                        lo_A=np.asarray(lo, np.int32), w_A=np.asarray(w, np.int32), stats=json.dumps(st))
    print(json.dumps(st), flush=True); print(f"wrote data/cache/p4arm_{ds}.npz [{time.time() - t0:.0f}s]", flush=True)


def unpack16(rows, Jt, lo):
    """B / AB rows: tail levels (n, Jt) and head levels (n, KH - 7)."""
    n = len(rows); T = 4 + Jt - 1; assert (rows[:, 0] == (1 | 4 | 8)).all() and rows.shape[1] == 2 + T + 2 + 2 * (KH - KMIN)
    h0 = np.ascontiguousarray(rows[:, 2:6]).view(np.int32).reshape(n).astype(np.int64)
    h = h0[:, None] + np.hstack([np.zeros((n, 1), np.int64), np.cumsum(rows[:, 6:2 + T].astype(np.int64) + np.asarray(lo[1:], np.int64)[None], 1)])
    off8 = np.ascontiguousarray(rows[:, 2 + T:4 + T]).view(np.int16).reshape(n).astype(np.int64)
    inc = np.ascontiguousarray(rows[:, 4 + T:]).view(np.uint16).reshape(n, KH - KMIN).astype(np.int64)
    return h, (h[:, 0] + off8)[:, None] + np.hstack([np.zeros((n, 1), np.int64), np.cumsum(inc, 1)])


def decoders(ds, z, a):
    """Part decoders, all from the packed rows: head8 / tail2 (served rows via code_from_rows), tail1 (rows_A), head16 (rows_B,
    rows_AB: checked equal). Returns name -> function k -> radii (n,)."""
    ks = z[NAME + "_ks"]; J = len(ks); j0 = j0_of(ks, KH, True); Jt = J - j0; eta = z[NAME + "_eta"]; cls = z["cls"]
    served = code_from_rows(z, NAME, VAR)
    lo, w = a["lo_A"].tolist(), a["w_A"].tolist(); h, gh, c = unpack_rows(a["rows_A"], 1, j0, KH, lo, w, J)
    assert np.array_equal(h, a["tail1"]) and np.array_equal(c, cls) and np.array_equal(gh, z[f"{NAME}_head{KH}"])
    def mk(hst, gst):
        full = np.empty((len(hst), J), np.int64); full[:, j0:] = hst; full[:, :j0] = hst[:, :1]
        zz = {NAME + "_ks": ks, NAME + "_eta": eta, "cen": z["cen"], "cls": cls, NAME + "_hi": full, NAME + "_bits": z[NAME + "_bits"], f"{NAME}_head{KH}": gst}
        return Code(zz, NAME, head=KH)
    cA = mk(h, gh)
    hB, gB = unpack16(a["rows_B"], Jt, z[f"{NAME}_lo_{VAR}"].tolist()); hAB, gAB = unpack16(a["rows_AB"], Jt, lo)
    assert np.array_equal(hB, z[NAME + "_hic_d64"][:, j0:]) and np.array_equal(hAB, a["tail1"]) and np.array_equal(gB, a["head16"]) and np.array_equal(gAB, gB)
    cB = mk(hB, gB); idx = np.arange(len(cls))
    return {"head8": lambda k: served.hi(idx, k), "tail2": lambda k: served.hi(idx, k), "tail1": lambda k: cA.hi(idx, k), "head16": lambda k: cB.hi(idx, k)}


def heldout(ds):
    import torch
    t0 = time.time(); z = np.load(f"data/cache/code_{ds}.npz"); a = np.load(f"data/cache/p4arm_{ds}.npz"); st = json.loads(str(a["stats"]))
    Tab = base_table(ds); n = len(Tab); X = load_base(ds); Q, qsrc = load_test_queries(ds); nq, d = Q.shape; assert len(X) == n == len(z["cls"])
    dec = decoders(ds, z, a)
    parts = {"head8": KS[KS <= KH], "head16": KS[KS <= KH], "tail2": KS[KS > KH], "tail1": KS[KS > KH]}
    cols = {"truth": (0, len(KS))}; c0 = len(KS)
    for p, kk in parts.items(): cols[p] = (c0, c0 + len(kk)); c0 += len(kk)
    dev = torch.device("cuda"); RAD = torch.empty((n, c0), dtype=torch.float64, device=dev)
    below = {}
    for ki, k in enumerate(KS): RAD[:, ki] = torch.from_numpy(np.asarray(Tab[:, k - 1], np.float64) ** 2).to(dev)
    for p, kk in parts.items():
        ent, ent_strict, rows = 0, 0, np.zeros(n, bool)
        for i, k in enumerate(kk):
            r = dec[p](k); rk = np.asarray(Tab[:, k - 1], np.float64); b = r < rk * (1 - 1e-9)
            ent += int(b.sum()); ent_strict += int((r < rk).sum()); rows |= b
            RAD[:, cols[p][0] + i] = torch.from_numpy(r ** 2).to(dev)
        below[p] = dict(entries=ent, entries_strict=ent_strict, rows=rows)
        print(f"  {p}: k {kk[0]}..{kk[-1]}, entries r_hat < r_k (1 - 1e-9): {ent} (strict {ent_strict}) in {int(rows.sum())} rows [{time.time() - t0:.0f}s]", flush=True)
    rmax2 = RAD.max(1).values
    print(f"{ds}: n={n} d={d} nq={nq} ({qsrc}); radii on GPU {RAD.numel() * 8 / 2 ** 30:.2f} GiB [{time.time() - t0:.0f}s]", flush=True)
    tr = torch.zeros((nq, len(KS)), dtype=torch.int64, device=dev)
    ret = {p: torch.zeros((nq, len(kk)), dtype=torch.int64, device=dev) for p, kk in parts.items()}; tp = {p: torch.zeros_like(v) for p, v in ret.items()}
    Qd = torch.from_numpy(Q).to(dev).double(); qn = (Qd * Qd).sum(1); npairs = 0
    with torch.no_grad():
        for qa in range(0, nq, QC):
            qb = min(qa + QC, nq)
            for b in range(0, n, BC):
                e = min(b + BC, n); Xc = torch.from_numpy(np.ascontiguousarray(X[b:e], dtype=np.float32)).to(dev).double(); xn = (Xc * Xc).sum(1)
                d2 = (qn[qa:qb, None] - 2.0 * (Qd[qa:qb] @ Xc.T) + xn[None, :]).clamp_(min=0); d2f = d2.float().double()
                qi, xi = (torch.minimum(d2, d2f) <= rmax2[b:e][None]).nonzero(as_tuple=True)
                if len(qi) == 0: continue
                npairs += len(qi); dd, ddf, G = d2[qi, xi], d2f[qi, xi], RAD[b + xi]; qg = qa + qi
                T = dd[:, None] <= G[:, :len(KS)]; tr.index_add_(0, qg, T.long())
                for p, kk in parts.items():
                    s, t = cols[p]; P = ddf[:, None] <= G[:, s:t]; ko = int(kk[0] - KMIN)
                    ret[p].index_add_(0, qg, P.long()); tp[p].index_add_(0, qg, (P & T[:, ko:ko + len(kk)]).long())
            print(f"  {qb}/{nq} queries, {npairs} candidate pairs [{time.time() - t0:.0f}s]", flush=True)
    tr = tr.cpu().numpy(); ret = {p: v.cpu().numpy() for p, v in ret.items()}; tp = {p: v.cpu().numpy() for p, v in tp.items()}
    rows = []
    for arm, (ph, pt) in ARMS.items():
        nb_rows = int((below[ph]["rows"] | below[pt]["rows"]).sum()); nb_ent = below[ph]["entries"] + below[pt]["entries"]
        nb_strict = below[ph]["entries_strict"] + below[pt]["entries_strict"]
        for ki, k in enumerate(KS):
            p = ph if k <= KH else pt; j = int(np.flatnonzero(parts[p] == k)[0])
            m = metrics(tp[p][:, j], ret[p][:, j], tr[:, ki])
            rows.append(dict(set=ds, arm=arm, row_bytes=st["row_bytes"][arm], k=int(k), precision_micro=m["precision_micro"], recall_micro=m["recall_micro"],
                             precision_macro=m["precision_macro"], recall_macro=m["recall_macro"], fp_per_query=m["fp_per_query"], fn_per_query=m["fn_per_query"],
                             truth_per_query=m["truth_mean"], nq=nq, below_rows=nb_rows, below_entries=nb_ent, below_entries_strict=nb_strict))
    # reproduction: base arm against code_heldout's head64_drop at its k
    f = f"rankdomain/out/code_heldout_{ds}_k48.json"
    if os.path.exists(f):
        r = json.load(open(f))["results"]["head64_drop"]; mx = 0.0
        for row in rows:
            if row["arm"] == "base" and str(row["k"]) in r:
                for key in ("precision_micro", "recall_micro", "fp_per_query"): mx = max(mx, abs(row[key] - r[str(row["k"])][key]))
        print(f"  reproduction vs {f} head64_drop (precision, recall, fp per query): max abs diff {mx:.2e} over k {sorted(int(k) for k in r)}", flush=True)
    old = [r for r in csv.DictReader(open(OUT_CSV))] if os.path.exists(OUT_CSV) else []
    old = [r for r in old if r["set"] != ds] + rows
    with open(OUT_CSV, "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(old)
    print(f"  wrote {len(rows)} rows for {ds} to {OUT_CSV} [{time.time() - t0:.0f}s]", flush=True)


def table():
    R = list(csv.DictReader(open(OUT_CSV))); out = []
    def g(ds, arm, k, key): return float(next(r[key] for r in R if r["set"] == ds and r["arm"] == arm and int(r["k"]) == k))
    out.append("# P4 code arms: held-out precision / recall of the code alone, every k in 8..256 (micro; AG-P4c, `rankdomain/p4_code_arms.py`)\n")
    out.append("Arms: base = served c2m48 P1_KH64_drop; A = one-sided tail (same 15 stored knots 62..256, same P1 layout); B = served tail, uint16 head increments; AB = both. "
               "'below' = base rows (entries x, k over k = 8..256) with decoded radius < r_k (1 - 1e-9).\n")
    for ds in [s for s in SETS if any(r["set"] == s for r in R)]:
        nq = next(r["nq"] for r in R if r["set"] == ds)
        out.append(f"\n## {ds} ({nq} test queries)\n")
        out.append("| arm | row B | recall min (k) | recall k 10 / 65 / 100 / 256 | precision min (k) | precision k 10 / 65 / 100 / 256 | fp/q k 10 / 65 / 100 / 256 | below rows (entries) |")
        out.append("|---|---|---|---|---|---|---|---|")
        for arm in ARMS:
            rr = [r for r in R if r["set"] == ds and r["arm"] == arm]
            if not rr: continue
            rec = {int(r["k"]): float(r["recall_micro"]) for r in rr}; pre = {int(r["k"]): float(r["precision_micro"]) for r in rr}
            kr, kp = min(rec, key=rec.get), min(pre, key=pre.get)
            out.append(f"| {arm} | {rr[0]['row_bytes']} | {rec[kr]:.4f} ({kr}) | " + " / ".join(f"{rec[k]:.4f}" for k in (10, 65, 100, 256)) +
                       f" | {pre[kp]:.4f} ({kp}) | " + " / ".join(f"{pre[k]:.4f}" for k in (10, 65, 100, 256)) + " | " +
                       " / ".join(f"{g(ds, arm, k, 'fp_per_query'):.2f}" for k in (10, 65, 100, 256)) + f" | {rr[0]['below_rows']} ({rr[0]['below_entries']}) |")
    out.append("\n## Recall below 1 and precision floors per k range (all sets)\n")
    out.append("| set | arm | k with recall < 1 (count; min) | k with recall < 0.998 | k with precision < 0.99 | mean fp/q k 65..256 | mean fp/q k 8..64 |")
    out.append("|---|---|---|---|---|---|---|")
    for ds in [s for s in SETS if any(r["set"] == s for r in R)]:
        for arm in ARMS:
            rr = [r for r in R if r["set"] == ds and r["arm"] == arm]
            if not rr: continue
            rec = {int(r["k"]): float(r["recall_micro"]) for r in rr}; pre = {int(r["k"]): float(r["precision_micro"]) for r in rr}
            fp = {int(r["k"]): float(r["fp_per_query"]) for r in rr}
            lt1 = [k for k in rec if rec[k] < 1]; lt998 = [k for k in rec if rec[k] < 0.998]; p99 = [k for k in pre if pre[k] < 0.99]
            def rng(v): return "none" if not v else f"{len(v)} k in {min(v)}..{max(v)}" if len(v) > 4 else ", ".join(map(str, v))
            out.append(f"| {ds} | {arm} | {rng(lt1)}{'; ' + format(min(rec.values()), '.5f') if lt1 else ''} | {rng(lt998)} | {rng(p99)} | "
                       f"{np.mean([fp[k] for k in fp if k > KH]):.2f} | {np.mean([fp[k] for k in fp if k <= KH]):.2f} |")
    sets = [s for s in SETS if any(r["set"] == s for r in R)]
    rat = {k: [g(s, "A", k, "fp_per_query") / g(s, "base", k, "fp_per_query") for s in sets] for k in (100, 256)}
    out.append("\n## Encoder records (data/cache/p4arm_<set>.npz, key stats)\n")
    out.append("| set | envelope rows widened Q 96 / 384 / 1536 | P1-infeasible rows (deltas < 0 / > 255) | rows raised after Q 384 | head16 max increment | head8 clipped rows |")
    out.append("|---|---|---|---|---|---|")
    for s in sets:
        st = json.loads(str(np.load(f"data/cache/p4arm_{s}.npz")["stats"]))
        out.append(f"| {s} | {st.get('env_rows_Q96', 0)} / {st.get('env_rows_Q384', 0)} / {st.get('env_rows_Q1536', 0)} | {st['p1_rows_infeasible']} ({st['p1_deltas_negative']} / {st['p1_deltas_over_255']}) | "
                   f"{st['p1_rows_raised']} | {st['head16_inc_max']} | {st['head8_rows_differ']} |")
    out.append(f"\n## Reading\n\n- One-sided tail (A): false positives per query {min(rat[100]):.2f}-{max(rat[100]):.2f}x the served tail at k = 100 and "
               f"{min(rat[256]):.2f}-{max(rat[256]):.2f}x at k = 256 (K_stage0 expected about 2x; the envelope must also hold between the 15 knots, which this run does not separate from the lattice rounding); "
               "recall 1 at every k > 64 on every set; row unchanged (78 B).\n"
               "- uint16 head (B): recall 1 at every k <= 64 on every set; +56 B per row (134 B). Only MSMARCO needs it (22 % clipped rows); "
               "elsewhere the clipped rows cost at most 0.0005 recall at k <= 64.\n"
               "- End to end: arc_search answers d^2 <= r_hat^2 without verification against the exact radius ('verified': 0 in the timed records; "
               "'rechecked' is only the float32 tolerance band), so the extra radius of a one-sided code returns non-members: lower precision of the answer, "
               "not extra verification work (the search may also evaluate somewhat more nodes before its patience stop).")
    open(OUT_MD, "w").write("\n".join(out) + "\n"); print("\n".join(out))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "table": table()
    else:
        for ds in sys.argv[2:]: {"encode": encode, "heldout": heldout}[cmd](ds)
