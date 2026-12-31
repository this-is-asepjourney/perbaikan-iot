from fastapi import APIRouter

from perbaikan_iot.api.v1 import (
    aaron,
    activity_logs,
    auth,
    dashboard,
    devices,
    factories,
    maintenance,
    plan,
    repairs,
    reports,
    settings,
    tickets,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(factories.router)
api_router.include_router(devices.router)
api_router.include_router(repairs.router)
api_router.include_router(tickets.router)
api_router.include_router(maintenance.router)
api_router.include_router(plan.router)
api_router.include_router(aaron.router)
api_router.include_router(reports.router)
api_router.include_router(users.router)
api_router.include_router(activity_logs.router)
api_router.include_router(settings.router)
