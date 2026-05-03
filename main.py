import operator
from typing import Annotated, TypedDict
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from tools.TaskCreateTool import create_task_tool, tool_prompt as TaskCreateToolPrompt
from tools.TaskGetTool import get_task_tool, tool_prompt as TaskGetToolPrompt
from tools.a2a_agent_tool import call_writer_agent, call_email_agent, _writer_prompt as WriterPomrpt, _email_prompt as EmailPrompt

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.store.postgres import PostgresStore
from psycopg_pool import ConnectionPool

# 設定連線池
pool = ConnectionPool(
    conninfo="postgresql://postgres:admin@localhost:5432/postgres",
    kwargs={"autocommit": True}
    )

# 初始化 Store
store = PostgresStore(pool)
store.setup() # 第一次執行會建立必要的資料表

# 1. 用 Saver 存對話記憶
checkpointer = PostgresSaver(pool)
checkpointer.setup()

# 2. 用 Store 存業務資料 (Tasks)
store = PostgresStore(pool)

# 1. 定義狀態
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]

# 2. 設定工具與節點
# tools = [create_task_tool, get_task_tool]
# tool_prompts = {"TaskCreate": TaskCreateToolPrompt, "TaskGet": TaskGetToolPrompt}
# tool_node = ToolNode(tools)

# --- 更新工具列表 ---
# 現在你的工具包含：資料庫工具 + A2A 工具
tools = [create_task_tool, get_task_tool, call_writer_agent, call_email_agent]
tool_node = ToolNode(tools)

# 更新 tool_prompts (如果你想為 A2A 工具也提供動態指引)
tool_prompts = {"TaskCreate": TaskCreateToolPrompt, "TaskGet": TaskGetToolPrompt}
tool_prompts["Writer"] = "請提供清楚的任務描述，以便寫作 Agent 產出高品質內容。"
tool_prompts["Email"] = "請確保提供郵件正文。"

# 3. 初始化模型並綁定工具
# 注意：這裡使用 GPT-4 或支援 Tool Calling 的模型
model = ChatOpenAI(model="qwen3.5-2b", temperature=0, base_url="http://localhost:1234/v1", api_key="").bind_tools(tools)


def call_model(state: AgentState):
    # response = model.invoke(state["messages"])
    # 1. 彙整所有工具的動態 Prompt
    instructions = []
    for t in tools:
        instructions.append(f"[{t.name} 指引]: {tool_prompts[t.name]}")
            
    
    # 2. 組合最終的系統提示詞
    dynamic_system_instruction = "\n".join(instructions)
    # full_system_message = SystemMessage(
    #     content=f"你是一個任務管理助手。請遵循以下工具使用規範：\n\n{dynamic_system_instruction}"
    # )
    full_system_message = SystemMessage(
        content=(
            "你是一個自動化執行官。你可以使用工具來建立任務，"
            "也可以呼叫專業的遠端 Agent (Writer/Email) 來協助處理細節。"
            "且你具備多階段任務編排能力："
            "- [串聯模式]: 如果任務有先後順序，請依次呼叫工具，將前一個工具的產出作為下一個工具的輸入。"
            "- [並聯模式]: 如果任務可獨立進行，請分別呼叫工具，最後彙整所有工具的回傳值，給出完整報告。"
            "- 只有當所有子任務工具都完成且結果已彙整時，才向用戶發出最終回覆。"
            "如果任務描述中包含『實作』、『執行』、『產出結果』，你必須在 TaskCreate 成功後，緊接著呼叫對應的 A2A 工具，直到流程結束。\n"
            "當你呼叫 call_writer_agent 時，請自行生成一個唯一的 output_key (例如 'report_v1')。"
            "當後續呼叫 call_email_agent 時，請將該 output_key 作為 data_key 傳入。"
            "這樣可以確保大型資料在不同 Agent 之間正確傳遞。"
            f"規範如下：\n{dynamic_system_instruction}"
        )
    )

    # 3. 注入到訊息流的最前面 (不影響 state['messages'] 原本的歷史)
    messages_to_send = [full_system_message] + state["messages"]

    print(messages_to_send)

    # 4. 呼叫模型
    response = model.invoke(messages_to_send)
    return {"messages": [response]}

def should_continue(state: AgentState):
    last_message = state["messages"][-1]
    if last_message.tool_calls:
        return "tools"
    return END

# 4. 構建圖形
workflow = StateGraph(AgentState)
workflow.add_node("agent", call_model)
workflow.add_node("tools", tool_node)

workflow.set_entry_point("agent")
workflow.add_conditional_edges("agent", should_continue)
workflow.add_edge("tools", "agent")

app = workflow.compile(checkpointer=checkpointer, store=store)

# 5. 測試執行
inputs = {
    "messages": [
        HumanMessage(content="我需要處理一個任務：主題是『寫週報』，描述是『整理本週進度並發送郵件, 請列給我詳細的任務清單, 並實作任務給我最後結果")
    ]
}

config = {"configurable": {"thread_id": "user_123_0503_003"}}

for chunk in app.stream(inputs, config=config, stream_mode="values"):
    # print(chunk)
    chunk["messages"][-1].pretty_print()