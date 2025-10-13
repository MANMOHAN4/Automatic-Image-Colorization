## Overview 
We have rebuilt the system on the same lines as the “Automatic Image Colorization” project and harrison8989’s Recolorizer implementation. The proposed method uses Support Vector Regression (SVR) to predict chrominance (U and V) channels from grayscale luminance data and employs a Markov Random Field (MRF) model to refine and smooth the color transitions. A custom dataset of ~100 landscape images is used for training and evaluation.

## Create a Clean Environment and Modern Requirements
First, let's create a new virtual environment and fix the requirements:

```bash
# Create a new virtual environment
python -m venv ai_recolor_env

# Activate it (Windows)
ai_recolor_env\Scripts\activate

# Upgrade pip to latest
python -m pip install --upgrade pip
```

Install the requirements:

```bash
pip install -r requirements.txt
```

## Download Dataset:

```bash
# Automatically scrape landscape images from Flickr
python flickr_scrape.py
```

## Segment Images :
```bash
# Generate superpixel segmentation for all images
python segment_images.py
```

## Train the SVR Models :
```bash
# Train SVR models for U and V color channels
python train_svr.py
```

## To perform colorization of an image :

```bash
# Colorize a grayscale image
python test_svr.py data/grayscale/example.jpg -s out/result.png
```
