"""CB-GCN 与 Plain GCN 的独立实现（基于论文描述，非严格复现）。

对应论文《众源地理数据驱动的社区管辖范围生成》(郑聪等, 2024)：
- 式(1)  关联点位特征初始化（社区点位占比 argmax；无点位 → 均匀初始化）
- 式(7)  sim_ij = MLP(concat(a_i, rc_i, rc_j, d_ij))  空间邻近度
- 式(8)  h^{l+1}_i = σ( Σ_{j∈N(i)} sim_ij · W · h^l_j )  加权图卷积
- 式(9)  p_i = argmax softmax(z_i)
- 式(10) L = -Σ_j h0_{i,j} ln z_{i,j}
- 式(11) b_c = ∪ {i.g | p_i = c}

**本实现与论文的偏离（论文未披露处，全部显式记录，非静默选择）**：
1. 论文把 AOI/路网块面唯一 ID 独热编码后接全连接层；本实现用**嵌入查表**
   （等价于 one-hot × 线性层，但内存可控：|A|+|H|+|M|+|O| 可达数千，
   边表用稠密 one-hot 会到 10^9 量级）。
2. 论文未说明式(8) 是否含自环。本实现**默认含自环**（标准 GCN 做法），
   可用 `self_loop=False` 关闭。
3. 论文未披露训练损失是否只在有标签节点上计算。本实现提供两种：
   `loss_scope='labeled'`（仅 V_p 参与，默认）或 `'all'`（V_n 用均匀软标签）。
4. 论文未披露式(11) 之后的后处理（去噪/边界平滑）细节。本实现**不做后处理**，
   并在评价中单独报告"未后处理"的事实。
5. 论文未披露社区类别空间在训练/测试社区间的适配方式。本实现：输出层覆盖**全部**
   社区类别（train+test），训练只在 train 社区的标签节点上计算损失 —— 属于
   transductive 设置，已在报告中标明。

坐标与距离：全部在局部等距投影的 km 平面内计算；d_ij 按论文"根据距离的最大值归一化"。
"""
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


class CBGCN(nn.Module):
    """CB-GCN：表示层 → 近邻度计算层 → 高层表征生成层 → 节点分类层。"""

    def __init__(self, n_communities, n_aoi, n_road, r=64, n_layers=3,
                 self_loop=True, dropout=0.0, activation='sigmoid'):
        super().__init__()
        self.activation = activation
        self.n_comm = n_communities
        self.r = r
        self.n_layers = n_layers
        self.self_loop = self_loop

        # 节点侧：关联点位特征（式1 的独热/均匀初始化）→ r 维稠密表示
        self.node_proj = nn.Linear(n_communities, r)
        # ID 嵌入（等价 one-hot + 线性层，见模块 docstring 偏离 1）
        self.emb_aoi = nn.Embedding(max(n_aoi, 1), r)
        self.emb_road = nn.Embedding(max(n_road, 1), r)
        # 近邻度 MLP（式7）：输入 = a_i ⊕ rc_i ⊕ rc_j ⊕ d_ij
        # 维度：a_i(r) + rc_i(r) + rc_j(r) + d_ij(1) = 3r+1
        self.sim_mlp = nn.Sequential(
            nn.Linear(r * 3 + 1, r), nn.ReLU(), nn.Linear(r, 1))
        # 图卷积权重 W（式8）
        self.W = nn.Parameter(torch.empty(r, r))
        nn.init.xavier_uniform_(self.W)
        # 分类层（式9 前）：concat(h^0, h^L) → 2n 维 → n 维
        self.classifier = nn.Linear(n_communities + r, n_communities)
        self.dropout = dropout

    def _act(self, x):
        # 论文只写 σ，未披露具体函数。'sigmoid' 是字面读法，'relu' 是标准 GNN 做法。
        return torch.sigmoid(x) if self.activation == 'sigmoid' else F.relu(x)

    def forward(self, h0, edge_index, edge_attr_ctx, aoi_id, road_id, dist):
        """h0: (N, n_comm) 节点初始关联点位特征；edge_* 描述边。"""
        # ---- 表示层：节点关联点位特征 + 边上的语义特征稠密表示 ----
        h = F.relu(self.node_proj(h0))
        # ---- 空间邻近度（式7）----
        ai = self.emb_aoi(aoi_id)            # (N, r)
        ri = self.emb_road(road_id)          # (N, r)  rc = concat(h,m,o) 的联合嵌入
        src, dst = edge_index[0], edge_index[1]
        e_in = torch.cat([ai[src], ri[src], ri[dst], dist.unsqueeze(1)], dim=1)
        sim = self.sim_mlp(e_in).squeeze(-1)  # (E,)
        # ---- 高层表征生成（式8）----
        for _ in range(self.n_layers):
            msg = h[dst] * sim.unsqueeze(1)   # sim_ij · h_j
            agg = torch.zeros_like(h)
            agg.index_add_(0, src, msg)
            if self.self_loop:
                agg = agg + h
            h = self._act(torch.matmul(agg, self.W))
            if self.dropout:
                h = F.dropout(h, p=self.dropout, training=self.training)
        # ---- 节点分类层（式9 前）----
        z = self.classifier(torch.cat([h0, h], dim=1))
        return z


class PlainGCN(nn.Module):
    """Plain GCN 基线：同样的数据预处理，但只用关联点位特征做聚合，
    不用 AOI / 路网块面特征计算相似度（论文 §3.1 基准实验 (5)）。"""

    def __init__(self, n_communities, r=64, n_layers=3, dropout=0.0,
                 activation='sigmoid'):
        super().__init__()
        self.activation = activation
        self.node_proj = nn.Linear(n_communities, r)
        self.W = nn.Parameter(torch.empty(r, r))
        nn.init.xavier_uniform_(self.W)
        self.classifier = nn.Linear(n_communities + r, n_communities)
        self.n_layers = n_layers
        self.dropout = dropout

    def forward(self, h0, edge_index, edge_attr_ctx=None, aoi_id=None,
                road_id=None, dist=None):
        h = F.relu(self.node_proj(h0))
        src, dst = edge_index[0], edge_index[1]
        deg = torch.zeros(h.shape[0], device=h.device)
        deg.index_add_(0, src, torch.ones(src.shape[0], device=h.device))
        deg_inv = torch.pow(deg.clamp(min=1), -0.5)
        for _ in range(self.n_layers):
            msg = h[dst] * deg_inv[src].unsqueeze(1) * deg_inv[dst].unsqueeze(1)
            agg = torch.zeros_like(h)
            agg.index_add_(0, src, msg)
            h = (torch.sigmoid(torch.matmul(agg, self.W)) if self.activation == 'sigmoid'
                 else F.relu(torch.matmul(agg, self.W)))
            if self.dropout:
                h = F.dropout(h, p=self.dropout, training=self.training)
        z = self.classifier(torch.cat([h0, h], dim=1))
        return z


def soft_cross_entropy(z, target):
    """式(10)：L = -Σ_j h0_{i,j} ln z_{i,j}（target 可为软标签）。"""
    logp = F.log_softmax(z, dim=1)
    return -(target * logp).sum(dim=1)


def train_model(model, h0, edge_index, aoi_id, road_id, dist, labels,
                loss_scope='labeled', lr=5e-3, weight_decay=5e-4,
                epochs=500, seed=0, device='cpu', verbose=False):
    """训练循环。labels: (N,) 节点真值社区索引（-1 表示无标签）。"""
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = model.to(device)
    opt = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=weight_decay)
    h0d = torch.as_tensor(h0, dtype=torch.float32, device=device)
    eid = torch.as_tensor(edge_index, dtype=torch.long, device=device)
    aid = torch.as_tensor(aoi_id, dtype=torch.long, device=device)
    rid = torch.as_tensor(road_id, dtype=torch.long, device=device)
    dd = torch.as_tensor(dist, dtype=torch.float32, device=device)
    lab = torch.as_tensor(labels, dtype=torch.long, device=device)
    n_comm = h0.shape[1]

    if loss_scope == 'labeled':
        mask = lab >= 0
        tgt = torch.zeros(h0d.shape[0], n_comm, device=device)
        idx = torch.nonzero(mask).squeeze(1)
        if idx.numel():
            tgt[idx, lab[idx]] = 1.0
    else:
        tgt = h0d
    history = []
    for ep in range(epochs):
        model.train()
        opt.zero_grad()
        z = model(h0d, eid, None, aid, rid, dd)
        per_node = soft_cross_entropy(z, tgt)
        if loss_scope == 'labeled':
            loss = per_node[mask].mean() if mask.any() else per_node.sum() * 0.0
        else:
            loss = per_node.mean()
        loss.backward()
        opt.step()
        history.append(float(loss.item()))
        if verbose and ep % 100 == 0:
            print(f'  epoch {ep:4d} loss {loss.item():.4f}')
    model.eval()
    with torch.no_grad():
        z = model(h0d, eid, None, aid, rid, dd)
        pred = z.argmax(dim=1).cpu().numpy()
        prob = torch.softmax(z, dim=1).cpu().numpy()
    return {'pred': pred, 'prob': prob, 'loss_history': history,
            'final_loss': history[-1] if history else None}


def build_h0(node_point_counts, n_communities):
    """式(1)：c_i = argmax_c |P_c^i| / Σ_c' |P_c'|^i；无点位 → 均匀初始化。

    node_point_counts: (N, n_comm) 各节点内各社区的带标签点位数量。
    返回 (N, n_comm) 行和为 1 的初始特征。
    """
    s = node_point_counts.sum(axis=1, keepdims=True)
    h0 = np.zeros_like(node_point_counts, dtype=np.float32)
    labeled = s[:, 0] > 0
    if labeled.any():
        h0[labeled] = node_point_counts[labeled] / s[labeled]
    if (~labeled).any():
        h0[~labeled] = 1.0 / n_communities
    return h0
