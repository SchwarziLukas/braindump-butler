"""Todo API endpoints."""

from fastapi import APIRouter, HTTPException

from backend.models.schemas import (
    TodoCreateInput,
    TodoItem,
    TodoListResponse,
    TodoUpdateInput,
)
from backend.services.todo_service import todo_service

router = APIRouter(prefix="/todos", tags=["todos"])


@router.get("/", response_model=TodoListResponse)
async def list_todos():
    """Get all todos."""
    todos = await todo_service.list_todos()
    open_count = sum(1 for t in todos if not t.done)
    done_count = sum(1 for t in todos if t.done)
    return TodoListResponse(
        todos=todos,
        total=len(todos),
        open_count=open_count,
        done_count=done_count,
    )


@router.post("/", response_model=TodoItem, status_code=201)
async def create_todo(body: TodoCreateInput):
    """Create a new todo."""
    item = await todo_service.add_todo(
        text=body.text,
        priority=body.priority,
        due=body.due,
        tags=body.tags,
    )
    return item


@router.patch("/{todo_id}", response_model=TodoItem)
async def update_todo(todo_id: str, body: TodoUpdateInput):
    """Update an existing todo."""
    updated = await todo_service.update_todo(
        todo_id,
        text=body.text,
        done=body.done,
        priority=body.priority,
        due=body.due,
        tags=body.tags,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Todo not found")
    return updated


@router.delete("/{todo_id}")
async def delete_todo(todo_id: str):
    """Delete a todo."""
    deleted = await todo_service.delete_todo(todo_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Todo not found")
    return {"success": True}


@router.post("/reorder")
async def reorder_todos(body: dict):
    """Reorder todos by providing a list of IDs in desired order."""
    ids = body.get("ids", [])
    if not ids:
        raise HTTPException(status_code=400, detail="ids list required")
    todos = await todo_service.reorder_todos(ids)
    return {"success": True, "todos": todos}
