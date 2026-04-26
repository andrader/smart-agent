from typing import List, Optional
from sqlmodel import SQLModel, select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from .models import Interaction, Fact, Lesson


class MemoryManager:
    def __init__(self, db_url: str = "sqlite+aiosqlite:///memory.db"):
        self.engine = create_async_engine(db_url, echo=False)
        self.async_session_maker = sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

    async def initialize_db(self):
        async with self.engine.begin() as conn:
            await conn.run_sync(SQLModel.metadata.create_all)

    async def add_interaction(
        self, session_id: str, role: str, content: str
    ) -> Interaction:
        async with self.async_session_maker() as session:
            interaction = Interaction(session_id=session_id, role=role, content=content)
            session.add(interaction)
            await session.commit()
            await session.refresh(interaction)
            return interaction

    async def get_interactions(
        self, session_id: Optional[str] = None
    ) -> List[Interaction]:
        async with self.async_session_maker() as session:
            statement = select(Interaction)
            if session_id:
                statement = statement.where(Interaction.session_id == session_id)
            result = await session.execute(statement)
            return result.scalars().all()

    async def add_fact(
        self,
        content: str,
        confidence: float = 1.0,
        source_interaction_id: Optional[int] = None,
    ) -> Fact:
        async with self.async_session_maker() as session:
            fact = Fact(
                content=content,
                confidence=confidence,
                source_interaction_id=source_interaction_id,
            )
            session.add(fact)
            await session.commit()
            await session.refresh(fact)
            return fact

    async def get_facts(self) -> List[Fact]:
        async with self.async_session_maker() as session:
            statement = select(Fact)
            result = await session.execute(statement)
            return result.scalars().all()

    async def add_lesson(self, content: str, outcome: str) -> Lesson:
        async with self.async_session_maker() as session:
            lesson = Lesson(content=content, outcome=outcome)
            session.add(lesson)
            await session.commit()
            await session.refresh(lesson)
            return lesson

    async def get_lessons(self) -> List[Lesson]:
        async with self.async_session_maker() as session:
            statement = select(Lesson)
            result = await session.execute(statement)
            return result.scalars().all()

    async def distill_memory(self, session_id: str):
        """
        Placeholder for memory distillation logic.
        Currently just creates a simple fact from the last user message as a demo.
        """
        interactions = await self.get_interactions(session_id=session_id)
        if not interactions:
            return

        # Simple logic: if user mentions "prefer", "like", or "use", distill it.
        for inter in interactions:
            if inter.role == "user":
                content = inter.content.lower()
                if any(word in content for word in ["prefer", "like", "use"]):
                    # Basic distillation: just create a fact
                    fact_content = f"User preference detected: {inter.content}"
                    await self.add_fact(
                        content=fact_content, source_interaction_id=inter.id
                    )
