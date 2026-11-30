# -*- coding: utf-8 -*-
"""智护通 冒烟测试：python test_smoke.py
覆盖：知识库 / RAG检索 / 参数校验 / 天气降级 / Agent问答 / 报告链路(身份注入)
端到端会调用LLM，约1-2分钟
"""
results = []

def check(name, ok, detail=''):
    results.append(ok)
    print(('✅ PASS' if ok else '❌ FAIL'), '|', name, ('| ' + detail if detail else ''))

# ---------- 1. 知识库 ----------
from rag.vector_store import VectorStoreService
vs = VectorStoreService()
cnt = vs.vector_store._collection.count()
check('向量库有数据', cnt > 0, f'{cnt} 个分块')

docs = vs.get_retriever().invoke('机器人无法返回基站')
hit = any(('基站' in d.page_content) or ('充电座' in d.page_content) for d in docs)
check('回充问题命中官方FAQ', hit, f'返回{len(docs)}块')

# ---------- 2. 工具参数校验 ----------
from agent.tools.agent_tools import fetch_external_data, get_weather
try:
    fetch_external_data.func('abc', '2026-13')
    check('非法参数被拒绝', False, '竟然放行了')
except ValueError as e:
    check('非法参数被拒绝', True, str(e)[:40])

rec = fetch_external_data.func('1005', '2026-05')
check('合法参数返回使用记录', len(rec) > 0, '1005@2026-05')

rec_empty = fetch_external_data.func('1009', '2026-12')
check('无记录用户返回空串(不报错)', rec_empty == '', '空结果处理')

# ---------- 3. 天气工具（正常或降级都算通过，重点是必须有返回） ----------
w = get_weather.func('杭州')
check('天气工具返回', len(w) > 10, w[:36])
w_bad = get_weather.func('不存在的城市xyzabc123')
check('异常城市仍有兜底返回', len(w_bad) > 10, w_bad[:36])

# ---------- 4. Agent 端到端 ----------
from agent.react_agent import ReactAgent
agent = ReactAgent()

chunks = list(agent.execute_stream('我家机器人每次都回不到充电座，怎么办？',
                                   runtime_context={'user_id': '1003', 'month': '2026-05', 'city': '杭州'}))
ans = chunks[-1] if chunks else ''
check('问答链路有答案', len(ans) > 50, f'{len(ans)}字')
check('答案贴合FAQ(提到基站/充电座/障碍等)',
      any(k in ans for k in ('基站', '充电座', '障碍', '反光', '重新建图')), ans[:36].replace('\n', ' '))

chunks2 = list(agent.execute_stream('生成我的使用报告',
                                    runtime_context={'user_id': '1005', 'month': '2026-05', 'city': '杭州'}))
ans2 = chunks2[-1] if chunks2 else ''
check('报告链路完成', len(ans2) > 50, f'{len(ans2)}字')
check('报告走的是1005的数据(含效率/耗材类内容)',
      any(k in ans2 for k in ('效率', '耗材', '清扫', '对比')), ans2[:36].replace('\n', ' '))

print(f'\n===== 智护通 冒烟结果：{sum(results)}/{len(results)} 通过 =====')
