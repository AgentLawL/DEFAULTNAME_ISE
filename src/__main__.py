"""
Entry point for running ISE as a module: python -m src
"""
from src.main import app
import uvicorn
from src import config

if __name__ == "__main__":
    uvicorn.run(
        "src.main:app",
        host=config.HOST,
        port=config.PORT,
        reload=config.DEBUG
    )
