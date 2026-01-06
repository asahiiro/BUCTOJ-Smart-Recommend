# 智能推荐系统项目数据结构课程汇报

## 项目概述

**项目名称**：四模块智能推荐系统（py-bsr）  
**项目类型**：基于深度学习的在线编程题目推荐系统  
**技术栈**：Python + Flask + PyTorch + MySQL  
**核心功能**：针对在线判题系统（OJ）用户，提供个性化的算法题目推荐，包含经典题目、薄弱模块、一般模块和新题型四个推荐模块。

## 系统架构

### 1. 整体架构
```
┌─────────────────────────────────────────────────────────────┐
│                    用户请求接口 (Flask API)                   │
└─────────────────┬───────────────────────────────────────────┘
                  ▼
┌─────────────────────────────────────────────────────────────┐
│                  数据处理与特征工程层                          │
│  • 数据获取 (data_fetch.py)                                  │
│  • 数据预处理 （preprocessing.py）                            │
│  • 数据合并与标签编码                                          │
└─────────────────┬───────────────────────────────────────────┘
                  ▼
┌─────────────────────────────────────────────────────────────┐
│                  模型训练与推理层                              │
│  • 神经网络模型 (model1.py)                                  │
│  • 模型训练 (training.py)                                    │
│  • 推荐引擎 (recommendation_engine.py)                       │
└─────────────────┬───────────────────────────────────────────┘
                  ▼
┌─────────────────────────────────────────────────────────────┐
│                  四模块推荐系统                                │
│  1. 经典题目推荐 ── 难度匹配 + 经典程度 + 深度学习模型             │
│  2. 薄弱模块推荐 ── 模块正确率分析 + 难度适配                     │
│  3. 一般模块推荐 ── 子模块薄弱度排序 + 难度梯度                   │
│  4. 新题型推荐 ── 知识点探索性 + 知识价值评估                     │
└─────────────────┬───────────────────────────────────────────┘
                  ▼
┌─────────────────────────────────────────────────────────────┐
│                   结果输出与展示                              │
│  • JSON格式标准化输出                                         │
│  • 前端友好数据结构                                            │
└─────────────────────────────────────────────────────────────┘
```

### 2. 数据流图
```
数据库查询 → 数据预处理 → 特征工程 → 模型训练/推理 → 多模块推荐 → 结果输出
    │           │           │           │           │           │
    ▼           ▼           ▼           ▼           ▼           ▼
用户提交记录   合并数据     特征提取     LSTM+Attention 四模块并行  标准化
题目信息库     标签编码     归一化      模型预测      粗排+精排    响应
```

## 数据结构分析

### 1. 基础数据结构

#### 列表（List）
- **用途**：存储顺序数据集合
- **应用场景**：
  1. 题目集合存储：`classic_problems: List[Dict[str, Any]]` (recommendation_engine.py:17)
  2. 用户提交记录：`user_submissions: List[Dict[str, Any]]` (recommendation_engine.py:370)
  3. 临时存储评分结果：`scored_problems = []` (recommendation_engine.py:20)
  4. 数据库查询结果：`user_submissions = jol_cursor.fetchall()` (data_fetch.py:63)

#### 字典（Dict）
- **用途**：键值对映射，快速查找
- **应用场景**：
  1. 题目信息映射：`problem_info = {str(row['problem_id']): row ...}` (data_fetch.py:86)
  2. 模块统计：`module_correctness: Dict[str, float]` (recommendation_engine.py:187)
  3. 用户兴趣度：`user_interests: Dict[str, float]` (recommendation_engine.py:44)
  4. 标签映射：`label_map = fetch_labels()` 返回 `{topic_name: topic_id}` (preprocessing.py:85)

#### 集合（Set）
- **用途**：存储唯一元素，高效成员检查
- **应用场景**：
  1. 已完成题目ID：`completed_problems: Set[str]` (recommendation_engine.py:17)
  2. 用户已掌握知识点：`user_known_topics: Set[str]` (recommendation_engine.py:276)
  3. 重复ID检测：`duplicate_pids = set()` (data_fetch.py:519)
  4. 有效题目ID集合：`valid_problem_ids = {str(row['problem_id']) ...}` (data_fetch.py:493)

#### 元组（Tuple）
- **用途**：存储不可变序列
- **应用场景**：
  1. 评分对存储：`scored_problems.append((problem, coarse_score))` (recommendation_engine.py:37)
  2. 函数多返回值：`fetch_user_data()` 返回 `(merged_submissions, user_score)` (data_fetch.py:6)

### 2. 自定义数据结构

#### UserSubmissionDataset类
- **位置**：`training.py:8`
- **功能**：PyTorch数据集封装
- **数据结构**：
  ```python
  class UserSubmissionDataset(Dataset):
      def __init__(self, features, labels):
          self.features = torch.tensor(features, dtype=torch.float32)
          self.labels = torch.tensor(labels, dtype=torch.float32)
      
      def __len__(self):
          return len(self.features)
      
      def __getitem__(self, idx):
          return self.features[idx], self.labels[idx]
  ```

#### EERNNAWithAttention类（神经网络模型）
- **位置**：`model1.py:43`
- **功能**：结合LSTM和多头注意力机制的推荐模型
- **核心结构**：
  ```python
  class EERNNAWithAttention(nn.Module):
      def __init__(self, input_dim, hidden_dim, output_dim, num_layers=2, num_heads=4):
          super().__init__()
          self.lstm = nn.LSTM(input_dim, hidden_dim, batch_first=True, 
                              num_layers=num_layers, bidirectional=True)
          self.attention = MultiHeadAttention(hidden_dim * 2, num_heads)
          self.fc = nn.Linear(hidden_dim * 2, output_dim)
  ```

#### MultiHeadAttention类
- **位置**：`model1.py:4`
- **功能**：多头注意力机制实现
- **核心算法**：
  ```python
  class MultiHeadAttention(nn.Module):
      def __init__(self, embed_dim, num_heads):
          super().__init__()
          self.embed_dim = embed_dim
          self.num_heads = num_heads
          self.head_dim = embed_dim // num_heads
          
          self.q_linear = nn.Linear(embed_dim, embed_dim)
          self.k_linear = nn.Linear(embed_dim, embed_dim)
          self.v_linear = nn.Linear(embed_dim, embed_dim)
          self.out_linear = nn.Linear(embed_dim, embed_dim)
  ```

### 3. 数据库表结构映射
```
用户提交表 (solution) → List[Dict] → 特征提取 → 训练数据
题目信息表 (problem) → Dict[problem_id: info] → 题目池
模块分类表 (module_topic) → Dict[topic_name: topic_id] → 标签编码
用户记录表 (user_problem_record) → Set[problem_id] → 已完成题目
```

## 算法分析

### 1. 排序算法

#### 内置TimSort算法应用
```python
# 经典题目粗排：按coarse_score降序
scored_problems.sort(key=lambda x: x[1], reverse=True)  # recommendation_engine.py:39

# 经典题目精排：按refined_score降序  
refined_scores.sort(key=lambda x: x[1], reverse=True)  # recommendation_engine.py:101

# 薄弱模块精排：按total_score降序
scored_problems.sort(key=lambda x: x[1], reverse=True)  # recommendation_engine.py:175

# 子模块按薄弱程度升序（优先推荐更薄弱的）
sorted_sub_modules = sorted(..., key=lambda x: module_correctness.get(x, 0.5), reverse=False)  # recommendation_engine.py:212

# 题目按难度升序（渐进式学习）
sub_probs_sorted = sorted(sub_module_probs[sub_mod], key=lambda x: x["rating"])  # recommendation_engine.py:224
```

#### 算法复杂度分析
- **时间复杂度**：O(n log n) - Python内置Timsort
- **空间复杂度**：O(n) - 需要存储排序结果
- **稳定性**：稳定排序，保持相同分数的相对顺序

### 2. 过滤算法

#### 难度过滤算法
```python
# 经典题目粗排过滤：差异大于500分则跳过
difficulty_diff = abs(problem['rating'] - user_score)
if difficulty_diff > 500:  # recommendation_engine.py:29
    continue

# 薄弱模块过滤：类似逻辑
if difficulty_diff > 500:  # recommendation_engine.py:132
    continue
```

#### 完成状态过滤算法
```python
# 排除已完成的题目
problem_id = str(problem.get('problem_id', problem.get('id')))
if problem_id in completed_problems:  # recommendation_engine.py:25
    continue

# 使用集合实现O(1)时间复杂度查找
completed_problems = set(completed_ids)  # recommendation_engine.py:59
```

#### 模块匹配过滤算法
```python
# 薄弱模块：题目必须属于薄弱模块列表
if not topic or topic not in weak_modules:  # recommendation_engine.py:124
    continue

# 一般模块：题目属于一般模块列表
is_in_mid = prob.get("topic") in mid_modules or prob.get("module") in mid_modules  # recommendation_engine.py:194
```

### 3. 评分算法

#### 经典题目评分算法
```python
# 粗排评分：难度匹配(60%) + 经典程度(40%)
difficulty_score = 1 - (difficulty_diff / 500)
classic_score = problem.get('classic_level', 3) / 5.0
coarse_score = difficulty_score * 0.6 + classic_score * 0.4  # recommendation_engine.py:36

# 精排评分：模型预测(60%) + 用户兴趣(30%) + 经典奖励(10%)
refined_score = model_score * 0.6 + interest_score * 0.3 + classic_bonus  # recommendation_engine.py:98
```

#### 薄弱模块评分算法
```python
# 综合评分：薄弱程度(70%) + 难度匹配(30%)
total_score = weakness_score * 0.7 + difficulty_score * 0.3  # recommendation_engine.py:165
```

#### 一般模块评分算法  
```python
# 平衡评分：难度适配(40%) + 模块薄弱度(60%)
total_score = 0.4 * diff_fit + 0.6 * mod_weakness  # recommendation_engine.py:256
```

#### 新题型评分算法
```python
# 探索性评分：探索性(60%) + 难度(20%) + 知识价值(15%) + 随机奖励(5%)
total_score = (exploration_score * 0.6 + difficulty_score * 0.2 + 
               knowledge_value * 0.15 + random_bonus)  # recommendation_engine.py:324
```

#### 用户积分计算算法（data_fetch.py:122）
```python
# 基于题目难度、通过率、解题时间计算用户积分
if result == 4:  # AC
    total_difficulty += problem_rating
    if pass_rate > 0.9: total_difficulty += 100  # 高通过率奖励
    if time_used > 0 and time_used < 100: total_difficulty += 50  # 快速解题奖励

final_score = base_score + difficulty_score + ac_bonus
return min(2500, int(final_score))  # 上限2500分
```

### 4. 两阶段推荐算法

#### 粗排阶段（Coarse Filtering）
- **目标**：从海量题目中快速筛选出50道候选题目
- **策略**：规则过滤 + 简单评分
- **复杂度**：O(n)线性扫描

#### 精排阶段（Refined Sorting）
- **目标**：从50道候选题目中精选10道最优题目
- **策略**：机器学习模型 + 综合评分
- **复杂度**：O(m log m)排序，m=50

## 机器学习模型设计

### 1. 神经网络架构

#### EERNNAWithAttention模型
```
输入层 (4维特征) → 双向LSTM层 → 多头注意力层 → 全连接层 → 输出层 (概率值)
    │                    │              │              │              │
    ▼                    ▼              ▼              ▼              ▼
[rating,      隐藏状态序列    注意力权重      特征融合    推荐概率
 topic_id,    (batch, seq,   (batch, seq,  (batch,     (batch, 1)
 module_id,    hidden*2)      hidden*2)     hidden*2)
 timestamp]
```

#### 模型参数配置
```python
input_dim = 4      # 特征维度：rating, topic_id, module_id, timestamp
hidden_dim = 64    # LSTM隐藏层维度
output_dim = 1     # 输出维度：推荐概率
num_layers = 2     # LSTM层数
num_heads = 4      # 注意力头数
bidirectional = True  # 双向LSTM
```

### 2. 注意力机制

#### 多头注意力计算过程
```python
def forward(self, Q, K, V):
    batch_size = Q.size(0)
    
    # 线性变换并分头
    Q = self.q_linear(Q).view(batch_size, -1, self.num_heads, self.head_dim).transpose(1, 2)
    K = self.k_linear(K).view(batch_size, -1, self.num_heads, self.head_dim).transpose(1, 2)
    V = self.v_linear(V).view(batch_size, -1, self.num_heads, self.head_dim).transpose(1, 2)
    
    # 计算注意力分数
    scores = torch.matmul(Q, K.transpose(-2, -1)) / math.sqrt(self.head_dim)
    attention = torch.softmax(scores, dim=-1)
    
    # 应用注意力权重
    out = torch.matmul(attention, V)
    out = out.transpose(1, 2).contiguous().view(batch_size, -1, self.embed_dim)
    
    return self.out_linear(out)
```

#### 残差连接设计
```python
# 增强梯度流动，防止梯度消失
attn_output = self.attention(h_lstm, h_lstm, h_lstm)
attn_output += h_lstm  # 残差连接
```

### 3. 训练配置

#### 训练参数
```python
criterion = nn.BCELoss()  # 二分类交叉熵损失
optimizer = optim.Adam(model.parameters(), lr=0.001)  # Adam优化器
batch_size = 32  # 批量大小
epochs = 5  # 训练轮次
```

#### 数据加载器
```python
dataset = UserSubmissionDataset(features, labels)
dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)
```

## 项目特色与创新点

### 1. 数据结构应用特色

#### 高效查找设计
- **集合去重**：`Set`实现O(1)复杂度的已完成题目检查
- **字典映射**：`Dict`实现ID到信息的快速查找
- **列表排序**：`List.sort()`利用Timsort算法高效排序

#### 内存优化策略
- **惰性加载**：分批从数据库读取数据，避免内存溢出
- **索引优化**：为频繁查询字段建立数据库索引
- **缓存机制**：重复使用的数据在内存中缓存

### 2. 算法设计特色

#### 多目标优化
- **平衡性**：难度匹配、知识点覆盖、模块薄弱度、探索性四目标平衡
- **个性化**：基于用户历史行为的个性化权重调整
- **渐进性**：从易到难的渐进式学习路径

#### 混合推荐策略
- **规则过滤**：快速粗筛，保证基础质量
- **模型精排**：深度学习，捕捉复杂模式
- **综合评分**：多因素加权，全面评估

### 3. 工程实践特色

#### 模块化设计
```
recommendation_engine.py
├── coarse_filter_classic()    # 经典题目粗排
├── refined_sort_classic()     # 经典题目精排  
├── coarse_filter_weak_modules() # 薄弱模块粗排
├── refined_sort_weak_modules()  # 薄弱模块精排
├── coarse_sort_mid_problems()   # 一般模块粗排
├── fine_sort_mid_problems()     # 一般模块精排
├── coarse_filter_new_topics()   # 新题型粗排
└── refined_sort_new_topics()    # 新题型精排
```

#### 异常处理机制
```python
try:
    # 主推荐流程
    all_recommendations = recommendation_engine.generate_all_recommendations(...)
except Exception as e:
    # 降级策略：返回基础推荐
    return get_fallback_recommendations(user_id, current_score)
```

#### 配置化管理
```python
# config.py集中管理所有配置参数
difficulty_factor = 100           # 难度调节步长
recommendation_top_k = 10         # 最终推荐数量
coarse_filter_top_k = 50          # 粗排候选数量
WEAK_MODULE_THRESHOLD = 0.5       # 薄弱模块阈值
MIDDLE_MODULE_THRESHOLD = 0.85    # 一般模块阈值
```

## 总结与收获

### 1. 数据结构应用总结

#### 基础数据结构
- **列表**：作为主要顺序容器，存储动态集合
- **字典**：广泛用于快速查找和映射，提高查询效率
- **集合**：用于去重和成员检查，优化过滤性能
- **元组**：用于不可变数据存储和函数多返回值

#### 高级数据结构
- **自定义类**：封装复杂数据结构和业务逻辑
- **神经网络**：使用PyTorch张量表示高维特征
- **数据库映射**：关系型数据到内存数据结构的转换

### 2. 算法设计总结

#### 排序算法
- **应用场景**：题目评分排序、模块薄弱度排序、难度排序
- **算法选择**：Python内置Timsort，兼顾效率和稳定性
- **优化策略**：只对候选集排序，避免全量排序

#### 过滤算法
- **多级过滤**：难度过滤、完成状态过滤、模块匹配过滤
- **时间复杂度**：O(n)线性扫描，使用集合优化查找
- **空间复杂度**：使用生成器减少内存占用

#### 评分算法
- **加权综合**：多因素加权求和，灵活调整权重
- **归一化处理**：分数归一化到[0,1]区间，便于比较
- **业务适配**：针对不同推荐目标设计专用评分公式

### 3. 项目价值

#### 教育价值
1. **理论与实践结合**：将数据结构课程知识应用于实际项目
2. **算法实现能力**：亲手实现各种排序、过滤、评分算法
3. **系统设计思维**：学习复杂系统的模块化设计和数据流规划

#### 技术价值
1. **全栈开发经验**：从前端API到后端算法完整实现
2. **深度学习应用**：将LSTM+Attention模型应用于推荐系统
3. **工程化实践**：代码规范、异常处理、性能优化等工程实践

#### 创新价值
1. **四模块推荐**：经典、薄弱、一般、新题型全方位覆盖
2. **两阶段架构**：粗排保证效率，精排保证质量
3. **个性化适配**：基于用户画像的个性化权重调整

### 4. 未来改进方向

#### 数据结构优化
1. **图结构应用**：使用图表示题目间的知识点关联
2. **树结构应用**：使用决策树优化规则过滤
3. **优先队列**：使用堆实现Top-K高效查询

#### 算法优化
1. **增量学习**：支持模型在线学习，实时更新
2. **强化学习**：使用强化学习优化长期学习效果
3. **多任务学习**：同时优化多个推荐目标

#### 系统优化
1. **分布式计算**：支持大规模用户并发推荐
2. **缓存优化**：使用Redis缓存热点数据
3. **实时推荐**：支持实时用户行为反馈

---

