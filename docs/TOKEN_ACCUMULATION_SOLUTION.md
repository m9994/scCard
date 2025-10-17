# Token 累积问题及解决方案

## 🔍 问题本质

### Token 累积的根本原因

在多轮对话的 API 调用中，每次都需要发送**完整的对话历史**：

```python
# 传统方式
messages = [
    {"role": "system", "content": "..."},
    {"role": "user", "content": "全文 (20,000 tokens)"},
    {"role": "assistant", "content": "回复1"},
    {"role": "user", "content": "问题2"},
    {"role": "assistant", "content": "回复2"},
    {"role": "user", "content": "问题3"},  # ← 当前调用
]

# 每次 API 调用都发送整个 messages 列表
# 包含了所有历史对话！
```

### Token 累积的增长曲线

```
Prompt Tokens (不使用卡片)
    ^
40k |                               
    |                           ●
30k |                     ●
    |               ●
20k |         ●
    |   ●
10k | ●
    +---+---+---+---+---+---+---+---> API 调用次数
      1   2   3   4   5   6   7

累积公式：
Call N = 初始文献(20k) + (N-1) × 平均问答(1k)
```

## ❌ 初始卡片设计的缺陷

### 设计 V1（有问题）

```python
def chat(self, message, stage='filtering'):
    # 问题：将卡片上下文永久添加到历史
    card_context = self.article_card.get_context(stage)  # 2-3k tokens
    full_message = f"{card_context}\n\n{message}"
    
    self.messages.append({"role": "user", "content": full_message})
    # ↑ 卡片上下文被永久存储！
    
    return self._api_call(self.messages)

# 结果：虽然单次减少了（20k → 2k），但仍有累积
```

### 累积仍然存在

```
Call 1: [system, 卡片_filtering(2k) + prompt1]
Call 2: [system, 卡片_filtering(2k) + prompt1, assistant, 
         卡片_preprocessing(2k) + prompt2]
Call 3: [system, 卡片_filtering(2k) + prompt1, assistant,
         卡片_preprocessing(2k) + prompt2, assistant,
         卡片_clustering(2k) + prompt3]

Prompt tokens 累积：
Call 1: 2,000
Call 2: 2,000 + 2,000 = 4,000
Call 3: 2,000 + 2,000 + 2,000 = 6,000
Call 4: 8,000
...
```

虽然比 20k/次 好很多，但**问题本质没有解决**！

## ✅ 正确的解决方案

### 设计 V2（临时上下文注入）

```python
def chat(self, message, stage='filtering'):
    # 1. 只存储原始消息（不含卡片上下文）
    self.messages.append({"role": "user", "content": message})
    
    # 2. 创建临时消息列表（不污染历史）
    if self.article_card and stage:
        card_context = self.article_card.get_context(stage)
        temp_messages = self._create_temp_messages(card_context)
        response = self._api_call(temp_messages)  # 使用临时列表
    else:
        response = self._api_call(self.messages)
    
    return response

def _create_temp_messages(self, card_context):
    """创建临时消息列表，不存储在 self.messages 中"""
    temp = []
    
    # System message
    temp.append(self.messages[0])
    
    # 卡片上下文作为临时 system message
    temp.append({
        "role": "system",
        "content": f"Article Context:\n{card_context}"
    })
    
    # 只保留最近的 2 个 Q&A 对（避免累积）
    temp.extend(self.messages[-4:])
    
    return temp
```

### 关键改进

1. **原始消息不含卡片上下文**
   ```python
   self.messages = [
       system,
       "What filtering params?",      # 纯问题，无卡片
       assistant,
       "What preprocessing method?",   # 纯问题，无卡片
       assistant,
       "What clustering algorithm?",   # 纯问题，无卡片
   ]
   ```

2. **卡片上下文临时注入**
   ```python
   # API 调用时才构建
   temp_messages = [
       system,
       system("Card: ..."),           # 临时添加
       最近2个Q&A,
       当前问题
   ]
   # 调用后 temp_messages 被丢弃
   ```

3. **配合自动清理**
   ```python
   def clear_intermediate_messages(self):
       # 卡片模式：只保留 system + 最后1个Q&A
       self.messages = [system, last_q, last_a]
       # 卡片会在需要时重新注入
   ```

## 📊 效果对比

### 场景：7 个 API 调用（完整流程）

```
1. Extract article   → 生成卡片
2. Filter params     → 卡片注入
3. Preprocess params → 卡片注入
4. Clustering        → 清理历史
5. Marker genes      → 卡片注入
6. Annotation        → 卡片注入  
7. Reannotation      → 卡片注入
```

| 方式 | Call 1 | Call 2 | Call 3 | Call 4 | Call 5 | Call 6 | Call 7 | 总计 |
|------|--------|--------|--------|--------|--------|--------|--------|------|
| **不用卡片** | 20k | 21k | 22k | 23k | 24k | 25k | 26k | **161k** |
| **卡片V1（有累积）** | 20k | 2k | 4k | 6k | 8k | 10k | 12k | **62k** |
| **卡片V2（无累积）** | 20k | 2k | 2k | 2k | 2k | 2k | 2k | **32k** |

**节省效果：**
- V1 vs 无卡片：节省 61% ⚠️ 仍有累积
- V2 vs 无卡片：节省 **80%** ✅ 无累积
- V2 vs V1：额外节省 **48%** ✅ 解决累积

## 🔬 技术细节

### 临时消息构建策略

```python
def _inject_card_context_temporarily(self, card_context, current_message):
    """
    构建临时消息列表，平衡上下文和 token 效率
    """
    temp_messages = []
    
    # 1. System message（必需）
    temp_messages.append(self.messages[0])
    
    # 2. 卡片上下文（临时，特定于当前 stage）
    temp_messages.append({
        "role": "system",
        "content": f"Article Context (Card System):\n{card_context}"
    })
    
    # 3. 最近历史（保持连贯性，但限制数量）
    # 策略：只保留最近 2 个 Q&A 对（4条消息）
    recent_history = self.messages[-5:-1] if len(self.messages) > 5 else self.messages[1:-1]
    temp_messages.extend(recent_history)
    
    # 4. 当前问题
    temp_messages.append(self.messages[-1])
    
    return temp_messages

# 结果结构：
# [system, card_context, recent_q1, recent_a1, recent_q2, recent_a2, current_q]
# 约 2-4k tokens，不随调用次数增长
```

### 清理策略配合

```python
def clear_intermediate_messages(self):
    """
    在关键节点清理历史，重置累积
    """
    if self.use_article_card:
        # 卡片模式：激进清理
        # 只保留 system + 最后 1 个 Q&A
        self.messages = [
            self.messages[0],      # system
            self.messages[-2],     # last Q
            self.messages[-1]      # last A
        ]
        # 卡片会在下次调用时重新注入
    else:
        # 全文模式：保守清理
        # 保留前 3 条（system, article, initial response）
        self.messages = self.messages[:3]
```

### 调用时机

```python
# 在 auto_extract.py 中
claude_agent.initiate_propmt()           # Call 1: 生成卡片

filter_response = claude_agent.chat(..., stage='filtering')      # Call 2
preprocess_response = claude_agent.chat(..., stage='preprocessing')  # Call 3
clustering_response = claude_agent.chat(..., stage='clustering')     # Call 4

claude_agent.clear_intermediate_messages()  # ← 清理历史

annotate_response = claude_agent.chat(..., stage='annotation')   # Call 5
# ...
```

## 📈 实际案例分析

### 案例：处理 3 个 PDAC 样本

```
文献：pdac_paper.pdf (原文 80,000 字符 ≈ 20,000 tokens)
样本：sample1.h5ad, sample2.h5ad, sample3.h5ad
流程：Extract → Filter → Preprocess → Cluster → Annotate (5 steps/sample)
```

**不使用卡片：**
```
Sample 1:
  Call 1: 20k (extract)
  Call 2: 21k (filter)
  Call 3: 22k (preprocess)
  Call 4: 23k (cluster, after clear → 20k)
  Call 5: 21k (annotate)
  Subtotal: 107k

Sample 2 & 3: 同样 107k × 2 = 214k
Total: 321k tokens
```

**使用卡片 V1（有累积）：**
```
Sample 1:
  Call 1: 20k (generate card)
  Call 2: 2k
  Call 3: 4k
  Call 4: 6k → clear → 2k
  Call 5: 2k
  Subtotal: 36k

Sample 2: 2+2+2+2+2 = 10k (用缓存卡片)
Sample 3: 10k
Total: 56k tokens (节省 83%)
```

**使用卡片 V2（无累积）：**
```
Sample 1:
  Call 1: 20k (generate card)
  Call 2: 2k
  Call 3: 2k
  Call 4: 2k
  Call 5: 2k
  Subtotal: 28k

Sample 2: 2+2+2+2+2 = 10k
Sample 3: 10k
Total: 48k tokens (节省 85%)
```

**对比：**
- V2 vs 无卡片：节省 **273k tokens ($0.55 @ $0.002/1k)**
- V2 vs V1：额外节省 **8k tokens** (单样本节省 8k)

## 🎯 总结

### 问题本质
Token 累积 = 对话历史不断增长 + 每次发送完整历史

### 解决方案
✅ **临时上下文注入**：卡片上下文不存储在历史中  
✅ **历史限制**：只保留最近 2 个 Q&A 对  
✅ **定期清理**：在关键节点重置历史  
✅ **卡片缓存**：避免重复提取文献  

### 最终效果

| 指标 | 不用卡片 | 卡片V1 | 卡片V2 |
|------|---------|--------|--------|
| 单次 token | 20-26k | 2-12k | 2k |
| 是否累积 | ✅ 是 | ⚠️ 是 | ❌ 否 |
| 7次调用总计 | 161k | 62k | **32k** |
| 节省比例 | - | 61% | **80%** |

### 推荐配置

```ini
[OPTIONS]
# 启用卡片系统（解决累积）
USE_ARTICLE_CARD = true

# 启用自动清理（配合卡片）
CLEAN_INTERMEDIATE_MESSAGES = true
```

### 验证方法

查看每次调用的 token 使用：
```python
# 检查日志
INFO: 🔹 CHAT API Call: 2,300 prompt + 150 completion = 2,450 total
INFO: 🔹 CHAT API Call: 2,400 prompt + 200 completion = 2,600 total
INFO: 🔹 CHAT API Call: 2,350 prompt + 180 completion = 2,530 total
#                        ↑ 稳定在 2-3k，不累积！
```

**如果看到 prompt tokens 持续增长**（如 2k → 4k → 6k），说明卡片系统未正确工作，请检查配置。

卡片系统 V2 **彻底解决了 token 累积问题**！🎉

