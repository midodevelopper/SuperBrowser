"""
Super Browser Sync Server

FastAPI + MongoDB sync server for synchronizing browser profiles
across multiple devices with end-to-end encryption.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings

# Import routes
from routes import auth, devices, health, sync


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Handles startup (MongoDB connection) and shutdown (cleanup).
    """
    # Startup: Connect to MongoDB
    from motor.motor_asyncio import AsyncIOMotorClient

    app.state.mongo = AsyncIOMotorClient(settings.MONGODB_URI)
    app.state.db = app.state.mongo[settings.DATABASE_NAME]

    # Create indexes
    await app.state.db.users.create_index("email", unique=True)
    await app.state.db.devices.create_index([("user_id", 1), ("device_id", 1)], unique=True)
    await app.state.db.sync_data.create_index([("user_id", 1), ("updated_at", -1)])

    yield

    # Shutdown: Close connection
    app.state.mongo.close()


app = FastAPI(
    title="Super Browser Sync Server",
    description="Sync server for Super Browser profiles",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(health.router, tags=["Health"])
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(devices.router, prefix="/devices", tags=["Devices"])
app.include_router(sync.router, prefix="/sync", tags=["Sync"])


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.PORT,
        reload=settings.DEBUG,
    )
