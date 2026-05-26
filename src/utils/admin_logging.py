import logging
from logging.handlers import RotatingFileHandler
import os

# Directory for log files
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), '..', 'logs')
os.makedirs(LOG_DIR, exist_ok=True)

ADMIN_LOG_FILE = os.path.join(LOG_DIR, 'admin_actions.log')

admin_logger = logging.getLogger('admin_actions')
admin_logger.setLevel(logging.INFO)

# Rotating file handler: 1MB per file, keep 5 backups
handler = RotatingFileHandler(ADMIN_LOG_FILE, maxBytes=1_000_000, backupCount=5)
formatter = logging.Formatter('%(asctime)s %(levelname)s %(message)s')
handler.setFormatter(formatter)

if not admin_logger.hasHandlers():
    admin_logger.addHandler(handler)

def log_admin_action(user_id: int, action: str, details: str = ""):
    """Log an admin action.
    
    Args:
        user_id: ID of the admin user
        action: Action performed (e.g., 'change_avatar')
        details: Optional details about the action
    """
    msg = f"AdminUser={user_id} Action={action} Details={details}"
    admin_logger.info(msg)
