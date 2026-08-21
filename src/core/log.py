import logging
import sys


def setup_logging():
    """Configure system-wide standard logging properties.

    Sets up the Python `logging` module to output to stdout with a predefined
    formatting structure including timestamps, log levels, file names, and line numbers.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(filename)s:%(lineno)d | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
        force=True,
    )


def get_logger(name: str) -> logging.Logger:
    """Retrieve a configured logger instance by name.

    Args:
        name (str): The name of the module or context requesting the logger (usually __name__).

    Returns:
        logging.Logger: The configured Logger object.
    """
    return logging.getLogger(name)


logger = logging.getLogger(__name__)
