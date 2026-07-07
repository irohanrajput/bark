import asyncio
import functools
import logging
import time
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)


def timed(name: str | None = None) -> Callable:
    def decorator(func: Callable) -> Callable:
        label = name or func.__name__

        if asyncio.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                start = time.perf_counter()
                try:
                    return await func(*args, **kwargs)
                finally:
                    logger.info(
                        "timing stage=%s duration_ms=%.2f",
                        label,
                        (time.perf_counter() - start) * 1000,
                    )
            return async_wrapper

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.perf_counter()
            try:
                return func(*args, **kwargs)
            finally:
                logger.info(
                    "timing stage=%s duration_ms=%.2f",
                    label,
                    (time.perf_counter() - start) * 1000,
                )
        return sync_wrapper

    return decorator
