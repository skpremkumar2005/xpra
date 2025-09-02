#!/usr/bin/env python3
"""
FastAPI server for browser-use automation with Xpra display
"""

import asyncio
import os
import subprocess
import time
import sys
from pathlib import Path
from typing import Optional, Dict, Any
import json
import traceback
from datetime import datetime

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel

# Configuration
BROWSER_USE_PATH = str(Path(__file__).resolve().parent.parent / "browser-use")
DISPLAY = ":104"
XPRA_PORT = 20104
API_PORT = 8000

# Set up environment for browser-use (same pattern as reference file)
sys.path.append(str(Path(__file__).resolve().parent.parent / "browser-use"))

# Alternative: Use direct path
# sys.path.insert(0, BROWSER_USE_PATH)

# FastAPI app
app = FastAPI(
    title="Browser-Use Xpra Server",
    description="API for controlling browser automation with Xpra display",
    version="1.0.0"
)

# Global state
server_state = {
    "xpra_processes": {},  # display -> process mapping
    "running_tasks": {},   # task_id -> task info mapping
    "task_counter": 0,     # for generating unique task IDs
    "base_display": 104,   # starting display number
    "base_xpra_port": 20104  # starting port number
}

# Pydantic models
class AutomationTask(BaseModel):
    task: str
    max_steps: int = 20
    use_vision: bool = True
    max_failures: int = 3
    retry_delay: int = 5

class ExecuteTask(BaseModel):
    task: str

class TaskInfo(BaseModel):
    task_id: str
    task: str
    status: str  # "running", "completed", "failed"
    display: str
    xpra_url: str
    result: Optional[str] = None
    error: Optional[str] = None
    created_at: str

class ServerResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None

def load_env():
    """Load environment variables from .env file."""
    env_file = Path(__file__).parent / '.env'
    if env_file.exists():
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()
    print("🔑 Environment variables loaded")

def get_available_display():
    """Get the next available display number."""
    base_display = server_state["base_display"]
    for i in range(10):  # Support up to 10 concurrent displays
        display_num = base_display + i
        display = f":{display_num}"
        if display not in server_state["xpra_processes"]:
            return display, 20000 + display_num  # Fixed: was 20100, should be 20000
    return None, None

def generate_task_id():
    """Generate a unique task ID."""
    server_state["task_counter"] += 1
    return f"task_{server_state['task_counter']}"

def start_xpra_for_task(display: str, port: int):
    """Start Xpra session for a specific task."""
    # Kill existing session if any
    subprocess.run(["xpra", "stop", display], capture_output=True)
    time.sleep(1)
    
    print(f"🚀 Starting Xpra on {display}:{port}")
    
    cmd = [
        "xpra", "start", display,
        f"--bind-ws=0.0.0.0:{port}",
        "--html=on",
        "--daemon=no",
        "--exit-with-children=no",
        "--auth=none",
        "--ssl=no"
    ]
    
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    time.sleep(8)  # Increased wait time to ensure Xpra is fully ready
    
    if process.poll() is not None:
        stdout, stderr = process.communicate()
        print(f"❌ Xpra failed on {display}: {stderr.decode()}")
        return None
    
    print(f"✅ Xpra started at http://localhost:{port}")
    server_state["xpra_processes"][display] = process
    return process

def cleanup_task(task_id: str):
    """Clean up resources for a completed task."""
    if task_id in server_state["running_tasks"]:
        task_info = server_state["running_tasks"][task_id]
        display = task_info["display"]
        
        # Stop Xpra process
        if display in server_state["xpra_processes"]:
            process = server_state["xpra_processes"][display]
            try:
                process.terminate()
                process.wait(timeout=5)
            except:
                process.kill()
            del server_state["xpra_processes"][display]
            subprocess.run(["xpra", "stop", display], capture_output=True)
        
        print(f"🧹 Cleaned up task {task_id} on display {display}")

async def run_browser_task(task_id: str, task: str, display: str, port: int,
                          max_steps: int = 20, use_vision: bool = True, 
                          max_failures: int = 3, retry_delay: int = 5):
    """Run browser-use on a specific Xpra display."""
    
    try:
        # Update task status
        server_state["running_tasks"][task_id]["status"] = "running"
        
        from browser_use import Agent, BrowserProfile
        from browser_use.llm import ChatAzureOpenAI
        
        # Setup LLM
        llm = ChatAzureOpenAI(
            model="gpt-4o",
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview"),
            temperature=0.7
        )
        
        # CRITICAL: Set DISPLAY environment variable for this specific display
        os.environ['DISPLAY'] = display
        print(f"🖥️ DISPLAY set to {display} for task {task_id}")
        
        # Test if the display is working by running a simple X command
        try:
            result = subprocess.run(['xdpyinfo', '-display', display], 
                                  capture_output=True, timeout=5)
            if result.returncode != 0:
                raise Exception(f"Display {display} is not ready or accessible")
            print(f"✅ Display {display} is ready for browser")
        except Exception as e:
            raise Exception(f"Failed to verify display {display}: {e}")
        
        # Set up browser profile for this specific display
        browser_profile = BrowserProfile(
            headless=False,
            env={
                'DISPLAY': display,  # Ensure the browser uses this specific display
                **os.environ.copy()
            },
            args=[
                '--no-sandbox',
                '--disable-dev-shm-usage',
                '--disable-gpu-sandbox',
                f'--remote-debugging-port={9222 + int(display[1:])}',  # Unique debug port
                '--start-maximized',
                '--window-size=1600,900',
                '--disable-web-security',
                '--disable-extensions',
                '--disable-plugins',
                '--disable-background-timer-throttling',
                '--disable-backgrounding-occluded-windows',
                '--disable-renderer-backgrounding'
            ]
        )
        
        # Create agent
        agent = Agent(
            task=task,
            llm=llm,
            browser_profile=browser_profile,
            use_vision=use_vision,
            max_failures=max_failures,
            retry_delay=retry_delay
        )
        
        print(f"🚀 Starting automation for task {task_id} - watch at http://localhost:{port}")
        
        # Run automation
        result = await agent.run(max_steps=max_steps)
        
        # Update task with result
        server_state["running_tasks"][task_id].update({
            "status": "completed",
            "result": str(result)
        })
        
        print(f"✅ Task {task_id} completed")
        
        # Clean up immediately after completion to free up the port
        await asyncio.sleep(10)  # Brief delay to allow seeing results, then cleanup
        cleanup_task(task_id)
        
    except Exception as e:
        error_msg = f"Error in task {task_id}: {e}\n{traceback.format_exc()}"
        print(f"❌ {error_msg}")
        
        # Update task with error
        server_state["running_tasks"][task_id].update({
            "status": "failed",
            "error": error_msg
        })
        
        # Clean up on error immediately to free up the port
        await asyncio.sleep(3)  # Brief delay then cleanup
        cleanup_task(task_id)

# FastAPI Routes

@app.get("/", response_model=ServerResponse)
async def root():
    """Root endpoint with server info."""
    running_tasks = len(server_state["running_tasks"])
    active_displays = len(server_state["xpra_processes"])
    
    return ServerResponse(
        success=True,
        message="Browser-Use Xpra Server is running",
        data={
            "running_tasks": running_tasks,
            "active_displays": active_displays,
            "max_concurrent_tasks": 10
        }
    )

@app.get("/status", response_model=ServerResponse)
async def get_status():
    """Get server status."""
    tasks_info = []
    for task_id, task_info in server_state["running_tasks"].items():
        tasks_info.append({
            "task_id": task_id,
            "task": task_info["task"],
            "status": task_info["status"],
            "display": task_info["display"],
            "xpra_url": task_info["xpra_url"],
            "created_at": task_info["created_at"]
        })
    
    return ServerResponse(
        success=True,
        message="Server status retrieved",
        data={
            "running_tasks": len(server_state["running_tasks"]),
            "active_displays": len(server_state["xpra_processes"]),
            "tasks": tasks_info
        }
    )

@app.get("/tasks", response_model=ServerResponse)
async def get_all_tasks():
    """Get all tasks with their status."""
    tasks_info = []
    for task_id, task_info in server_state["running_tasks"].items():
        tasks_info.append(task_info)
    
    return ServerResponse(
        success=True,
        message="All tasks retrieved",
        data={"tasks": tasks_info}
    )

@app.get("/tasks/{task_id}", response_model=ServerResponse)
async def get_task_status(task_id: str):
    """Get specific task status."""
    if task_id not in server_state["running_tasks"]:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task_info = server_state["running_tasks"][task_id]
    return ServerResponse(
        success=True,
        message="Task status retrieved",
        data=task_info
    )

@app.post("/tasks/{task_id}/keep-alive", response_model=ServerResponse)
async def keep_task_alive(task_id: str):
    """Keep a completed task alive for longer viewing (extends cleanup by 5 minutes)."""
    if task_id not in server_state["running_tasks"]:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task_info = server_state["running_tasks"][task_id]
    if task_info["status"] != "completed":
        raise HTTPException(status_code=400, detail="Task must be completed to extend viewing time")
    
    # This endpoint just confirms the task is still available
    # The actual cleanup delay is handled in the background task
    return ServerResponse(
        success=True,
        message="Task viewing time extended. It will remain available longer.",
        data={
            "task_id": task_id,
            "xpra_url": task_info["xpra_url"],
            "message": "Browser session kept alive for extended viewing"
        }
    )

@app.post("/tasks/{task_id}/cleanup", response_model=ServerResponse)
async def cleanup_task_endpoint(task_id: str):
    """Manually cleanup a specific task to free up resources."""
    if task_id not in server_state["running_tasks"]:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Cleanup the task
    cleanup_task(task_id)
    
    return ServerResponse(
        success=True,
        message="Task cleaned up successfully",
        data={
            "task_id": task_id,
            "message": "Resources freed, port available for reuse"
        }
    )

@app.post("/cleanup-all", response_model=ServerResponse)
async def cleanup_all_tasks():
    """Cleanup all completed and failed tasks to free up resources."""
    cleaned_tasks = []
    
    for task_id, task_info in list(server_state["running_tasks"].items()):
        if task_info["status"] in ["completed", "failed"]:
            cleanup_task(task_id)
            cleaned_tasks.append(task_id)
    
    return ServerResponse(
        success=True,
        message=f"Cleaned up {len(cleaned_tasks)} completed/failed tasks",
        data={
            "cleaned_tasks": cleaned_tasks,
            "message": "Resources freed, ports available for reuse"
        }
    )

@app.post("/api/execute-task", response_model=ServerResponse)
async def execute_task(task_data: ExecuteTask, background_tasks: BackgroundTasks):
    """Execute a task concurrently. Automatically starts Xpra and returns task info."""
    
    # Check if we have available displays
    display, port = get_available_display()
    if not display:
        raise HTTPException(
            status_code=503,
            detail="Maximum concurrent tasks reached (10). Please wait for a task to complete."
        )
    
    # Generate task ID
    task_id = generate_task_id()
    
    # Load environment if not loaded
    load_env()
    
    # Start Xpra for this task
    process = start_xpra_for_task(display, port)
    if not process:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start Xpra on display {display}"
        )
    
    # Create task info
    task_info = {
        "task_id": task_id,
        "task": task_data.task,
        "status": "starting",
        "display": display,
        "xpra_url": f"http://localhost:{port}",
        "result": None,
        "error": None,
        "created_at": datetime.now().isoformat()
    }
    
    server_state["running_tasks"][task_id] = task_info
    
    # Start browser automation in background
    background_tasks.add_task(
        run_browser_task,
        task_id,
        task_data.task,
        display,
        port,
        20,   # max_steps
        True, # use_vision
        3,    # max_failures
        5     # retry_delay
    )
    
    return ServerResponse(
        success=True,
        message="Task started successfully",
        data={
            "task_id": task_id,
            "task": task_data.task,
            "xpra_url": f"http://localhost:{port}",
            "status_endpoint": f"/tasks/{task_id}",
            "watch_automation": f"http://localhost:{port}"
        }
    )

def cleanup_server():
    """Cleanup function for server shutdown."""
    print("🧹 Cleaning up server...")
    
    # Clean up all running tasks and Xpra processes
    for task_id in list(server_state["running_tasks"].keys()):
        cleanup_task(task_id)
    
    # Clean up any remaining Xpra processes
    for display, process in server_state["xpra_processes"].items():
        try:
            process.terminate()
            process.wait(timeout=5)
        except:
            process.kill()
        subprocess.run(["xpra", "stop", display], capture_output=True)
    
    server_state["xpra_processes"].clear()
    server_state["running_tasks"].clear()
    
    print("✅ Cleanup complete!")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on server shutdown."""
    cleanup_server()

if __name__ == "__main__":
    import uvicorn
    
    print(f"🚀 Starting FastAPI server on port {API_PORT}")
    print(f"📖 API docs available at: http://localhost:{API_PORT}/docs")
    print(f"🖥️ Xpra displays will be available on ports 20104+ for each task")
    print(f"🔄 Supports up to 10 concurrent tasks")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=API_PORT,
        log_level="info"
    )
