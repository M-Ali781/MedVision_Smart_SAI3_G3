import sys; sys.path.insert(0,'medvision_research')
import hashlib, numpy as np, pandas as pd
from pathlib import Path
from PIL import Image
from mvr import data as D
from sklearn.model_selection import StratifiedGroupKFold
busi=D.load_busi(); root=D.busi_dir(); df=busi.df
def emp(i):
    g=np.asarray(Image.open(root/i).convert('RGB').convert('L').resize((16,16),Image.Resampling.BILINEAR)); return hashlib.sha256(np.packbits(g>g.mean()).tobytes()).hexdigest()
h=np.array([emp(i) for i in df.id]); print(len(set(h)))
def compter(gr):
    f=[te for _,te in StratifiedGroupKFold(10,shuffle=True,random_state=42).split(np.zeros(len(df)),df.classe,groups=gr)]
    te,va,tr=f[0],f[1],np.concatenate(f[2:]); G=df.group.to_numpy(); return len(tr),len(va),len(te),int(np.isin(G[te],G[tr]).sum()),int(np.isin(G[va],G[tr]).sum())
print(compter(h), compter(df.group.to_numpy()))
f=[te for _,te in StratifiedGroupKFold(10,shuffle=True,random_state=42).split(np.zeros(len(df)),df.classe)] if False else None
from sklearn.model_selection import StratifiedKFold
F=[te for _,te in StratifiedKFold(10,shuffle=True,random_state=42).split(np.zeros(len(df)),df.classe)]; G=df.group.to_numpy(); tr=np.concatenate(F[2:]); print('aleatoire',int(np.isin(G[F[0]],G[tr]).sum()),len(F[0]))
