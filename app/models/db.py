from sqlalchemy import Integer
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker, AsyncAttrs
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Использование асинхронного драйвера для SQLite
DATABASE_URL = "sqlite+aiosqlite:///./tasks.db"


class Base(AsyncAttrs, DeclarativeBase):
    __abstract__ = True  # Класс абстрактный, чтобы не создавать отдельную таблицу для него
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)


# Асинхронный движок
engine = create_async_engine(DATABASE_URL, echo=True)

# Асинхронная фабрика сессий
AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


async def get_async_session():
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    async with engine.begin() as conn:
        # await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
