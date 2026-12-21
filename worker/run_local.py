"""Run the worker locally for testing."""
import asyncio
import logging
import sys
from pathlib import Path

import uvicorn

# Add the parent directory to sys.path
sys.path.insert(0, str(Path(__file__).parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


async def main():
    """Run the worker locally."""
    logger.info("Starting NurseDeck worker locally...")
    logger.info("Phase 3: Ingestion worker on Render")
    logger.info("API will be available at http://localhost:10000")
    logger.info("Health endpoint: http://localhost:10000/health")
    logger.info("Press Ctrl+C to stop")
    
    # Run uvicorn
    config = uvicorn.Config(
        "app.main:app",
        host="0.0.0.0",
        port=10000,
        reload=False,
        log_level="info",
    )
    server = uvicorn.Server(config)
    await server.serve()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Worker stopped by user")