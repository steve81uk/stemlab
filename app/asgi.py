from __future__ import annotations

from fastapi import FastAPI

from app.main import app as studio
from app.pipeline_api import router

app = FastAPI(title='StemLab', version='0.3.0')
app.include_router(router)
app.mount('/', studio)
