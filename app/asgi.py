from __future__ import annotations

from fastapi import FastAPI

from app.blender_api import router as blender_router
from app.main import app as studio
from app.pipeline_api import router

app = FastAPI(title='StemLab', version='0.4.0')
app.include_router(router)
app.include_router(blender_router)
app.mount('/', studio)
