import os
import uvicorn
from server import app

if __name__ == "__main__":
    # Production configuration
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    workers = int(os.getenv("WORKERS", 4))
    
    print(f"🚀 Starting production server on {host}:{port} with {workers} workers")
    
    uvicorn.run(
        "server:app",
        host=host,
        port=port,
        workers=workers,
        reload=False,
        access_log=True,
        log_level="info"
    )
