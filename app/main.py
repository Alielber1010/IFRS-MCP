"""
Main FastAPI application entry point.
"""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import os

from app.config import settings
from app.data_access.database import init_db
from app.security.logging import setup_logging
from app.api.routes import queries, data, auth
from app.mcp_server import mcp_app

# Setup logging
setup_logging()

# Initialize database
init_db()

# FastAPI must receive the MCP app's lifespan so the session manager initialises properly
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="ERP LLM System - Natural language querying for ERP data",
    lifespan=mcp_app.lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(queries.router, prefix="/api/v1")
app.include_router(data.router, prefix="/api/v1")
app.include_router(auth.router, prefix="/api/v1")


@app.get("/")
async def root():
    """Root endpoint - serve frontend."""
    frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend", "index.html")
    if os.path.exists(frontend_path):
        return FileResponse(frontend_path)
    return {"message": "ERP LLM System API", "version": settings.app_version}


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": settings.app_version,
        "database": "connected"
    }


@app.get("/add")
async def add_numbers(x: float, y: float):
    """Add two numbers x and y using Python and return the result."""
    result = x + y
    return {
        "x": x,
        "y": y,
        "result": result
    }


# Serve static files
static_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Mount MCP at /mcp — path="/" is set inside mcp_app so no double prefix
app.mount("/mcp", mcp_app)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
