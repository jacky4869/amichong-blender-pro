# SPDX-License-Identifier: GPL-3.0-or-later
"""Isolated desktop OpenCV loader. No package installation, window, video source or remote access."""
from pathlib import Path
import hashlib, json, sys

VERSION="5.1.0.95"
_cv=None
events=[]

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def fingerprint(root):
    """Return the exact content digest. Only a previously reviewed standalone folder is supported."""
    d=Path(root)
    if not d.is_absolute() or d.drive.startswith(('//',chr(92)*2)) or d.resolve()!=d or not d.is_dir():
        raise ValueError("Use a local absolute library path")
    entries={}
    for f in d.rglob('*'):
        if f.is_symlink() or f.resolve()!=f:raise ValueError("No links")
        if f.is_file():entries[f.relative_to(d).as_posix()]=digest(f)
    if 'cv2/__init__.py' not in entries:raise ValueError("Incomplete OpenCV library")
    return hashlib.sha256(json.dumps(entries,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def _guard(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto','urllib.Request',
                 'http.client.connect','subprocess.Popen','os.system'):
        events.append(event)
        raise PermissionError("Offline image analysis only")

def start(folder,*,reviewed_digest):
    """One isolated interpreter per batch. For a different local distribution audit its licenses first."""
    global _cv
    if _cv is not None or 'bpy' in sys.modules or 'cv2' in sys.modules or not sys.flags.isolated:
        raise RuntimeError("Use fresh python -IB outside Blender")
    if not sys.dont_write_bytecode:raise RuntimeError("Disable bytecode writes")
    sys.addaudithook(_guard)
    d=Path(folder)
    if not isinstance(reviewed_digest,str) or len(reviewed_digest)!=64:raise PermissionError('Reviewed SHA-256 required')
    if fingerprint(d)!=reviewed_digest:raise PermissionError("Unverified OpenCV")
    import numpy
    sys.path.insert(0,str(d))
    try:
        import cv2 as cv
    finally:
        sys.path.remove(str(d))
    if not Path(cv.__file__).resolve().is_relative_to(d) or cv.__version__!='5.1.0':
        raise RuntimeError("OpenCV version or location mismatch")
    info=cv.getBuildInformation()
    if 'Non-free algorithms:' not in info or not info.split('Non-free algorithms:')[1].strip().startswith('NO'):
        raise RuntimeError('Review non-free build separately')
    for name in ('undistort','inpaint','matchTemplate','solvePnP','calcOpticalFlowPyrLK','findHomography','ORB_create'):
        if not hasattr(cv,name):raise RuntimeError('Missing '+name)
    cv.ocl.setUseOpenCL(False)
    cv.setNumThreads(1)
    cv.setRNGSeed(170)
    if events:raise PermissionError('Blocked I/O')
    _cv=cv
    return cv

def library():
    if _cv is None:raise RuntimeError("Start a verified OpenCV worker first")
    return _cv

