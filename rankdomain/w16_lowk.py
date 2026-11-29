# How often the steps of the k-distance curve below k = 8 exceed 255 lattice steps (the range of a
# one-byte head increment, step u = 0.005 / m with m the MLE LID over 256 neighbours), on a 50,000-point sample of an exact table.
#   python rankdomain/w16_lowk.py data/cache/rd_sift_knn512.npy
# SIFT: any step among k = 1..8 above 255 for 0.715 of the points (r_1 -> r_2 alone 0.629), among k = 8..64 0.005; r_1 = 0 for 0.028.
import numpy as np, sys
for name in sys.argv[1:]:
    T=np.load(name, mmap_mode='r'); n=T.shape[0]
    rng=np.random.default_rng(0); idx=np.sort(rng.choice(n,50000,replace=False))
    R=np.asarray(T[idx,:256],dtype=np.float64)
    if R[:,5].mean()>R[:,5].std()*0 and np.median(R[:,255])>1e3 and 'D2' in name: R=np.sqrt(R)
    R=np.maximum(R,1e-12); L=np.log(R)
    m=255.0/np.sum(L[:,255:256]-L[:,:255],axis=1); m=np.clip(m,2,100)   # MLE LID over 256 NN
    u=0.005/m
    st=np.diff(L,axis=1)/u[:,None]            # step k -> k+1 in lattice steps, column j is k=j+1 -> j+2
    low=st[:,:7]; head=st[:,7:63]
    print(name, 'median m',np.median(m))
    print(' share of points with a step > 255 among k=1..8:',(low>255).any(1).mean(), ' among k=8..64:',(head>255).any(1).mean())
    print(' per step k->k+1 share >255:',[round(float((st[:,j]>255).mean()),3) for j in range(8)])
    print(' zero r_1 share:',(R[:,0]<=1e-12).mean())
