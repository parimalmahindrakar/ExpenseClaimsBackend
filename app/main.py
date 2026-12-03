from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.category import model as _category_model  # noqa: F401  (register tables)
from app.category.route import router as category_router
from app.claim import model as _claim_model  # noqa: F401
from app.claim.route import router as claim_router
from app.core.database import Base, SessionLocal, engine
from app.core.seed import seed_all
from app.limit import model as _limit_model  # noqa: F401
from app.limit.route import router as limit_router
from app.user import model as _user_model  # noqa: F401
from app.user.route import router as user_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with SessionLocal() as db:
        await seed_all(db)
    yield
    await engine.dispose()


app = FastAPI(title="Employee Expense Claims", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(user_router)
app.include_router(category_router)
app.include_router(limit_router)
app.include_router(claim_router)
