import logging
import sys

class RequestIDFilter(logging.Filter):
    """Ensures request_id is always present in log records."""
    def filter(self, record):
        if not hasattr(record, "request_id"):
            record.request_id = "-"
        return True

def setup_logging():
    """Configures structured application logging."""
    logger = logging.getLogger("security_pipeline")
    logger.setLevel(logging.INFO)
    
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.addFilter(RequestIDFilter())
        formatter = logging.Formatter(
            "[%(asctime)s] [%(levelname)s] [ReqID: %(request_id)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
    return logger

logger = setup_logging()

def log_security_event(request_id: str, is_safe: bool, reason: str, status: str):
    """Logs security decisions without revealing sensitive user payloads or API keys."""
    extra = {"request_id": request_id}
    if not is_safe:
        logger.warning(
            f"SECURITY BLOCK | Decision: Safe={is_safe} | Status: {status} | Reason: {reason}",
            extra=extra
        )
    else:
        logger.info(
            f"SECURITY PERMIT | Decision: Safe={is_safe} | Status: {status} | Reason: {reason}",
            extra=extra
        )
