# 设计文档

## 概述

本系统是一个基于协同过滤的个性化旅游路线生成系统，采用 Web 前端 + Python FastAPI 后端的架构。核心能力包括：用户行为数据驱动的协同过滤推荐、BFS 动态权重路线规划、实时人数监测与拥挤预警，以及高德地图 API 集成的路线可视化。系统为每位用户生成三类定制路线：美食探索线、景点游览线、复合体验线。

---

## 架构

```mermaid
graph TB
    subgraph 前端 Web
        A[用户界面 Vue 3]
        B[地图组件 高德地图 JS SDK]
        C[路线展示组件]
    end

    subgraph 后端 FastAPI
        D[用户认证模块]
        E[推荐引擎模块]
        F[路线规划模块]
        G[实时监测模块]
        H[数据管理模块]
    end

    subgraph 数据层
        I[MySQL 用户/景点数据]
        J[Redis 实时人数缓存]
    end

    subgraph 外部服务
        K[高德地图 API]
    end

    A --> D
    A --> E
    A --> F
    B --> K
    C --> F
    D --> I
    E --> I
    F --> K
    F --> J
    G --> J
    H --> I
    H --> K
```

---

## 组件与接口

### 后端模块划分

| 模块 | 路径 | 职责 |
|------|------|------|
| 用户认证 | `backend/api/auth.py` | 注册、登录、JWT 签发与验证 |
| 用户偏好 | `backend/api/preference.py` | 偏好设置、评分、收藏管理 |
| 景点管理 | `backend/api/poi.py` | 景点 CRUD、POI 数据导入 |
| 推荐引擎 | `backend/recommender/` | SVD++、内容过滤、冷启动切换 |
| 路线规划 | `backend/route_planner/` | BFS 候选路线生成、动态权重剪枝 |
| 实时监测 | `backend/monitor/` | 人数统计、拥挤度计算、Redis 缓存 |
| 数据采集 | `backend/crawler/` | 地图 API 调用、数据清洗、广告过滤 |

### 核心 API 接口

```
POST   /api/auth/register          注册
POST   /api/auth/login             登录
GET    /api/poi/list               获取景点列表
GET    /api/poi/{id}               获取景点详情
POST   /api/preference/save        保存用户偏好
POST   /api/preference/rate        提交景点评分
POST   /api/recommend/routes       生成推荐路线
GET    /api/monitor/crowding/{id}  获取景点实时拥挤度
```

---

## 数据模型

### User（用户）

```python
class User:
    id: int
    username: str
    email: str
    password_hash: str
    created_at: datetime
    preferences: UserPreference
```

### UserPreference（用户偏好）

```python
class UserPreference:
    user_id: int
    poi_types: List[str]       # 偏好景点类型标签
    travel_mode: str           # 出行方式：步行/驾车/公交
    budget: float              # 预算（元/天）
    trip_days: int             # 行程天数
```

### POI（景点）

```python
class POI:
    id: int
    name: str
    longitude: float
    latitude: float
    type_tags: List[str]       # 类型标签：美食/景区/民宿等
    rating: float              # 综合评分 1-5
    open_hours: str            # 开放时间
    max_capacity: int          # 最大承载人数
    feature_vector: List[float]  # 归一化特征向量（内容过滤用）
```

### Rating（评分记录）

```python
class Rating:
    user_id: int
    poi_id: int
    score: float               # 1-5 分
    created_at: datetime
```

### Route（路线）

```python
class Route:
    id: str
    route_type: str            # food / scenic / composite
    poi_sequence: List[POI]    # 有序景点列表
    total_distance: float      # 总距离（km）
    estimated_duration: float  # 预计游览时长（小时）
    estimated_cost: float      # 费用估算（元）
    node_scores: List[float]   # 各节点权重得分
```

### CrowdingData（拥挤度数据）

```python
class CrowdingData:
    poi_id: int
    current_count: int         # 当前人数
    crowding_index: float      # 拥挤度 = current_count / max_capacity
    updated_at: datetime
    is_estimated: bool         # 是否为历史均值估算
```

---

## 正确性属性

*属性（Property）是在系统所有有效执行中都应成立的特征或行为——本质上是对系统应做什么的形式化陈述。属性是人类可读规范与机器可验证正确性保证之间的桥梁。*

### 属性 1：路线节点权重单调性

*对于任意*两个景点节点 A 和 B，若 A 的兴趣匹配度高于 B、交通时间短于 B、费用低于 B，则 A 的节点权重得分必须高于 B。

**验证：需求 5.2**

---

### 属性 2：拥挤度阈值触发一致性

*对于任意*景点，当其拥挤度（current_count / max_capacity）超过 0.8 时，系统生成的路线中该景点的节点权重必须低于拥挤度未超过 0.8 时的权重。

**验证：需求 5.5、需求 6.3**

---

### 属性 3：三类路线类型完整性

*对于任意*用户请求，系统返回的路线集合必须包含且仅包含美食探索、景点游览、复合体验三种类型各一条。

**验证：需求 5.1**

---

### 属性 4：景点数据序列化往返一致性

*对于任意*合法的景点（POI）对象，将其序列化为 JSON 后再反序列化，所得对象与原对象在所有字段上必须等价。

**验证：需求 3.5、需求 8.5**

---

### 属性 5：冷启动策略切换正确性

*对于任意*用户，当其行为数据条数少于 5 时，系统必须使用内容过滤算法；当行为数据条数达到或超过 5 时，系统必须使用协同过滤算法。

**验证：需求 4.3、需求 4.4**

---

### 属性 6：拥挤度缓存时效性

*对于任意*景点的拥挤度数据，Redis 缓存中的数据时间戳与当前时间的差值必须不超过 300 秒（5 分钟）。

**验证：需求 6.1、需求 6.4**

---

### 属性 7：推荐景点过滤正确性

*对于任意*搜索或推荐请求，返回结果中不得包含拥挤度超过 80% 且未被标记为"可接受拥挤"的景点作为首选推荐。

**验证：需求 6.3**

---

### 属性 8：用户评分范围合法性

*对于任意*用户提交的景点评分，系统存储的评分值必须在 [1.0, 5.0] 区间内；超出范围的输入必须被拒绝并返回错误。

**验证：需求 2.3**

---

## 错误处理

| 场景 | 处理策略 |
|------|----------|
| 地图 API 调用失败 | 返回缓存数据，记录错误日志，界面提示"数据可能存在延迟" |
| 实时人数获取失败 | 使用历史均值替代，标记 `is_estimated=True`，界面显示延迟提示 |
| 推荐引擎无结果 | 降级为热门景点榜单推荐，记录降级日志 |
| POI 数据字段缺失 | 填充默认值，标记为待审核，不阻断整体导入流程 |
| JWT 令牌过期 | 返回 401，前端跳转登录页 |
| 数据库连接异常 | 返回 503，记录告警日志 |

---

## 测试策略

### 单元测试

使用 `pytest` 框架，覆盖以下模块：
- 用户注册/登录逻辑（含边界值：密码长度、用户名重复）
- 节点权重计算函数
- 拥挤度计算函数
- 数据清洗与广告过滤正则逻辑
- 冷启动策略切换逻辑

### 基于属性的测试（Property-Based Testing）

使用 `hypothesis` 库，每个属性测试运行不少于 100 次迭代。

每个属性测试必须使用以下格式注释：
`# Feature: tourism-route-system, Property {编号}: {属性描述}`

| 属性编号 | 测试内容 | 对应需求 |
|----------|----------|----------|
| 属性 1 | 节点权重单调性 | 需求 5.2 |
| 属性 2 | 拥挤度阈值触发一致性 | 需求 5.5、6.3 |
| 属性 3 | 三类路线类型完整性 | 需求 5.1 |
| 属性 4 | 景点数据序列化往返一致性 | 需求 3.5、8.5 |
| 属性 5 | 冷启动策略切换正确性 | 需求 4.3、4.4 |
| 属性 6 | 拥挤度缓存时效性 | 需求 6.1、6.4 |
| 属性 7 | 推荐景点过滤正确性 | 需求 6.3 |
| 属性 8 | 用户评分范围合法性 | 需求 2.3 |

### 集成测试

- 端到端路线生成流程（用户登录 → 设置偏好 → 请求路线 → 返回三类路线）
- 地图 API 集成测试（POI 数据获取与解析）
- Redis 缓存读写一致性测试
