#!/usr/bin/env python
import argparse
import os

import joblib
import numpy as np

from sklearn.svm import SVR
from skimage import io
from skimage.util import img_as_float

from constants import *
from segment_images import segment_image
from util import ensure_project_dirs

ensure_project_dirs()

YUV_FROM_RGB = np.array([
    [0.299, 0.587, 0.114],
    [-0.14713, -0.28886, 0.436],
    [0.615, -0.51499, -0.10001]
]).T

def retrieveYUV(img):
    return np.dot(img, YUV_FROM_RGB)

def generateSubsquares(path):
    img, segments = segment_image(path)
    yuv = retrieveYUV(img)
    n_segments = int(segments.max()) + 1

    point_count = np.zeros(n_segments, dtype=float)
    centroids = np.zeros((n_segments, 2), dtype=float)
    U = np.zeros(n_segments, dtype=float)
    V = np.zeros(n_segments, dtype=float)

    H, W = segments.shape
    for i in range(H):
        for j in range(W):
            value = segments[i, j]
            point_count[value] += 1.0
            centroids[value, 0] += i
            centroids[value, 1] += j
            U[value] += yuv[i, j, 1]
            V[value] += yuv[i, j, 2]

    valid = np.where(point_count > 0)[0]
    if len(valid) == 0:
        print(f"Warning: No valid segments found in {path}")
        return np.array([]).reshape(0, SQUARE_SIZE * SQUARE_SIZE), np.array([]), np.array([])

    centroids[valid] /= point_count[valid][:, None]
    U[valid] /= point_count[valid]
    V[valid] /= point_count[valid]

    subsquares = np.zeros((len(valid), SQUARE_SIZE * SQUARE_SIZE), dtype=float)
    H, W = segments.shape
    for idx, k in enumerate(valid):
        top = max(int(centroids[k, 0]), 0)
        if top + SQUARE_SIZE >= H:
            top = H - 1 - SQUARE_SIZE
        left = max(int(centroids[k, 1]), 0)
        if left + SQUARE_SIZE >= W:
            left = W - 1 - SQUARE_SIZE

        patch = yuv[top:top+SQUARE_SIZE, left:left+SQUARE_SIZE, 0]
        fft_flat = np.fft.fft2(patch).reshape(-1)
        subsquares[idx] = np.real(fft_flat)

    return subsquares, U[valid], V[valid]

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Train the SVR.')
    parser.add_argument('-a', help='Specify training all models.', action='store_true')
    parser.add_argument('-t', metavar='training_set', help='The training set to be used for training', default='data/original/')
    parser.add_argument('-f', metavar='output_file', help='Output file for model', default='svr.model')
    args = parser.parse_args()
    print('Training data set on files in:', args.t)

    X = np.array([]).reshape(0, SQUARE_SIZE * SQUARE_SIZE)
    U_L = np.array([])
    V_L = np.array([])

    for root, dirs, files in os.walk(args.t):
        for file in files:
            path = os.path.join(root, file)
            if not path.lower().endswith(".jpg"):
                continue

            print("Training on", path, "...")
            try:
                subsquares, U, V = generateSubsquares(path)
                if len(subsquares) > 0:
                    X = np.concatenate((X, subsquares), axis=0)
                    U_L = np.concatenate((U_L, U), axis=0)
                    V_L = np.concatenate((V_L, V), axis=0)
                else:
                    print(f"Skipping {path} - no valid segments")
            except Exception as e:
                print(f"Error processing {path}: {e}")

    if len(X) == 0:
        print("Error: No training data collected!")
        raise SystemExit(1)

    print(f"Training with {len(X)} feature vectors...")

    if args.a:
        model_count = 0
        for c in C_LIST:
            for epsilon in EPSILON_LIST:
                u_path = 'models/u_svr' + str(model_count) + '.model'
                v_path = 'models/v_svr' + str(model_count) + '.model'
                if not os.path.isfile(u_path) or not os.path.isfile(v_path):
                    print('Fitting the model given by C =', c, ', epsilon =', epsilon)
                    u_svr = SVR(C=c, epsilon=epsilon)
                    v_svr = SVR(C=c, epsilon=epsilon)
                    u_svr.fit(X, U_L)
                    v_svr.fit(X, V_L)
                    joblib.dump(u_svr, u_path)
                    joblib.dump(v_svr, v_path)
                model_count += 1
    else:
        print('Fitting the model given by C =', C, ', epsilon =', SVR_EPSILON)
        u_svr = SVR(C=C, epsilon=SVR_EPSILON)
        v_svr = SVR(C=C, epsilon=SVR_EPSILON)
        u_svr.fit(X, U_L)
        v_svr.fit(X, V_L)
        joblib.dump(u_svr, 'models/u_' + args.f)
        joblib.dump(v_svr, 'models/v_' + args.f)

    print("Training completed successfully!")
