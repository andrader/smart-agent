import pytest
import asyncio
from src.oas.locks import FileLock

@pytest.mark.asyncio
async def test_file_lock_prevents_concurrent_access(tmp_path):
    test_file = tmp_path / "test.txt"
    lock1 = FileLock(test_file)
    lock2 = FileLock(test_file)

    async with lock1:
        # Try to acquire lock2 while lock1 is held
        with pytest.raises(asyncio.TimeoutError):
            await asyncio.wait_for(lock2.acquire(), timeout=0.1)

@pytest.mark.asyncio
async def test_file_lock_releases_correctly(tmp_path):
    test_file = tmp_path / "test.txt"
    lock = FileLock(test_file)

    async with lock:
        pass
    
    # Should be able to acquire again immediately
    async with lock:
        pass

@pytest.mark.asyncio
async def test_different_files_different_locks(tmp_path):
    file1 = tmp_path / "file1.txt"
    file2 = tmp_path / "file2.txt"
    
    lock1 = FileLock(file1)
    lock2 = FileLock(file2)

    async with lock1:
        # Should be able to acquire lock2 even if lock1 is held
        async with lock2:
            pass
