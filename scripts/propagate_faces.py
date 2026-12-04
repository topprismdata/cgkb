#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用学到的注意力权重做标签传播，生成社区面（可判定的读出）"""
import json, sys, math, warnings
warnings.filterwarnings('ignore')
import numpy as np, torch
import torch.nn as nn, torch.nn.functional as F

def main(graph_npz, model_pt, out_prefix, layers=3):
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
    em={'A':np.r_[A[ea],A[eb]]+1,'H':np.r_[H[ea],H[eb]]+1,'M':np.r_[HM[ea],HM[eb]]+1,'O':np.r_[HMO[ea],HMO[eb]]+1}
    em={k:torch.from_numpy(v.astype(np.int64)) for k,v in em.items()}
    src=np.r_[ea,eb]; dst=np.r_[eb,ea]
    src_t=torch.from_numpy(src.astype(np.int64)); dst_t=torch.from_numpy(dst.astype(np.int64))
    distT=torch.from_numpy(np.r_[dist,dist].astype(np.float32)).unsqueeze(1)
    sameT=torch.from_numpy(np.r_[same,same].astype(np.float32))
    class SimNet(nn.Module):
        def __init__(self,nA,nH,nM,nO,ed=8):
            super().__init__()
            self.eA=nn.Embedding(nA,ed,padding_idx=0); self.eH=nn.Embedding(nH,ed,padding_idx=0)
            self.eM=nn.Embedding(nM,ed,padding_idx=0); self.eO=nn.Embedding(nO,ed,padding_idx=0)
            din=1+4+4*ed
            self.sim=nn.Sequential(nn.Linear(din,32),nn.ReLU(),nn.Linear(32,1))
        def forward(self):
            ef=torch.cat([distT,sameT,self.eA(em['A']),self.eH(em['H']),self.eM(em['M']),self.eO(em['O'])],1)
            return self.sim(ef).squeeze(-1)
    sim=SimNet(nA,nH,nM,nO)
    state=torch.load(model_pt,map_location='cpu')
    sim.load_state_dict({k:v for k,v in state.items() if k.startswith(('eA','eH','eM','eO','sim'))})
    sim.eval()
    with torch.no_grad():
        raw=sim().numpy()
    # 软归一（按目标节点）
    wmax=np.full(N,-np.inf); np.maximum.at(wmax,dst,raw)
    wexp=np.exp(raw-wmax[dst]); wsum=np.zeros(N); np.add.at(wsum,dst,wexp)
    w=wexp/(wsum[dst]+1e-12)
    D=np.zeros((N,L),dtype=np.float32)
    for i,l in enumerate(label):
        if l>=0: D[i,l]=1.0
    for _ in range(layers):
        Dn=np.zeros_like(D)
        np.add.at(Dn,dst,D[src]*w[:,None])
        s=Dn.sum(1,keepdims=True)
        D=Dn/(s+1e-12)
    pred=D.argmax(1); mass=D.sum(1)
    pred=np.where(mass>0.02,pred,-1)
    np.save(f'{out_prefix}-prop-pred.npy',pred)
    np.save(f'{out_prefix}-prop-mass.npy',mass)
    from collections import Counter
    c=Counter(pred[pred>=0].tolist())
    print('assigned units:', (pred>=0).sum(), '/', N, '| classes:', len(c),
          '| top share %.1f%%'%(c.most_common(1)[0][1]/max(1,(pred>=0).sum())*100))

if __name__=='__main__':
    main(sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]) if len(sys.argv)>4 else 3)
