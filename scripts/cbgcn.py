#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段3：CB-GCN 风格模型（逐单元分类）+ 训练 + 无真值评测（块ID嵌入版）"""
import json, sys, math, warnings
warnings.filterwarnings('ignore')
import numpy as np, torch
import torch.nn as nn, torch.nn.functional as F

def run(graph_npz, out_prefix, holdout_frac=0.2, seed=0, epochs=300):
    d=np.load(graph_npz)
    ea,eb,label=d['ea'],d['eb'],d['label']
    A,H,HM,HMO=d['A'],d['H'],d['HM'],d['HMO']
    cx,cy=d['cx'],d['cy']
    N=len(cx); L=int(label.max())+1
    nA=int(A.max())+2; nH=int(H.max())+2; nM=int(HM.max())+2; nO=int(HMO.max())+2
    rng=np.random.RandomState(seed)
    present=np.unique(label[label>=0])
    hold=rng.choice(present,size=max(0,int(len(present)*holdout_frac)),replace=False)
    holdset=set(hold.tolist())
    train_mask=np.array([(l>=0 and l not in holdset) for l in label])
    test_mask=np.array([(l>=0 and l in holdset) for l in label])
    h0=np.full((N,L),1.0/L,dtype=np.float32)
    for i,l in enumerate(label):
        if l>=0: h0[i]=0; h0[i,l]=1
    dist=np.hypot((cx[ea]-cx[eb])*111320*math.cos(math.radians(28.2)),(cy[ea]-cy[eb])*110540)
    dist=dist/(dist.max()+1e-9)
    src=np.r_[ea,eb]; dst=np.r_[eb,ea]
    same=np.stack([(A[ea]==A[eb]).astype(np.float32),(H[ea]==H[eb]).astype(np.float32),
                   (HM[ea]==HM[eb]).astype(np.float32),(HMO[ea]==HMO[eb]).astype(np.float32)],1)
    edge_meta={'A':np.r_[A[ea],A[eb]]+1,'H':np.r_[H[ea],H[eb]]+1,'M':np.r_[HM[ea],HM[eb]]+1,'O':np.r_[HMO[ea],HMO[eb]]+1}
    edge_meta={k:torch.from_numpy(v.astype(np.int64)) for k,v in edge_meta.items()}
    distT=torch.from_numpy(np.r_[dist,dist].astype(np.float32)).unsqueeze(1)
    sameT=torch.from_numpy(np.r_[same,same].astype(np.float32))
    src_t=torch.from_numpy(src.astype(np.int64)); dst_t=torch.from_numpy(dst.astype(np.int64))
    h0_t=torch.from_numpy(h0); y=torch.from_numpy(label.astype(np.int64)); tm=torch.from_numpy(train_mask)
    class Net(nn.Module):
        def __init__(self,hid=64,ed=8):
            super().__init__()
            self.eA=nn.Embedding(nA,ed,padding_idx=0); self.eH=nn.Embedding(nH,ed,padding_idx=0)
            self.eM=nn.Embedding(nM,ed,padding_idx=0); self.eO=nn.Embedding(nO,ed,padding_idx=0)
            din=1+4+4*ed
            self.sim=nn.Sequential(nn.Linear(din,32),nn.ReLU(),nn.Linear(32,1))
            self.Ws=nn.ModuleList([nn.Linear(L if i==0 else hid,hid) for i in range(3)])
            self.cls=nn.Linear(L+hid,L)
        def forward(self,h0):
            ef=torch.cat([distT,sameT,self.eA(edge_meta['A']),self.eH(edge_meta['H']),
                          self.eM(edge_meta['M']),self.eO(edge_meta['O'])],1)
            raw=self.sim(ef).squeeze(-1)
            wmax=torch.zeros(N); wmax.index_reduce_(0,dst_t,raw,'amax',include_self=False)
            wexp=torch.exp(raw-wmax[dst_t])
            wsum=torch.zeros(N); wsum.index_add_(0,dst_t,wexp)
            wn=(wexp/(wsum[dst_t]+1e-9))[:,None]
            h=h0
            for w in self.Ws:
                msg=w(h)[dst_t]
                out=torch.zeros(N,msg.shape[1]); out.index_add_(0,dst_t,msg*wn)
                h=F.relu(out)
            z=F.softmax(self.cls(torch.cat([h0,h],1)),1)
            return z,h
    model=Net(); opt=torch.optim.Adam(model.parameters(),lr=5e-3,weight_decay=5e-4)
    for ep in range(epochs):
        opt.zero_grad(); z,h=model(h0_t)
        loss=F.nll_loss(torch.log(z+1e-9)[tm],y[tm])
        loss.backward(); opt.step()
        if ep%100==0: print('ep',ep,'loss',float(loss))
    with torch.no_grad():
        z,h2=model(h0_t)
        z=z.numpy(); h2=h2.numpy()
    pred=z.argmax(1); pred_h=h2.argmax(1)
    np.save(f'{out_prefix}-h.npy',h2)
    acc_train=(pred[train_mask]==label[train_mask]).mean() if train_mask.any() else float('nan')
    acc_test=(pred[test_mask]==label[test_mask]).mean() if test_mask.any() else float('nan')
    torch.save(model.state_dict(), f'{out_prefix}-model.pt')
    np.save(f'{out_prefix}-pred.npy',pred)
    json.dump({'seed':seed,'N':N,'classes':L,'train':int(train_mask.sum()),'test':int(test_mask.sum()),
               'acc_train':float(acc_train),'acc_test':float(acc_test),'edges':int(len(ea))},
              open(f'{out_prefix}-metrics.json','w'),ensure_ascii=False)
    print(f'seed {seed}: 训练acc {acc_train:.3f} 留出acc {acc_test:.3f}')

if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],float(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]) if len(sys.argv)>5 else 300)
