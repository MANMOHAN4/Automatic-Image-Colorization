import os
import errno

def mkdirp(dirname):
    """Create directory, including parent directories if needed."""
    try:
        os.makedirs(dirname, exist_ok=True)
    except OSError as exc:
        if exc.errno == errno.EACCES:
            raise OSError(f"Permission denied creating directory: {dirname}")
        elif exc.errno != errno.EEXIST:
            raise

def ensure_project_dirs():
    """Create all necessary project directories."""
    directories = [
        "data",
        "data/original", 
        "data/grayscale",
        "data/predicted",
        "models"
    ]
    
    for directory in directories:
        try:
            os.makedirs(directory, exist_ok=True)
        except Exception as e:
            print(f"Warning: Could not create directory {directory}: {e}")
    
    print("Project directories initialized.")
