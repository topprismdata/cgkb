#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自监督学习边相似度（同块/AOI=1），再传播标签生成面（含锚点保持）"""
import json, sys, math, warnings
warnings.filterwarnings('ignore')
import numpy as np, torch
import torch.nn as nn, torch.nn.functional as F

def main(graph_npz, out_prefix, epochs=300, lam=1.0):
    d=np.load(graph_npz)
    ea,eb,label=d['ea'],d['eb'],d['label']
    A,H,HM,HMO=d['A'],d['H'],d['HM'],d['HMO']
    cx,cy=d['cx'],d['cy']
    N=len(cx); L=int(label.max())+1
    nA=int(A.max())+2; nH=int(H.max())+2; nM=int(HM.max())+2; nO=int(HMO.max())+2
    dist=np.hypot((cx[ea]-cx[eb])*111320*math.cos(math.radians(28.2)),(cy[ea]-cy[eb])*110540)
    dist=dist/(dist.max()+1e-9)
    same=np.stack([(A[ea]==A[eb]).astype(np.float32),(H[ea]==H[eb]).astype(np.float32),
                   (HM[ea]==HM[eb]).astype(np.float32),(HMO[ea]==HMO[eb]).astype(np.float32)],1)
    # 自监督目标：同 O 块或同 AOI → 正；跨 H 块 → 负
    y=((HMO[ea]==HMO[eb])|(A[ea]==A[eb])).astype(np.float32)
    em={'A':np.r_[A[ea],A[eb]]+1,'H':np.r_[H[ea],H[eb]]+1,'M':np.r_[HM[ea],HM[eb]]+1,'O':np.r_[HMO[ea],HMO[eb]]+1}
    em={k:torch.from_numpy(v.astype(np.int64)) for k,v in em.items()}
    src=np.r_[ea,eb]; dst=np.r_[eb,ea]
    src_t=torch.from_numpy(src.astype(np.int64)); dst_t=torch.from_numpy(dst.astype(np.int64))
    distT=torch.from_numpy(np.r_[dist,dist].astype(np.float32)).unsqueeze(1)
    sameT=torch.from_numpy(np.r_[same,same].astype(np.float32))
    yT=torch.from_numpy(np.r_[y,y].astype(np.float32))
    class SimNet(nn.Module):
        def __init__(self,ed=8):
            super().__init__()
            self.eA=nn.Embedding(nA,ed,padding_idx=0); self.eH=nn.Embedding(nH,ed,padding_idx=0)
            self.eM=nn.Embedding(nM,ed,padding_idx=0); self.eO=nn.Embedding(nO,ed,padding_idx=0)
            din=1+4+4*ed
            self.sim=nn.Sequential(nn.Linear(din,32),nn.ReLU(),nn.Linear(32,1))
        def forward(self):
            ef=torch.cat([distT,sameT,self.eA(em['A']),self.eH(em['H']),self.eM(em['M']),self.eO(em['O'])],1)
            return self.sim(ef).squeeze(-1)
    m=SimNet(); opt=torch.optim.Adam(m.parameters(),lr=1e-2)
    for ep in range(epochs):
        opt.zero_grad()
        logit=m()
        loss=F.binary_cross_entropy_with_logits(logit,yT)
        loss.backward(); opt.step()
        if ep%100==0: print('ep',ep,'bce',float(loss))
    with torch.no_grad(): raw=m().numpy()
    w=np.exp(raw - raw.max()); wsum=np.zeros(N)
    np.add.at(wsum,dst,w); wn=w/(wsum[dst]+1e-12)
    D=np.zeros((N,L),dtype=np.float32)
    for i,l in enumerate(label):
        if l>=0: D[i,l]=1.0
    h0=D.copy()
    for _ in range(3):
        Dn=np.zeros_like(D); np.add.at(Dn,dst,D[src]*wn[:,None])
        s=Dn.sum(1,keepdims=True); D=Dn/(s+1e-12)
    score=D+lam*h0
    pred=score.argmax(1)
    pred=np.where(score.max(1)>0.05,pred,-1)
    np.save(f'{out_prefix}-pred.npy',pred)
    from collections import Counter
    c=Counter(pred[pred>=0].tolist())
    anc=np.nonzero(label>=0)[0]
    print('assigned:',(pred>=0).sum(),'| classes:',len(c),'| top share %.1f%%'%(c.most_common(1)[0][1]/max(1,(pred>=0).sum())*100),
          '| anchor kept %.3f'%(pred[anc]==label[anc]).mean())

if __name__=='__main__':
    main(sys.argv[1],sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 300,float(sys.argv[4]) if len(sys.argv)>4 else 1.0)
