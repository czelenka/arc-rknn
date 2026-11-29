"""First N queries of a query .fbin and of the matching RkNN truth file (the baselines time a subset of the test half).
Usage: python p22_subset.py N query_in gt_in query_out gt_out   (prints the number of queries written; stdlib only)
fbin: u32 n, u32 d, n*d f32.  rknn_gt: u32 nq, u32 offsets[nq+1], u32 ids[total], f32 dists[total]."""
import array, struct, sys

n_want, qin, gin, qout, gout = int(sys.argv[1]), *sys.argv[2:6]
with open(qin, "rb") as f:
    n, d = struct.unpack("II", f.read(8))
    n_use = min(n, n_want)
    data = f.read(n_use * d * 4)
with open(qout, "wb") as f:
    f.write(struct.pack("II", n_use, d)); f.write(data)
with open(gin, "rb") as f:
    nq = struct.unpack("I", f.read(4))[0]
    assert nq == n, f"{gin}: {nq} queries, {qin}: {n}"
    off = array.array("I"); off.frombytes(f.read(4 * (nq + 1)))
    tot = off[nq]
    ids = array.array("I"); ids.frombytes(f.read(4 * tot))
    ds = array.array("f"); ds.frombytes(f.read(4 * tot))
m = off[n_use]
with open(gout, "wb") as f:
    f.write(struct.pack("I", n_use)); array.array("I", off[: n_use + 1]).tofile(f)
    array.array("I", ids[:m]).tofile(f); array.array("f", ds[:m]).tofile(f)
print(n_use)
