from typing import Optional, Any, Dict
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from langchain.tools import ToolRuntime
from langchain_core.runnables import RunnableConfig
from langgraph.prebuilt import InjectedStore
from typing import Annotated
import uuid


tool_prompt = """
`Use this tool to create a structured task list for your current coding session. This helps you track progress, organize complex tasks, and demonstrate thoroughness to the user.
It also helps the user understand the progress of the task and overall progress of their requests.

## When to Use This Tool

Use this tool proactively in these scenarios:

- Complex multi-step tasks - When a task requires 3 or more distinct steps or actions
- Non-trivial and complex tasks - Tasks that require careful planning or multiple operations
- Plan mode - When using plan mode, create a task list to track the work
- User explicitly requests todo list - When the user directly asks you to use the todo list
- User provides multiple tasks - When users provide a list of things to be done (numbered or comma-separated)
- After receiving new instructions - Immediately capture user requirements as tasks
- When you start working on a task - Mark it as in_progress BEFORE beginning work
- After completing a task - Mark it as completed and add any new follow-up tasks discovered during implementation

## When NOT to Use This Tool

Skip using this tool when:
- There is only a single, straightforward task
- The task is trivial and tracking it provides no organizational benefit
- The task can be completed in less than 3 trivial steps
- The task is purely conversational or informational

NOTE that you should not use this tool if there is only one trivial task to do. In this case you are better off just doing the task directly.

## Task Fields

- **subject**: A brief, actionable title in imperative form (e.g., "Fix authentication bug in login flow")
- **description**: What needs to be done
- **activeForm** (optional): Present continuous form shown in the spinner when the task is in_progress (e.g., "Fixing authentication bug"). If omitted, the spinner shows the subject instead.

All tasks are created with status \`pending\`.

## Tips

- Create tasks with clear, specific subjects that describe the outcome
- After creating tasks, use TaskUpdate to set up dependencies (blocks/blockedBy) if needed
- Check TaskList first to avoid creating duplicate tasks
"""
_description = """Create a new task in the task list"""


# --- 定義輸入 Schema (對應 Zod) ---
class TaskCreateInput(BaseModel):
    subject: str = Field(description="A brief title for the task")
    description: str = Field(description="What needs to be done")
    activeForm: Optional[str] = Field(
        default=None, 
        description='Present continuous form shown in spinner when in_progress (e.g., "Running tests")'
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None, 
        description="Arbitrary metadata to attach to the task"
    )

# --- 定義工具本體 ---
@tool(name_or_callable="TaskCreate", description=_description, args_schema=TaskCreateInput)
# @tool
def create_task_tool(runtime: ToolRuntime, store: Annotated[Any, InjectedStore], config: RunnableConfig, subject: str, description: str, activeForm: str = None, metadata: dict = None):
    # 注意：這裡應對接你實際的後端 API 或資料庫邏輯
    # 模擬原本的 createTask 與 hooks 邏輯
    try:
        # print(runtime)
        # print(store)
        # 1. 模擬 getTaskListId() 與 createTask()
        # task_id = "TASK-123" # 假設產生的 ID
        task_id = f"TASK-{uuid.uuid4().hex[:4].upper()}"

        task_data = {
            "id": task_id,
            "subject": subject,
            "description": description,
            "activeForm": activeForm,
            "metadata": metadata
        }

        # print(task_data)
        
        # 存入 Store：namespace 可以是 (user_id, 'tasks')
        store.put(("tasks",), task_id, task_data)

        # print("store success")
            
        # 2. 模擬 executeTaskCreatedHooks 邏輯
        # 如果有 blocking errors，就在這裡 raise ValueError
        blocking_errors = [] 
        if blocking_errors:
            # 模擬 deleteTask(taskId)
            raise ValueError("\n".join(blocking_errors))

        # 3. 模擬原本 context.setAppState 的行為 
        # (在 LangGraph 中通常透過返回特定的狀態更新來達成)
        
        return f"Task #{task_id} created successfully: {subject}"
    
    except Exception as e:
        return f"Error creating task: {str(e)}"