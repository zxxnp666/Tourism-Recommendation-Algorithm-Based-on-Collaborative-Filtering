"""
贪心路线生成算法（替代 BFS，速度更快）
每次从候选景点中选择权重最高的未访问景点加入路线
"""
import math
from typing import List, Tuple


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """计算两点间球面距离（km）"""
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def estimate_travel_minutes(distance_km: float, travel_mode: str = "步行") -> float:
    speed_kmh = {"步行": 5.0, "驾车": 40.0, "公交": 20.0}.get(travel_mode, 5.0)
    return (distance_km / speed_kmh) * 60.0


def bfs_generate_routes(
    poi_candidates: List[dict],
    max_pois: int = 6,
    max_routes: int = 1,
    travel_mode: str = "步行",
) -> List[List[dict]]:
    """
    贪心路线生成：从权重最高的起点出发，每步选择距离和权重综合最优的下一个景点。
    """
    if not poi_candidates:
        return []

    # 按权重降序，取前12个候选
    candidates = sorted(poi_candidates, key=lambda x: x["node_weight"], reverse=True)[:12]

    if not candidates:
        return []

    route = [candidates[0]]
    visited = {candidates[0]["id"]}

    while len(route) < max_pois:
        last = route[-1]
        best = None
        best_score = -1

        for poi in candidates:
            if poi["id"] in visited:
                continue
            dist = haversine_distance(
                last["latitude"], last["longitude"],
                poi["latitude"], poi["longitude"],
            )
            travel_min = estimate_travel_minutes(dist, travel_mode)
            # 综合评分：兴趣权重 - 距离惩罚
            score = poi["node_weight"] - (travel_min / 120.0) * 0.3
            if score > best_score:
                best_score = score
                best = {**poi, "travel_minutes": travel_min}

        if best is None or best_score < 0.05:
            break
        route.append(best)
        visited.add(best["id"])

    return [route] if route else []
