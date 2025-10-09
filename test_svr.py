#!/usr/bin/env python
import argparse
import os

import joblib
import numpy as np
import matplotlib.pyplot as plt

from sklearn.svm import SVR
from skimage import io
from skimage.io import imsave
from skimage.util import img_as_float, img_as_ubyte
from skimage.segmentation import slic, mark_boundaries
from skimage.color import gray2rgb

from constants import *
from segment_images import segment_image
from util import ensure_project_dirs

ensure_project_dirs()

# Color space transforms
RGB_FROM_YUV = np.array([
    [1.0, 0.0, 1.13983],
    [1.0, -0.39465, -0.58060],
    [1.0, 2.03211, 0.0]
]).T

YUV_FROM_RGB = np.array([
    [0.299, 0.587, 0.114],
    [-0.14713, -0.28886, 0.436],
    [0.615, -0.51499, -0.10001]
]).T

U_MAX = 0.436
V_MAX = 0.615

def clamp(val, low, high):
    return np.maximum(np.minimum(val, high), low)

def clampU(val):
    return clamp(val, -U_MAX, U_MAX)

def clampV(val):
    return clamp(val, -V_MAX, V_MAX)

def retrieveRGB(img_yuv):
    rgb = np.dot(img_yuv, RGB_FROM_YUV)
    return clamp(rgb, 0.0, 1.0)

def retrieveYUV(img_rgb):
    return np.dot(img_rgb, YUV_FROM_RGB)

def generate_adjacencies(segments, n_segments, img, subsquares):
    adjacency_list = [set() for _ in range(n_segments)]
    H, W = segments.shape
    for i in range(H):
        for j in range(W):
            value = segments[i, j]
            if i < H - 1:
                new_val = segments[i + 1, j]
                if value != new_val and np.linalg.norm(subsquares[value] - subsquares[new_val]) < THRESHOLD:
                    adjacency_list[value].add(new_val)
                    adjacency_list[new_val].add(value)
            if j < W - 1:
                new_val = segments[i, j + 1]
                if value != new_val and np.linalg.norm(subsquares[value] - subsquares[new_val]) < THRESHOLD:
                    adjacency_list[value].add(new_val)
                    adjacency_list[new_val].add(value)
    return adjacency_list

def apply_mrf(observed_u, observed_v, segments, n_segments, img, subsquares):
    hidden_u = np.copy(observed_u)
    hidden_v = np.copy(observed_v)
    adjacency_list = generate_adjacencies(segments, n_segments, img, subsquares)

    for _ in range(ICM_ITERATIONS):
        new_u = np.zeros(n_segments, dtype=float)
        new_v = np.zeros(n_segments, dtype=float)

        for k in range(n_segments):
            u_potential = float("inf")
            v_potential = float("inf")
            u_min = 0.0
            v_min = 0.0

            u_range = np.arange(-U_MAX, U_MAX, 0.001, dtype=float)
            for u in u_range:
                u_comp = (u - observed_u[k]) ** 2 / (2.0 * COVAR)
                for adj in adjacency_list[k]:
                    u_comp += WEIGHT_DIFF * ((u - hidden_u[adj]) ** 2)
                if u_comp < u_potential:
                    u_potential = u_comp
                    u_min = u
            new_u[k] = u_min

            v_range = np.arange(-V_MAX, V_MAX, 0.001, dtype=float)
            for v in v_range:
                v_comp = (v - observed_v[k]) ** 2 / (2.0 * COVAR)
                for adj in adjacency_list[k]:
                    v_comp += WEIGHT_DIFF * ((v - hidden_v[adj]) ** 2)
                if v_comp < v_potential:
                    v_potential = v_comp
                    v_min = v
            new_v[k] = v_min

        u_diff = np.linalg.norm(hidden_u - new_u)
        v_diff = np.linalg.norm(hidden_v - new_v)
        hidden_u = new_u
        hidden_v = new_v
        if u_diff < ITER_EPSILON and v_diff < ITER_EPSILON:
            break

    return hidden_u, hidden_v

def predict_image(u_svr, v_svr, path, verbose, output_file=None):
    img, segments = segment_image(path)
    if img.ndim == 2:
        img = gray2rgb(img)
    elif img.ndim == 3 and img.shape[2] == 4:
        img = img[:, :, :3]

    yuv = retrieveYUV(img)
    n_segments = int(segments.max()) + 1

    point_count = np.zeros(n_segments, dtype=float)
    centroids = np.zeros((n_segments, 2), dtype=float)
    H, W = segments.shape

    for i in range(H):
        for j in range(W):
            val = segments[i, j]
            point_count[val] += 1.0
            centroids[val, 0] += i
            centroids[val, 1] += j

    valid_idx = np.where(point_count > 0)[0]
    if len(valid_idx) == 0:
        raise RuntimeError(f"No valid segments found in {path}")

    centroids[valid_idx] /= point_count[valid_idx][:, None]

    subsquares = np.zeros((n_segments, SQUARE_SIZE * SQUARE_SIZE), dtype=float)
    for k in valid_idx:
        top = max(int(centroids[k, 0]), 0)
        if top + SQUARE_SIZE >= H:
            top = H - 1 - SQUARE_SIZE
        left = max(int(centroids[k, 1]), 0)
        if left + SQUARE_SIZE >= W:
            left = W - 1 - SQUARE_SIZE
        patch = yuv[top:top+SQUARE_SIZE, left:left+SQUARE_SIZE, 0]
        fft_flat = np.fft.fft2(patch).reshape(-1)
        subsquares[k, :] = np.real(fft_flat)

    predicted_u = np.zeros(n_segments, dtype=float)
    predicted_v = np.zeros(n_segments, dtype=float)
    u_pred = u_svr.predict(subsquares[valid_idx]) * 2.0
    v_pred = v_svr.predict(subsquares[valid_idx]) * 2.0
    predicted_u[valid_idx] = clampU(u_pred)
    predicted_v[valid_idx] = clampV(v_pred)

    predicted_u, predicted_v = apply_mrf(predicted_u, predicted_v, segments, n_segments, img, subsquares)

    yuv_colored = np.copy(yuv)
    for i in range(H):
        for j in range(W):
            seg = segments[i, j]
            yuv_colored[i, j, 1] = predicted_u[seg]
            yuv_colored[i, j, 2] = predicted_v[seg]

    rgb = retrieveRGB(yuv_colored)

    # Reporting
    error = 1000.0 * np.linalg.norm(rgb - img) / (H * W)
    if verbose:
        print(f"Norm error: {error:.4f}")

    # Save grayscale and predicted into structured folders
    base = os.path.splitext(os.path.basename(path))[0]
    gray_path = os.path.join("data", "grayscale", base + "_gray.png")
    pred_path = os.path.join("data", "predicted", base + "_pred.png")

    # Grayscale is the Y channel in [0,1]
    y_channel = np.clip(yuv[..., 0], 0.0, 1.0).astype(np.float32)
    imsave(gray_path, img_as_ubyte(y_channel))

    # Predicted RGB saved as uint8
    rgb_vis = np.clip(rgb, 0.0, 1.0).astype(np.float32)
    imsave(pred_path, img_as_ubyte(rgb_vis))

    # Optional user-specified save path
    if output_file:
        imsave(output_file, img_as_ubyte(rgb_vis))

    # Optional display (commented out to avoid GUI popups)
    # fig = plt.figure(frameon=False); ax = plt.Axes(fig, [0,0,1,1]); ax.set_axis_off(); fig.add_axes(ax); ax.imshow(rgb_vis); plt.show()

    return error

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Test the SVR on an image.')
    parser.add_argument('file', metavar='file_name',
                        help='Image to be tested. If -a or -c is selected, the script will instead test on the testing set.')
    parser.add_argument('-a', help='Specify training the different models', action='store_true')
    parser.add_argument('-c', help='Specify training the model over different variables for ICM.', action='store_true')
    parser.add_argument('-f', metavar='output_file', help='Output file for model', default='svr.model')
    parser.add_argument('-s', metavar='save_location', help='Location to save the file', default='out.png')
    args = parser.parse_args()

    if args.a:
        print('Batch mode - not implemented in this script.')
    else:
        u_svr = joblib.load('models/u_' + args.f)
        v_svr = joblib.load('models/v_' + args.f)
        predict_image(u_svr, v_svr, args.file, True, args.s)
