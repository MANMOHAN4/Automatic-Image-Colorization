#!/usr/bin/env python
import os
from atomicfile import AtomicFile

from skimage.segmentation import slic
from skimage import io
from skimage.util import img_as_float
from skimage.color import gray2rgb

import numpy as np
from constants import *
from util import ensure_project_dirs

ensure_project_dirs()

def segment_image(path, n_segments=N_SEGMENTS):
    img = img_as_float(io.imread(path))
    # Normalize channels: grayscale -> RGB, RGBA -> RGB
    if img.ndim == 2:
        img = gray2rgb(img)
    elif img.ndim == 3 and img.shape[2] == 4:
        img = img[:, :, :3]

    segment_file = path + "." + str(n_segments) + ".segments"
    if os.path.isfile(segment_file):
        return img, np.load(segment_file, allow_pickle=False)

    print("Segmenting ", path)
    segments = slic(img, n_segments=N_SEGMENTS, compactness=10, sigma=1, channel_axis=-1)

    with AtomicFile(segment_file, 'wb') as fd:
        np.save(fd, segments)

    return img, segments

if __name__ == '__main__':
    for root, subdirs, files in os.walk('data/original'):
        for file in files:
            path = os.path.join(root, file)
            if path.lower().endswith(".jpg"):
                try:
                    segment_image(path)
                except Exception as e:
                    print(f"Error processing {path}: {e}")
