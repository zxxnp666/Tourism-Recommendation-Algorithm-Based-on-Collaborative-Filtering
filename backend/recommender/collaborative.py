"""
协同过滤推荐引擎（SVD 矩阵分解，纯 Python + NumPy 实现）
不依赖 scikit-surprise，兼容所有 Python 版本
"""
import logging
import pickle
from pathlib import Path
from typing import List, Tuple, Optional

import numpy as np

logger = logging.getLogger(__name__)
MODEL_PATH = Path("backend/recommender/svd_model.pkl")


class SimpleSVD:
    """
    基于随机梯度下降的矩阵分解推荐模型（类 SVD++ 简化版）
    """

    def __init__(self, n_factors: int = 20, n_epochs: int = 30,
                 lr: float = 0.005, reg: float = 0.02):
        self.n_factors = n_factors
        self.n_epochs = n_epochs
        self.lr = lr
        self.reg = reg
        self.user_factors = {}
        self.item_factors = {}
        self.user_bias = {}
        self.item_bias = {}
        self.global_mean = 3.0
        self._user_index = {}
        self._item_index = {}

    def fit(self, ratings: List[Tuple[str, str, float]]):
        if not ratings:
            return self

        scores = [r[2] for r in ratings]
        self.global_mean = float(np.mean(scores))

        # 建立索引
        users = list({r[0] for r in ratings})
        items = list({r[1] for r in ratings})
        self._user_index = {u: i for i, u in enumerate(users)}
        self._item_index = {it: i for i, it in enumerate(items)}

        n_users, n_items = len(users), len(items)
        rng = np.random.default_rng(42)

        # 初始化因子矩阵
        U = rng.normal(0, 0.1, (n_users, self.n_factors))
        V = rng.normal(0, 0.1, (n_items, self.n_factors))
        bu = np.zeros(n_users)
        bv = np.zeros(n_items)

        for _ in range(self.n_epochs):
            for uid_str, iid_str, r in ratings:
                u = self._user_index[uid_str]
                i = self._item_index[iid_str]
                pred = self.global_mean + bu[u] + bv[i] + np.dot(U[u], V[i])
                err = r - pred
                # 更新偏置
                bu[u] += self.lr * (err - self.reg * bu[u])
                bv[i] += self.lr * (err - self.reg * bv[i])
                # 更新因子
                U[u] += self.lr * (err * V[i] - self.reg * U[u])
                V[i] += self.lr * (err * U[u] - self.reg * V[i])

        # 存储为字典方便查找
        for uid_str, idx in self._user_index.items():
            self.user_factors[uid_str] = U[idx]
            self.user_bias[uid_str] = bu[idx]
        for iid_str, idx in self._item_index.items():
            self.item_factors[iid_str] = V[idx]
            self.item_bias[iid_str] = bv[idx]

        return self

    def predict(self, uid_str: str, iid_str: str) -> float:
        uf = self.user_factors.get(uid_str)
        vf = self.item_factors.get(iid_str)
        bu = self.user_bias.get(uid_str, 0.0)
        bv = self.item_bias.get(iid_str, 0.0)
        if uf is None or vf is None:
            return self.global_mean
        score = self.global_mean + bu + bv + float(np.dot(uf, vf))
        return float(np.clip(score, 1.0, 5.0))

    def rmse(self, ratings: List[Tuple[str, str, float]]) -> float:
        if not ratings:
            return 999.0
        errors = [(r - self.predict(u, i)) ** 2 for u, i, r in ratings]
        return float(np.sqrt(np.mean(errors)))


def train_model(ratings: List[Tuple[str, str, float]]) -> float:
    if len(ratings) < 5:
        logger.warning("评分数据不足5条，跳过训练")
        return 999.0

    # 简单 80/20 分割
    split = int(len(ratings) * 0.8)
    train, test = ratings[:split], ratings[split:]

    model = SimpleSVD(n_factors=20, n_epochs=30)
    model.fit(train)
    rmse = model.rmse(test)
    logger.info(f"SVD 训练完成，RMSE={rmse:.4f}")

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model, f)

    return rmse


def load_model() -> Optional[SimpleSVD]:
    if not MODEL_PATH.exists():
        return None
    with open(MODEL_PATH, "rb") as f:
        return pickle.load(f)


def predict_scores(user_id: int, poi_ids: List[int]) -> List[Tuple[int, float]]:
    model = load_model()
    if model is None:
        return []

    uid = str(user_id)
    results = [(poi_id, model.predict(uid, str(poi_id))) for poi_id in poi_ids]
    results.sort(key=lambda x: x[1], reverse=True)
    return results


def get_all_ratings_from_db(db_session) -> List[Tuple[str, str, float]]:
    from backend.models.rating import Rating
    ratings = db_session.query(Rating).all()
    return [(str(r.user_id), str(r.poi_id), r.score) for r in ratings]
