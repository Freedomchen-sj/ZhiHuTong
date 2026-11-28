# 智护通 — 智能硬件售后多 Agent 客服

基于原"智扫通"项目改造：场景不变（扫地/扫拖机器人售后），**知识库全部替换为科沃斯/小米米家官方公开 FAQ**（原自编资料已归档至 data/_archive），并补齐生产化要素。

## 相对原版的升级点

| 维度 | 原实现 | 现实现 |
|---|---|---|
| 知识库 | 自编100问 | 科沃斯/小米官方FAQ，文件头标注真实URL出处 |
| 工具容错 | 天气单次失败即降级 | 指数退避重试3次后再降级，全程日志 |
| 参数校验 | 无 | fetch_external_data 强校验 user_id=4位数字、month=YYYY-MM；weather 校验城市 |
| 对外接口 | 仅Streamlit演示 | 新增 FastAPI /chat 与 /chat/stream（SSE），pydantic校验、每IP限流、X-Request-Id幂等、session多轮 |
| 保留能力 | — | ToolRuntime身份注入、wrap_tool_call中间件、动态提示词切换、5次调用止损、Dify部署经验 |

## 运行

```bash
# 首次需重建知识库（旧chroma_db未拷贝）
python -c "from rag.vector_store import VectorStoreService; VectorStoreService().load_document()"

# 服务（推荐）
uvicorn api:app --port 8003
# 演示端
streamlit run app.py
```

## 改造中修复的两个原项目隐患

1. `ChatTongyi`（dashscope SDK）报错被 `KeyError:'request'` 掩盖 → model/factory.py 改用 OpenAI 兼容接口，与项目一/二统一
2. `qwen3-max` 在兼容接口不存在（404）→ config/rag.yml 换为 `qwen-plus`

## 示例

问"机器人回不到基站" → Agent 调用 rag_summarize，命中科沃斯/小米官方排查步骤（反光物、位置校准、传感器清洁），答案与官方文档一致。

## 会话上下文说明

session 历史当前为进程内存态，重启即失；生产部署应替换为 Redis（api.py `_sessions` 处为唯一接缝）。用户身份仍走 ToolRuntime 注入（user_id/month/city 由请求体传入并强校验），杜绝身份幻觉的设计保留。
