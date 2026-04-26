import asyncio
from pathlib import Path
from typing import Dict


class FileLock:
    _locks: Dict[Path, asyncio.Lock] = {}
    _global_lock = asyncio.Lock()

    def __init__(self, file_path: Path | str):
        self.file_path = Path(file_path).resolve()

    async def _get_lock(self) -> asyncio.Lock:
        async with self._global_lock:
            if self.file_path not in self._locks:
                self._locks[self.file_path] = asyncio.Lock()
            return self._locks[self.file_path]

    async def acquire(self):
        lock = await self._get_lock()
        await lock.acquire()

    async def release(self):
        lock = await self._get_lock()
        lock.release()

    async def __aenter__(self):
        await self.acquire()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.release()
