import sys
from loguru import logger

# Remove default handler
logger.remove()

# Add a professional console handler
logger.add(
    sys.stdout, 
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO"
)

# Add a file handler for production logs
logger.add(
    "logs/app.log", 
    rotation="1 week", 
    retention="1 month", 
    level="ERROR",
    compression="zip"
)

def get_logger():
    return logger
