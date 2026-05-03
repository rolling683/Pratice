from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from langgraph.prebuilt import InjectedStore
from typing import Annotated


tool_prompt = """
Use this tool to retrieve a task by its ID from the task list.

## When to Use This Tool

- When you need the full description and context before starting work on a task
- To understand task dependencies (what it blocks, what blocks it)
- After being assigned a task, to get complete requirements

## Output

Returns full task details:
- **subject**: Task title
- **description**: Detailed requirements and context
- **status**: 'pending', 'in_progress', or 'completed'
- **blocks**: Tasks waiting on this one to complete
- **blockedBy**: Tasks that must complete before this one can start

## Tips

- After fetching a task, verify its blockedBy list is empty before beginning work.
- Use TaskList to see all tasks in summary form
"""
_description = """Get a task by ID from the task list"""

# --- 1. 定義狀態枚舉 (對應 TaskStatusSchema) ---
TaskStatus = Literal["pending", "in_progress", "completed", "cancelled"]

# --- 2. 定義輸入 Schema ---
class TaskGetInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    
    # 使用 alias 讓 LLM 傳入 taskId，Python 內部使用 task_id
    task_id: str = Field(
        alias="taskId", 
        description='The ID of the task to retrieve'
    )

# --- 3. 工具實作 ---
@tool(name_or_callable="TaskGet", description=_description, args_schema=TaskGetInput)
def get_task_tool(store: Annotated[Any, InjectedStore], task_id: str):
    """透過 ID 取得任務細節，包含狀態、描述以及依賴關係。"""
    
    # 這裡模擬 getTaskListId() 與 getTask(taskListId, taskId)
    # 在實際應用中，你會從資料庫或 API 獲取資料
    try:
            
        # 從 Store 讀取
        item = store.get(("tasks",), task_id)
        
        if not item:
            return "Task not found."
            
        task = item.value

        return f"Task #{task['id']}: {task['subject']}\nStatus: {task['status']}"

    except Exception as e:
        return f"Error retrieving task: {str(e)}"

# --- 5. 整合至 LangGraph 的方式 ---
# 與先前的範例相同，將其加入 tools 列表即可：
# tools = [create_task_tool, get_task_tool]