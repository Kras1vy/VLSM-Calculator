"""
Development server launcher for VLSM Calculator.
Starts the FastAPI application with hot reload enabled.
"""

if __name__ == "__main__":
    import uvicorn

    print("Starting VLSM Subnet Calculator")
    print("Web interface: http://127.0.0.1:8000")
    print("API docs: http://127.0.0.1:8000/docs")
    print(" Health check: http://127.0.0.1:8000/health")
    print("-" * 50)

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True, log_level="info")
