import os, re, shutil, tempfile, threading
from pathlib import Path
from urllib.parse import urlparse
from starlette.background import BackgroundTask
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, HttpUrl, Field
import yt_dlp

API_KEY = os.environ.get("QUICKTOOLS_API_KEY", "")
if not API_KEY: raise RuntimeError("Set QUICKTOOLS_API_KEY before starting.")
ORIGINS = [x.strip() for x in os.environ.get("QUICKTOOLS_ALLOWED_ORIGINS","https://suminuj.github.io").split(",") if x.strip()]
HOSTS = {"youtube.com","www.youtube.com","m.youtube.com","youtu.be","youtube-nocookie.com","www.youtube-nocookie.com","instagram.com","www.instagram.com","instagr.am"}
MAX_BYTES = int(os.environ.get("QUICKTOOLS_MAX_BYTES",250*1024*1024))
slots = threading.BoundedSemaphore(2)
app = FastAPI(title="QuickTools Video & Audio API",version="0.1.0")
app.add_middleware(CORSMiddleware,allow_origins=ORIGINS,allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["Authorization","Content-Type"])

class Request(BaseModel):
    url: HttpUrl
    format: str = Field(pattern="^(mp4|mp3)$")
    quality: str = Field(default="best",pattern="^(best|720|480)$")

def validate_url(url):
    p=urlparse(url); host=(p.hostname or "").lower().rstrip(".")
    if p.scheme!="https" or p.username or p.password: raise HTTPException(400,"Only HTTPS URLs are accepted.")
    if not any(host==h or host.endswith("."+h) for h in HOSTS): raise HTTPException(400,"This source is not supported.")
    if p.port not in (None,443): raise HTTPException(400,"Non-standard ports are not accepted.")
    return url

def cleanup(path):
    shutil.rmtree(path,ignore_errors=True)
    slots.release()

def filename(title,ext):
    safe=re.sub(r"[^A-Za-z0-9._ -]+","",title).strip(" .-_")[:90] or "quicktools-media"
    return safe+"."+ext

@app.get("/health")
def health(): return {"status":"ok","service":"QuickTools Video & Audio API"}

@app.post("/api/download")
def download(req: Request, authorization: str = Header(default="")):
    if authorization!="Bearer "+API_KEY: raise HTTPException(401,"Invalid API key.")
    source=validate_url(str(req.url))
    if not slots.acquire(blocking=False): raise HTTPException(429,"Server busy. Try again soon.")
    work=tempfile.mkdtemp(prefix="qt-media-"); handed_off=False
    try:
        out=str(Path(work)/"%(title).80B.%(ext)s")
        if req.format=="mp3": fmt="bestaudio/best"; pp=[{"key":"FFmpegExtractAudio","preferredcodec":"mp3","preferredquality":"192"}]
        else:
            fmt=("bestvideo[height<=720]+bestaudio/best[height<=720]/best" if req.quality=="720" else "bestvideo[height<=480]+bestaudio/best[height<=480]/best" if req.quality=="480" else "bestvideo+bestaudio/best")
            pp=[]
        opts={"format":fmt,"outtmpl":out,"noplaylist":True,"max_filesize":MAX_BYTES,"merge_output_format":"mp4" if req.format=="mp4" else None,"postprocessors":pp,"quiet":True,"no_warnings":True,"restrictfilenames":True,"socket_timeout":20,"retries":2,"fragment_retries":2}
        opts={k:v for k,v in opts.items() if v is not None}
        try:
            with yt_dlp.YoutubeDL(opts) as ydl: info=ydl.extract_info(source,download=True)
            if not info: raise HTTPException(422,"No media information was returned.")
            files=[p for p in Path(work).iterdir() if p.is_file()]
            if not files: raise HTTPException(422,"No output file was created.")
            media=max(files,key=lambda p:p.stat().st_size)
            if media.stat().st_size>MAX_BYTES: raise HTTPException(413,"File exceeds the configured size limit.")
            name=filename(info.get("title") or "quicktools-media",req.format)
        except HTTPException: raise
        except Exception as exc: raise HTTPException(422,"Download failed. The source may be unavailable, private, login-required, or unsupported.") from exc
        handed_off=True
        return FileResponse(str(media),media_type="audio/mpeg" if req.format=="mp3" else "video/mp4",filename=name,background=BackgroundTask(cleanup,work))
    finally:
        if not handed_off: cleanup(work)
