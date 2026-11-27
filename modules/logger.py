"""Activity logging. Every user action and error is written to logs/activity.log."""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = ROOT / "logs"
_configured = False


def get_logger(name="ossim"):
    """Return the shared application logger (configured once)."""
    global _configured
    logger = logging.getLogger("ossim")
    if not _configured:
        logger.setLevel(logging.DEBUG)
        try:
            LOG_DIR.mkdir(exist_ok=True)
            fh = RotatingFileHandler(LOG_DIR / "activity.log", maxBytes=500_000,
                                     backupCount=3, encoding="utf-8")
            fh.setFormatter(logging.Formatter(
                "%(asctime)s | %(levelname)-7s | %(module)s | %(message)s"))
            logger.addHandler(fh)
        except OSError:  # read-only folder etc. - never crash because of logging
            logger.addHandler(logging.NullHandler())
        logger.propagate = False
        _configured = True
    return logger if name == "ossim" else logger.getChild(name)
