"""
节点权重计算
公式：weight = 0.6 × interest_score + 0.3 × (1 - norm_travel_time) + 0.1 × (1 - norm_cost)
拥挤度惩罚：crowding_index > 0.8 时乘以惩罚系数 0.3
"""

INTEREST_WEIGHT = 0.6
TRAVEL_TIME_WEIGHT = 0.3
COST_WEIGHT = 0.1
CROWDING_THRESHOLD = 0.8
CROWDING_PENALTY = 0.3

# 归一化参考值（可根据实际数据调整）
MAX_TRAVEL_MINUTES = 120.0   # 最大交通时间（分钟）
MAX_COST = 500.0             # 最大费用（元）


def normalize_travel_time(minutes: float) -> float:
    """将交通时间归一化到 [0, 1]"""
    return min(minutes / MAX_TRAVEL_MINUTES, 1.0)


def normalize_cost(cost: float) -> float:
    """将费用归一化到 [0, 1]"""
    return min(cost / MAX_COST, 1.0)


def compute_node_weight(
    interest_score: float,
    travel_time_minutes: float,
    cost: float,
    crowding_index: float = 0.0,
) -> float:
    """
    计算景点节点权重。
    :param interest_score: 兴趣匹配度 [0, 1]，来自推荐引擎
    :param travel_time_minutes: 到达该景点的交通时间（分钟）
    :param cost: 景点费用（元）
    :param crowding_index: 拥挤度 [0, 1]，超过 0.8 触发惩罚
    :return: 节点权重得分 [0, 1]
    """
    norm_time = normalize_travel_time(travel_time_minutes)
    norm_cost = normalize_cost(cost)

    # 交通时间越短越好，费用越低越好，所以取反
    weight = (
        INTEREST_WEIGHT * interest_score
        + TRAVEL_TIME_WEIGHT * (1.0 - norm_time)
        + COST_WEIGHT * (1.0 - norm_cost)
    )

    # 拥挤度惩罚
    if crowding_index > CROWDING_THRESHOLD:
        weight *= CROWDING_PENALTY

    return round(weight, 6)
