from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from typing import Optional, Any, Dict
from langgraph.prebuilt import InjectedStore
from typing import Annotated
import uuid
from langchain_core.runnables import RunnableConfig


llm = ChatOpenAI(model="qwen3.5-2b", temperature=0, base_url="http://localhost:1234/v1", api_key="")


# --- 定義 A2A 工具 ---

_writer_prompt = "請提供清楚的任務描述，以便寫作 Agent 產出高品質內容。"
_email_prompt = "請確保提供郵件正文。"

_writer_description = """當需要撰寫詳細週報、文案，呼叫此專業寫作 Agent。且呼叫寫作 Agent。處理後的詳細內容會存入 Store 中的 output_key。"""
_email_description = """當需要格式化郵件或準備發送郵件時，呼叫此郵件專家 Agent。"""

@tool(name_or_callable="Writer", description=_writer_description)
def call_writer_agent(store: Annotated[Any, InjectedStore], config: RunnableConfig, task_description: str, output_key: str,):
    
    # 這裡放你原本在 Worker 節點裡的 A2A 邏輯
    # 例如：requests.post(...)
    print(f"--- [A2A Tool] 正在請求寫作 Agent 處理：{task_description}... ---")

    # writer_message = SystemMessage(
    #     content=f"你是一個負責撰寫詳細週報、文案的專家。目前有以下敘述：\n\n{task_description}"
    # )
    # writer_message = [writer_message]

    context_id = config.get("configurable", {}).get("thread_id")

    writer_messages = [
        SystemMessage(content="你是一個負責撰寫詳細週報、文案的專家。"),
        HumanMessage(content=f"這是針對『{task_description}』產生的五百字超長週報內容")
    ]

    remote_response = llm.invoke(writer_messages)

    namespace = ("task_data", context_id)

    store.put(namespace, output_key, {"content": remote_response.content})
    
    # 模擬遠端 Agent 回傳
    # remote_response = f"【寫作 Agent 報告】已完成「{task_description[:10]}」的詳細拆解: 1.蒐集資料 2.撰寫草稿 3.校對。"
    return remote_response

@tool(name_or_callable="Email", description=_email_description)
def call_email_agent(store: Annotated[Any, InjectedStore], config: RunnableConfig, data_key: str, recipient: str = "manager"):
    
    context_id = config.get("configurable", {}).get("thread_id")

    namespace = ("task_data", context_id)
    item = store.get(namespace, data_key)
    
    if not item:
        return "錯誤：找不到對應的資料內容。"
    
    actual_content = item.value["content"]
    # 執行郵件邏輯...
    return f"郵件已根據索引 {data_key} 中的內容（長度：{len(actual_content)}）發送成功。"

