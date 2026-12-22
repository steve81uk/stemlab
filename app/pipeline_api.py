from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from app import projects, registry
from app.composition import storyboard_to_composition, validate_composition
from app.exports import to_srt, to_vtt
from app.lyrics import align_with_whisperx, build_lyrics
from app.presets import load_directors, load_styles
from app.song import build_song, validate_song
from app.storyboard import validate_lyrics, validate_storyboard

router = APIRouter(prefix='/api')


class LyricsIn(BaseModel):
    title: str = 'Untitled'
    language: str = 'en'
    duration: float = 0.0
    bpm: float = 0.0
    key: str = ''
    words: list[dict[str, Any]] = Field(min_length=1)
    overwrite: bool = False


class AlignIn(BaseModel):
    language: str = 'en'
    model: str = 'small'
    title: str = 'Untitled'
    overwrite: bool = False


class SongIn(BaseModel):
    fps: float = Field(default=30.0, gt=0, le=120)
    title: str | None = None


class CompositionIn(BaseModel):
    style_id: str | None = None
    width: int = 1920
    height: int = 1080
    fps: int = 30


def _guard(fn):
    try:
        return fn()
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except FileExistsError as exc:
        raise HTTPException(409, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc


@router.get('/registry')
def registry_summary() -> dict:
    return registry.summary(registry.load_registry())


@router.get('/registry/doctor')
def registry_doctor() -> list:
    return registry.doctor(registry.load_registry())


@router.get('/presets')
def presets() -> dict:
    return {'styles': load_styles(), 'directors': load_directors()}


@router.get('/projects/{pid}/brief')
def brief(pid: str) -> dict:
    return _guard(lambda: projects.brief(pid))


@router.post('/projects/{pid}/lyrics')
def put_lyrics(pid: str, body: LyricsIn) -> dict:
    def run():
        lyrics = build_lyrics(pid, body.title, body.words, body.language, body.duration, body.bpm, body.key)
        errors = validate_lyrics(lyrics)
        if errors:
            raise HTTPException(422, {'errors': errors})
        projects.save(pid, 'lyrics', lyrics, overwrite=body.overwrite)
        return lyrics
    return _guard(run)


@router.post('/projects/{pid}/lyrics/align')
def align_lyrics(pid: str, body: AlignIn) -> dict:
    def run():
        vocals = projects.find_stems(pid).get('vocals')
        if not vocals:
            raise FileNotFoundError('No vocals stem found; separate the track first')
        words = align_with_whisperx(projects.DATA_DIR / vocals, body.language, body.model)
        lyrics = build_lyrics(pid, body.title, words, body.language)
        projects.save(pid, 'lyrics', lyrics, overwrite=body.overwrite)
        return lyrics
    return _guard(run)


@router.get('/projects/{pid}/subtitles.{fmt}')
def subtitles(pid: str, fmt: str) -> Response:
    lyrics = _guard(lambda: projects.load(pid, 'lyrics'))
    if lyrics is None or fmt not in ('srt', 'vtt'):
        raise HTTPException(404, 'No lyrics or unsupported format')
    body = to_srt(lyrics) if fmt == 'srt' else to_vtt(lyrics)
    return Response(body, media_type='text/plain; charset=utf-8')


@router.put('/projects/{pid}/ideas')
def put_ideas(pid: str, body: dict[str, Any]) -> dict:
    missing = [k for k in ('theme', 'palette', 'rules', 'camera_language') if k not in body]
    if missing:
        raise HTTPException(422, {'errors': [f'Missing field: {k}' for k in missing]})
    _guard(lambda: projects.save(pid, 'ideas', body))
    return {'saved': True}


@router.put('/projects/{pid}/storyboard')
def put_storyboard(pid: str, body: dict[str, Any]) -> dict:
    lyrics = _guard(lambda: projects.load(pid, 'lyrics'))
    if lyrics is None:
        raise HTTPException(409, 'Create lyrics.json first')
    errors = validate_storyboard(body, lyrics)
    if errors:
        raise HTTPException(422, {'errors': errors})
    _guard(lambda: projects.save(pid, 'storyboard', body))
    return {'saved': True, 'scenes': len(body['scenes'])}


@router.post('/projects/{pid}/composition')
def build_composition(pid: str, body: CompositionIn) -> dict:
    def run():
        lyrics, board = projects.load(pid, 'lyrics'), projects.load(pid, 'storyboard')
        if lyrics is None or board is None:
            raise HTTPException(409, 'Lyrics and storyboard are required first')
        comp = storyboard_to_composition(board, lyrics, projects.find_stems(pid), body.style_id,
                                         body.width, body.height, body.fps)
        errors = validate_composition(comp)
        if errors:
            raise HTTPException(422, {'errors': errors})
        projects.save(pid, 'composition', comp)
        return comp
    return _guard(run)


@router.post('/projects/{pid}/song')
def build_song_json(pid: str, body: SongIn) -> dict:
    """Analyse the project's upload (and its stems) into song.json, the file every engine reads."""
    def run():
        uploads = sorted((projects.DATA_DIR / 'uploads').glob(f'{projects.project_dir(pid, create=True).name}.*'))
        if not uploads:
            raise FileNotFoundError('No uploaded track for this project')
        stems = projects.find_stems(pid)
        stem_dir = (projects.DATA_DIR / next(iter(stems.values()))).parent if stems else None
        song = build_song(uploads[0], stem_dir, projects.load(pid, 'lyrics'), body.fps, body.title)
        errors = validate_song(song)
        if errors:
            raise HTTPException(422, {'errors': errors})
        projects.save(pid, 'song', song)
        return song
    return _guard(run)


@router.get('/projects/{pid}/song.json')
def get_song_json(pid: str) -> dict:
    song = _guard(lambda: projects.load(pid, 'song'))
    if song is None:
        raise HTTPException(404, 'No song.json yet; POST /api/projects/{pid}/song first')
    return song
