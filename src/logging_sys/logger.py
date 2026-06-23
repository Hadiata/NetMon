from loguru import logger
import sys

def setup_logger():
    logger.remove()
    # Only log warnings and above to console if available
    if sys.stderr:
        logger.add(sys.stderr, level="WARNING",
                   format="<red>{time:HH:mm:ss.SSS}</red> | <level>{level: <8}</level> | <level>{message}</level>")
    # Full debug log to file
    logger.add("netmon.log", rotation="10 MB", retention="7 days", level="DEBUG")