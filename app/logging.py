import logging
import shutil
import sys
import textwrap

from app.config import settings

# Framework loggers that ship their own handlers/format — we strip those and let
# them bubble to our root handler, so every line looks the same.
_REROUTE = ("uvicorn", "uvicorn.error", "uvicorn.access", "fastapi", "py.warnings")

# Third-party loggers we only want to hear from when something is wrong.
_QUIET = {
    "faster_whisper": logging.WARNING,
    "httpx": logging.WARNING,
    "httpcore": logging.WARNING,
}


class ConsoleFormatter(logging.Formatter):
    """One line per log: `HH:MM:SS [WARN|ERROR] message`.

    INFO has no level label; WARN is yellow, ERROR is red — the label alone
    carries the level (no `level=` key, no JSON). Long lines wrap with the
    continuation aligned under the message. Used in every environment, so local
    and prod look identical.
    """

    _YELLOW = "\033[1;33m"
    _RED = "\033[0;31m"
    _DIM = "\033[2m"
    _NC = "\033[0m"
    _INDENT = " " * 9  # width of "HH:MM:SS "

    def __init__(self, colors: bool = True) -> None:
        super().__init__()
        self._colors = colors

    def _c(self, code: str, text: str) -> str:
        return f"{code}{text}{self._NC}" if self._colors else text

    def format(self, record: logging.LogRecord) -> str:
        ts = self.formatTime(record, "%H:%M:%S")
        msg = " ".join(record.getMessage().splitlines())

        if record.levelno >= logging.ERROR:
            tag = self._c(self._RED, "ERROR") + " "
            body = f"{record.name}: {msg}"
        elif record.levelno >= logging.WARNING:
            tag = self._c(self._YELLOW, "WARN ") + " "
            body = f"{record.name}: {msg}"
        else:
            tag = ""
            body = msg

        wrapped = self._wrap(body)
        first = f"{self._c(self._DIM, ts)} {tag}{wrapped[0]}"
        rest = [f"{self._INDENT}{line}" for line in wrapped[1:]]
        out = "\n".join([first] + rest)

        if record.exc_info:
            tb = self.formatException(record.exc_info)
            out += "\n" + "\n".join(
                f"{self._INDENT}{self._c(self._RED, line)}" for line in tb.splitlines()
            )
        return out

    def _wrap(self, text: str) -> list[str]:
        width = shutil.get_terminal_size((120, 24)).columns
        return textwrap.wrap(text, width=max(40, width - len(self._INDENT))) or [""]


class AccessLogFilter(logging.Filter):
    """Strip the client address from uvicorn access logs.

    Rewrites `<ip> - "GET / HTTP/1.1" 200` to `"GET / HTTP/1.1" 200`.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        if (
            record.name == "uvicorn.access"
            and isinstance(record.args, tuple)
            and len(record.args) == 5
        ):
            _client, method, path, http_version, status = record.args
            record.msg = '"%s %s HTTP/%s" %s'
            record.args = (method, path, http_version, status)
        return True


def configure_logging() -> None:
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    # One handler, one formatter, one shape — same in every environment.
    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(log_level)
    handler.setFormatter(ConsoleFormatter(colors=settings.log_colors))
    handler.addFilter(AccessLogFilter())

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(log_level)

    # Route framework loggers + Python warnings through the same handler so
    # nothing prints in its own format.
    logging.captureWarnings(True)
    for name in _REROUTE:
        lg = logging.getLogger(name)
        lg.handlers.clear()
        lg.propagate = True

    for name, level in _QUIET.items():
        logging.getLogger(name).setLevel(level)
