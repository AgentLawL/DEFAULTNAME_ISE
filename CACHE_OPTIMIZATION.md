# 缓存策略优化说明

## 概述

已实现全面的缓存策略优化，显著提升重复查询的性能并减少API调用成本。

## 实现的缓存功能

### 1. LLM响应缓存 (`src/app/services/llm_service.py`)

**功能：**
- 缓存所有LLM API调用结果（DeepSeek和Claude）
- 基于prompt、temperature、max_tokens、use_fallback等参数生成唯一缓存key
- 使用SHA256哈希确保缓存key的唯一性和一致性

**配置：**
- `LLM_CACHE_TTL = 7200` (2小时) - 缓存有效期
- `LLM_CACHE_MAXSIZE = 500` - 最大缓存条目数

**预期提升：**
- 重复LLM调用：**90-95%加速**（从2-5秒降至0.1-0.5秒）
- API调用成本：**减少80-90%**

**使用示例：**
```python
llm_service = LLMService()

# 第一次调用 - 缓存miss，调用API
response1 = llm_service.chat("What is Python?", temperature=0.7)
# 输出: 🌐 LLM cache miss - making API call...

# 第二次调用（相同参数）- 缓存hit，直接返回
response2 = llm_service.chat("What is Python?", temperature=0.7)
# 输出: 💾 LLM cache hit for prompt (length: 17 chars)
# 返回时间: < 0.1秒（vs 2-5秒）

# 清除缓存
llm_service.clear_cache()
```

### 2. 查询结果缓存 (`src/app/orchestrator.py`)

**功能：**
- 缓存完整的查询结果（包括所有agent执行结果和最终响应）
- 基于query和conversation_history生成唯一缓存key
- 自动处理查询规范化（小写、去除空格）

**配置：**
- `QUERY_RESULT_CACHE_TTL = 1800` (30分钟) - 缓存有效期
- `QUERY_CACHE_MAXSIZE = 200` - 最大缓存条目数

**预期提升：**
- 重复查询：**90-95%加速**（从3-5秒降至0.1-0.5秒）
- 完整查询流程：跳过PlanningAgent、所有Agent执行、SynthesisAgent

**使用示例：**
```python
# 第一次查询 - 完整执行
result1, search_time1 = await orchestrator.execute_query("What's the weather in Tokyo?")
# 输出: 🌐 Query cache miss - executing full pipeline
# 执行时间: 3-5秒

# 第二次查询（相同query）- 直接返回缓存
result2, search_time2 = await orchestrator.execute_query("What's the weather in Tokyo?")
# 输出: 💾 Query cache HIT for: What's the weather in Tokyo?
# 输出: ⚡ Returning cached result (saved ~3.50s)
# 执行时间: < 0.1秒

# 清除查询缓存
orchestrator.clear_query_cache()
```

### 3. API结果缓存（已存在，`src/app/services/api_client.py`）

**功能：**
- 缓存外部API调用结果（Weather、Finance、Web Search等）
- 基于URL、方法、参数生成缓存key

**配置：**
- `CACHE_TTL = 3600` (1小时) - 缓存有效期

## 缓存策略配置

在 `src/config.py` 中可以调整缓存参数：

```python
# Cache Settings
CACHE_TTL = 3600  # 1 hour cache for API results
LLM_CACHE_TTL = 7200  # 2 hours cache for LLM responses
QUERY_RESULT_CACHE_TTL = 1800  # 30 minutes cache for complete query results
LLM_CACHE_MAXSIZE = 500  # Maximum number of cached LLM responses
QUERY_CACHE_MAXSIZE = 200  # Maximum number of cached query results
```

## 缓存命中率优化建议

### 1. 调整TTL
- **稳定数据**（如历史信息、文档内容）：增加TTL到4-8小时
- **实时数据**（如股票价格、天气）：减少TTL到5-15分钟
- **查询结果**：根据业务需求调整（默认30分钟）

### 2. 增加缓存大小
- 如果内存充足，可以增加`LLM_CACHE_MAXSIZE`和`QUERY_CACHE_MAXSIZE`
- 注意：每个缓存条目占用内存，需要平衡内存使用和缓存命中率

### 3. 缓存预热
- 对于常见查询，可以在启动时预加载到缓存
- 对于频繁访问的文档，可以预先生成embedding并缓存

## 性能监控

缓存系统会在控制台输出缓存命中信息：

```
💾 LLM cache hit for prompt (length: 50 chars)
🌐 LLM cache miss - making API call for prompt (length: 50 chars)
💾 Query cache HIT for: What's the weather in Tokyo?
🌐 Query cache miss - executing full pipeline
```

## 预期总体提升

实施缓存优化后：

| 场景 | 优化前 | 优化后 | 提升 |
|------|--------|--------|------|
| 重复LLM调用 | 2-5秒 | 0.1-0.5秒 | **90-95%** |
| 重复完整查询 | 3-5秒 | 0.1-0.5秒 | **90-95%** |
| API调用成本 | 100% | 10-20% | **减少80-90%** |
| 批量测试（重复查询） | 30-40分钟 | 8-12分钟 | **70-80%** |

## 注意事项

1. **缓存失效**：缓存会在TTL到期后自动失效，或通过`clear_cache()`手动清除
2. **内存使用**：缓存使用内存存储，注意监控内存使用情况
3. **数据一致性**：对于需要实时数据的查询，可能需要禁用缓存或使用较短的TTL
4. **缓存key生成**：基于参数哈希，相同参数会命中缓存，不同参数会创建新缓存条目

## 故障排除

### 缓存未生效
- 检查配置是否正确加载
- 确认缓存key生成逻辑
- 查看控制台是否有缓存命中日志

### 内存占用过高
- 减少`LLM_CACHE_MAXSIZE`和`QUERY_CACHE_MAXSIZE`
- 减少TTL值，让缓存更快过期
- 定期调用`clear_cache()`清除缓存

### 缓存数据过时
- 对于需要实时数据的场景，减少TTL
- 在数据更新时手动清除相关缓存
- 使用更细粒度的缓存key（包含时间戳等）

