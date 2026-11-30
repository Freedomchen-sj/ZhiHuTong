import streamlit as st
from agent.react_agent import ReactAgent

#标题
st.title('智护通 · 智能硬件售后助手')
st.divider()

#侧边栏：模拟"当前登录用户"的运行时上下文，供工具通过 ToolRuntime 读取
with st.sidebar:
    st.subheader('用户详细信息')
    sel_user_id=st.selectbox('用户ID',['1001','1002','1003','1004','1005','1006','1007','1008','1009','1010'],index=0)
    sel_month=st.selectbox('月份',['2026-01','2026-02','2026-03','2026-04','2026-05','2026-06',
                                   '2026-07','2026-08','2026-09','2026-10','2026-11','2026-12'],index=4)
    sel_city=st.selectbox('所在城市',['深圳','杭州','合肥'],index=1)
runtime_context={'user_id':sel_user_id,'month':sel_month,'city':sel_city}

if 'agent' not in st.session_state:
    st.session_state['agent'] = ReactAgent()
if 'message' not in st.session_state:
    st.session_state['message']=[{'role':'assistant','content':
        '你好，我是智护通，扫地/扫拖机器人的售后助手。我的回答基于科沃斯、小米米家官方公开 FAQ 与手册，'
        '可以帮你排查回充失败、报错代码、集尘异常这些问题；也可以说"生成我的使用报告"查看你的清洁数据总结。'}]

for message in st.session_state['message']:
    st.chat_message(message['role']).write(message['content'])
#用户输入提示词
prompt=st.chat_input()

if prompt:
    st.chat_message('user').write(prompt)
    st.session_state['message'].append({'role':'user','content':prompt})

    stream=st.session_state['agent'].execute_stream(prompt,runtime_context=runtime_context)

    # 把首 token 等进转圈里：ReAct 可能先调工具，这段没有文字输出，用"思考中"占住
    with st.spinner('思考中...'):
        it = iter(stream)
        try:
            first = next(it)
        except StopIteration:
            first = ''

    def rest():
        if first:
            yield first
        yield from it

    # execute_stream 现在直接吐模型 token，write_stream 边收边画，就是真打字机效果
    text=st.chat_message('assistant').write_stream(rest())
    st.session_state['message'].append({'role':'assistant','content':text})
    st.rerun()

