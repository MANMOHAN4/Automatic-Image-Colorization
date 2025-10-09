import os
import errno

def mkdirp(dirname):
    try:
        os.mkdir(dirname)
    except OSError as exc:
        if exc.errno == errno.EEXIST and os.path.isdir(dirname):
            pass
        else:
            raise

def ensure_project_dirs():
    os.makedirs("data", exist_ok=True)
    os.makedirs("data/original", exist_ok=True)
    os.makedirs("data/grayscale", exist_ok=True)
    os.makedirs("data/predicted", exist_ok=True)
    os.makedirs("models", exist_ok=True)
