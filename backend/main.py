from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
import uuid
import os
from datetime import datetime

app = FastAPI(title="Task Manager API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Determine the base path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend", "dist")

# Mount static files if exists
if os.path.exists(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

# In-memory storage (replace with database in production)
tasks_db = {}

# Models
class Task(BaseModel):
    id: Optional[str] = None
    title: str
    description: Optional[str] = ""
    completed: bool = False
    priority: str = "medium"  # low, medium, high
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    completed: Optional[bool] = None
    priority: Optional[str] = None

# Helper functions
def generate_id():
    return str(uuid.uuid4())

def get_timestamp():
    return datetime.now().isoformat()

# Routes
@app.get("/")
async def root():
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Task Manager API is running", "version": "1.0.0"}

@app.get("/tasks", response_model=List[Task])
async def get_tasks():
    """Get all tasks"""
    tasks = list(tasks_db.values())
    # Sort by created_at descending
    tasks.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return tasks

@app.get("/tasks/{task_id}", response_model=Task)
async def get_task(task_id: str):
    """Get a single task by ID"""
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    return tasks_db[task_id]

@app.post("/tasks", response_model=Task)
async def create_task(task: Task):
    """Create a new task"""
    task_id = generate_id()
    timestamp = get_timestamp()
    
    new_task = Task(
        id=task_id,
        title=task.title,
        description=task.description,
        completed=task.completed,
        priority=task.priority,
        created_at=timestamp,
        updated_at=timestamp
    )
    
    tasks_db[task_id] = new_task.model_dump()
    return new_task

@app.put("/tasks/{task_id}", response_model=Task)
async def update_task(task_id: str, task_update: TaskUpdate):
    """Update an existing task"""
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    
    existing_task = tasks_db[task_id]
    update_data = task_update.model_dump(exclude_unset=True)
    
    # Update fields
    for field, value in update_data.items():
        existing_task[field] = value
    
    existing_task["updated_at"] = get_timestamp()
    tasks_db[task_id] = existing_task
    
    return Task(**existing_task)

@app.delete("/tasks/{task_id}")
async def delete_task(task_id: str):
    """Delete a task"""
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    
    del tasks_db[task_id]
    return {"message": "Task deleted successfully"}

@app.delete("/tasks")
async def delete_completed_tasks():
    """Delete all completed tasks"""
    task_ids_to_delete = [
        task_id for task_id, task in tasks_db.items() 
        if task.get("completed", False)
    ]
    
    for task_id in task_ids_to_delete:
        del tasks_db[task_id]
    
    return {"message": f"Deleted {len(task_ids_to_delete)} completed tasks"}

@app.post("/tasks/{task_id}/toggle")
async def toggle_task(task_id: str):
    """Toggle task completion status"""
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    
    tasks_db[task_id]["completed"] = not tasks_db[task_id].get("completed", False)
    tasks_db[task_id]["updated_at"] = get_timestamp()
    
    return tasks_db[task_id]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
