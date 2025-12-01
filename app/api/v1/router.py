"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1.endpoints import auth, brands, stores, users, courses

api_router = APIRouter()

# Include endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(brands.router, prefix="/brands", tags=["Brands"])
api_router.include_router(stores.router, prefix="/stores", tags=["Stores"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(courses.router, prefix="/courses", tags=["Courses"])
