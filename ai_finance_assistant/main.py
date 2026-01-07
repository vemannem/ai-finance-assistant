import uvicorn
from src.api import create_app
from src.utils import setup_logging
import os

# Setup logging
setup_logging()

# Create app
app = create_app()

if __name__ == "__main__":
    # Use reload=True only in development, disabled by default for stability
    reload_enabled = os.environ.get("RELOAD", "false").lower() == "true"
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=False  # Disable for stability in background mode
    )
