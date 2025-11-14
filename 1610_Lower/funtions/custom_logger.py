import logging
from pathlib import Path

class Logger:
    def __init__(self, log_file="logs/app.log", level=logging.INFO, console_output=True):
        self.log_file = Path(log_file)
        self.level = level
        self.console_output = console_output
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger()
        self.logger.setLevel(self.level)
        self.logger.addHandler(self._get_file_handler())
        if self.console_output:
            self.logger.addHandler(logging.StreamHandler())

    def _get_file_handler(self):
        formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
        file_handler = logging.FileHandler(self.log_file, mode='a')
        file_handler.setFormatter(formatter)
        return file_handler

    def info(self, message):
        self.logger.info(message)

    def warning(self, message):
        self.logger.warning(message)

    def error(self, message):
        self.logger.error(message)

    def debug(self, message):
        self.logger.debug(message)

    def critical(self, message):
        self.logger.critical(message)

    def log(self, level, message):
        self.logger.log(level, message)

logger = Logger()