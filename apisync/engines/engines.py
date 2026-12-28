import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Any

import aiohttp
import yarl

from ..outputs.outputs import BasicOutput

logger = logging.getLogger(__name__)


class BasicEngine(ABC):
    @abstractmethod
    async def check_auth(self) -> bool:
        pass

    @abstractmethod
    async def gather_tasks(self):
        pass

    @abstractmethod
    async def define_task(self):
        pass

    @abstractmethod
    def execute(self):
        pass

    @abstractmethod
    def show(self) -> Any:
        pass


class RestEngine(BasicEngine):
    def __init__(
        self,
        static_url: str,
        param_name: str,
        param_range: list,
        output: BasicOutput,
        concurrency: int = 5,
        timeout: int = 45,
    ):
        self.static_url = static_url
        self.param_name = param_name
        self.param_range = param_range
        self.concurrency = concurrency
        self.output = output
        self.timeout = timeout

    async def gather_tasks(self):
        timeout = aiohttp.ClientTimeout(total=self.timeout)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            semaphore = asyncio.Semaphore(self.concurrency)
            lock = asyncio.Lock() if not self.output.is_async() else None
            tasks = [
                self.define_task(param_value, semaphore, lock, session)
                for param_value in self.param_range
            ]
            await asyncio.gather(*tasks)

    async def define_task(self, param_value, semaphore, lock, session):
        async with semaphore:
            new_data = None
            try:
                async with session.get(
                    self.static_url, params={self.param_name: param_value}
                ) as response:
                    if response.status == 200:
                        if self.output.raw_type == "text":
                            new_data = await response.text()
                        else:
                            new_data = await response.json()
                    else:
                        logger.warning(
                            "Request failed with status %s: %s",
                            response.status,
                            response.url,
                        )
            except (
                aiohttp.ClientConnectionError,
                aiohttp.ClientPayloadError,
                TimeoutError,
            ) as e:
                logger.warning(
                    "Request failed with exception %s: %s (%s)",
                    type(e).__name__,
                    yarl.URL(self.static_url).update_query({self.param_name: param_value}),
                    e,
                )
            if (lock is not None) and (new_data is not None):
                async with lock:
                    self.output.set_data(new_data)
            elif new_data is not None:
                self.output.set_data(new_data)

    async def check_auth(self, session):
        async with session.get(self.static_url) as check_response:
            is_ok = check_response.status == 200
            if not is_ok:
                logger.warning(
                    "Auth check failed with status %s: %s",
                    check_response.status,
                    check_response.url,
                )
            return is_ok

    def execute(self):
        asyncio.run(self.gather_tasks())

    def show(self):
        return self.output.get_data()


class MultiRestEngine(BasicEngine):
    def __init__(
        self,
        url_list: list,
        output: BasicOutput,
        concurrency: int = 5,
        timeout: int = 45,
        request_kwargs: dict | None = None,
    ):
        self.url_list = url_list
        self.concurrency = concurrency
        self.output = output
        self.request_kwargs = request_kwargs
        self.timeout = timeout

    async def gather_tasks(self):
        timeout = aiohttp.ClientTimeout(total=self.timeout)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            semaphore = asyncio.Semaphore(self.concurrency)
            lock = asyncio.Lock() if not self.output.is_async() else None
            tasks = [self.define_task(url, semaphore, lock, session) for url in self.url_list]
            await asyncio.gather(*tasks)

    async def define_task(self, url, semaphore, lock, session):
        async with semaphore:
            new_data = None
            try:
                async with session.get(url, **(self.request_kwargs or {})) as response:
                    if response.status == 200:
                        if self.output.raw_type == "text":
                            new_data = await response.text()
                        else:
                            new_data = await response.json()
                    else:
                        logger.warning(
                            "Request failed with status %s: %s",
                            response.status,
                            url,
                        )
            except (
                aiohttp.ClientConnectionError,
                aiohttp.ClientPayloadError,
                TimeoutError,
            ) as e:
                logger.warning(
                    "Request failed with exception %s: %s (%s)",
                    type(e).__name__,
                    url,
                    e,
                )
            if (lock is not None) and (new_data is not None):
                async with lock:
                    self.output.set_data(new_data)
            elif new_data is not None:
                self.output.set_data(new_data)

    async def check_auth(self, session):
        url = self.url_list[0]
        async with session.get(url, **(self.request_kwargs or {})) as check_response:
            is_ok = check_response.status == 200
            if not is_ok:
                logger.warning(
                    "Auth check failed with status %s: %s",
                    check_response.status,
                    url,
                )
            return is_ok

    def execute(self):
        asyncio.run(self.gather_tasks())

    def show(self):
        return self.output.get_data()


def create_engine(engine_type: str, **kwargs) -> BasicEngine:
    if engine_type == "rest":
        return RestEngine(**kwargs)
    elif engine_type == "multi_rest":
        return MultiRestEngine(**kwargs)
    else:
        raise ValueError(f"Unknown engine type: {engine_type}")
