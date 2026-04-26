import pytest
from src.oas.memory.manager import MemoryManager


@pytest.fixture
async def memory_manager():
    # Use an in-memory SQLite database for testing
    sqlite_url = "sqlite+aiosqlite:///:memory:"
    manager = MemoryManager(db_url=sqlite_url)
    await manager.initialize_db()
    return manager


@pytest.mark.asyncio
async def test_add_interaction(memory_manager):
    await memory_manager.add_interaction(
        session_id="test_session", role="user", content="Hello, how are you?"
    )

    interactions = await memory_manager.get_interactions(session_id="test_session")
    assert len(interactions) == 1
    assert interactions[0].role == "user"
    assert interactions[0].content == "Hello, how are you?"


@pytest.mark.asyncio
async def test_add_fact(memory_manager):
    await memory_manager.add_fact(content="The user likes Python.", confidence=0.9)

    facts = await memory_manager.get_facts()
    assert len(facts) == 1
    assert facts[0].content == "The user likes Python."
    assert facts[0].confidence == 0.9


@pytest.mark.asyncio
async def test_add_lesson(memory_manager):
    await memory_manager.add_lesson(
        content="Always check for null values.", outcome="success"
    )

    lessons = await memory_manager.get_lessons()
    assert len(lessons) == 1
    assert lessons[0].content == "Always check for null values."
    assert lessons[0].outcome == "success"


@pytest.mark.asyncio
async def test_distill_memory(memory_manager):
    await memory_manager.add_interaction(
        session_id="test_session",
        role="user",
        content="I prefer using UV for Python projects.",
    )
    await memory_manager.add_interaction(
        session_id="test_session",
        role="assistant",
        content="Understood. I will use UV.",
    )

    # Run distillation
    await memory_manager.distill_memory(session_id="test_session")

    # Check if a fact was created (basic implementation might just check if it exists)
    facts = await memory_manager.get_facts()
    assert len(facts) > 0
    assert any("UV" in f.content for f in facts)


@pytest.mark.asyncio
async def test_empty_results(memory_manager):
    interactions = await memory_manager.get_interactions(session_id="non_existent")
    assert interactions == []

    facts = await memory_manager.get_facts()
    assert facts == []

    lessons = await memory_manager.get_lessons()
    assert lessons == []


@pytest.mark.asyncio
async def test_distill_no_interactions(memory_manager):
    # Should not raise error
    await memory_manager.distill_memory(session_id="empty_session")
    facts = await memory_manager.get_facts()
    assert facts == []
