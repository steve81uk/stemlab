from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app import projects
from app.blender_bridge import blender_command, build_job
from app.envelopes import compute_envelopes
from app.pipeline_api import _guard
from app.presets import load_styles

router = APIRouter(prefix='/api')


class JobIn(BaseModel):
    style_id: str | None = None
    fps: int = 24
    width: int = 1920
    height: int = 1080


@router.post('/projects/{pid}/blender/job')
def make_job(pid: str, body: JobIn) -> dict:
    def run():
        comp, lyrics = projects.load(pid, 'composition'), projects.load(pid, 'lyrics')
        if comp is None or lyrics is None:
            raise HTTPException(409, 'Build lyrics and composition first')
        stems = {n: projects.DATA_DIR / p for n, p in projects.find_stems(pid).items()}
        if not stems:
            raise FileNotFoundError('No stems found; separate the track first')
        style = next((s for s in load_styles() if s['id'] == body.style_id), None)
        uploads = sorted((projects.DATA_DIR / 'uploads').glob(f'{pid}.*'))
        job = build_job(comp, lyrics, compute_envelopes(stems, body.fps), style, body.fps,
                        (body.width, body.height), str(uploads[0]) if uploads else None)
        projects.save(pid, 'blender_job', job)
        job_path = projects.project_dir(pid) / 'blender_job.json'
        out = Path(job_path).with_name('marionette.blend')
        return {'saved': True, 'scenes': len(job['scenes']), 'frames': job['frames'],
                'command': blender_command(os.getenv('STEMLAB_BLENDER', 'blender'), job_path, save=out)}
    return _guard(run)
