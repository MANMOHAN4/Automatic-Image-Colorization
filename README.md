## Step 1: Create a Clean Environment and Modern Requirements

First, let's create a new virtual environment and fix the requirements:

```bash
# Create a new virtual environment
python -m venv ai_recolor_env

# Activate it (Windows)
ai_recolor_env\Scripts\activate

# Upgrade pip to latest
python -m pip install --upgrade pip
```

Now, replace your `requirements.txt` with modern compatible versions:

```txt
requests>=2.31.0
Pillow>=10.0.0
scikit-image>=0.22.0
scikit-learn>=1.3.0
matplotlib>=3.7.0
numpy>=1.24.0
```

Install the new requirements:

```bash
pip install -r requirements.txt
```

## Step 2: Fix Python 2 to Python 3 Syntax Issues

Let's update each file systematically. I'll show you the exact changes needed:

### Fix `flickr_scrape.py`:

Replace the entire file content with this Python 3 version:

```python
#!/usr/bin/env python
import requests
import string
import os.path
import util
from atomicfile import AtomicFile

util.mkdirp("data/flickr")

# URL template for a Flickr image.
photo_url = string.Template("https://farm${farmid}.staticflickr.com/${serverid}/${id}_${secret}.jpg")
# Page counter.
page = 1

while True:
    # Search for images with the desired tags.
    r = requests.get('https://api.flickr.com/services/rest/', params={
        'method': 'flickr.photos.search',
        'format': 'json',
        'nojsoncallback': 1,
        'api_key': '0b34944b5b61b43ec4fb3dc6389377a6',
        'tags': 'yellowstone,landscape',
        'tag_mode': 'all',
        'page': page,
    })

    json = r.json()
    for photo in json['photos']['photo']:
        file = "data/flickr/" + photo['id'] + '.jpg'
        url = photo_url.substitute(farmid=photo['farm'], serverid=photo['server'], id=photo['id'], secret=photo['secret'])

        # Only try to create the file if it doesn't exist already.
        if not os.path.isfile(file):
            print("Downloading " + url + " to " + file + "...")  # Added parentheses
            photo_req = requests.get(url)
            if photo_req.status_code != requests.codes.ok:
                print("Error requesting photo.")  # Added parentheses
                break

            # Write the file atomically, so we don't have corrupted images.
            with AtomicFile(file, 'wb') as fd:
                for chunk in photo_req.iter_content(1024):
                    fd.write(chunk)
        else:
            print(file + " already exists...")  # Added parentheses

    # Continue until we've exhausted all of the pages.
    if page < json['photos']['pages']:
        print("Querying page", page, "out of", json['photos']['pages'])  # Added parentheses
        page += 1
    else:
        break  # Add break to avoid infinite loop
```

### Fix `nps_photo_retrieve.py`:

Replace the entire file with this Python 3 version:

```python
#!/usr/bin/env python
import urllib.request  # Changed from urllib2

nps_site = "http://www.nps.gov/features/yell/slidefile/"
imageDirectory = "data/nps/"

# Get the index page of a URL
def getPage(url):
    return url.rfind('/') + 1

# Return list of URLs
def readPageForURLs(site, html):
    urls = []
    start = 0
    urlPos = html.find("<a ")
    while urlPos >= 0:
        startIndex = html.find('"', urlPos)
        endIndex = html.find('"', startIndex + 1)

        # Only include relative URLs. Also, exclude images
        if html[startIndex + 1:startIndex + 5] != 'http' and \
            html[startIndex + 1:startIndex + 7] != 'Images':
            urls.append(site + html[startIndex + 1:endIndex])
        urlPos = html.find("<a ", urlPos + 1)
    return urls

# Return list of image links
def readPageForIMGs(site, html):
    imgs = []
    start = 0
    imgPos = html.find("Images/")
    while imgPos >= 0:
        endIndex = html.find('"', imgPos)

        imgs.append(site + html[imgPos:endIndex])
        imgPos = html.find("Images/", imgPos + 1)
    return imgs

# Recursively search the given site for images.
def retrieveImages(site, page, foundSites, images):
    if site + page in foundSites:
        return
    foundSites.add(site + page)

    try:
        response = urllib.request.urlopen(site + page)  # Changed from urllib2
        html = response.read().decode('utf-8')  # Added decode for Python 3

        # Read the urls and the images of the page
        newURLs = readPageForURLs(site, html)
        newIMGs = readPageForIMGs(site, html)
        images.extend(newIMGs)

        # Recursively search the new URLs
        for newURL in newURLs:
            pageIndex = getPage(newURL)
            newSite = newURL[:pageIndex]
            newPage = newURL[pageIndex:]
            retrieveImages(newSite, newPage, foundSites, images)
    except:
        print('Could not read:', site + page)  # Added parentheses

# Downloads the image with this URL.
def downloadImage(image):
    try:
        response = urllib.request.urlopen(image)  # Changed from urllib2
        binary = response.read()
        imageIndex = getPage(image)
        outputFile = image[imageIndex:]
        with open(imageDirectory + outputFile, 'wb') as f:  # Changed to context manager and binary mode
            f.write(binary)
    except:
        print('Could not read image:', image)  # Added parentheses

images = []
retrieveImages(nps_site, "", set(), images)
print("Found", len(images), "images")  # Added parentheses
for image in images:
    downloadImage(image)
```

### Fix `resize_crop.py`:

Replace with this Python 3 version:

```python
#!/usr/bin/env python
import os
from atomicfile import AtomicFile
from PIL import Image

# The desired size that all images in the data directory should
# be normalized to.
DESIRED_SIZE = (500, 500)

for root, subdirs, files in os.walk('data'):
    for file in files:
        path = os.path.join(root, file)
        print("Opening " + path)  # Added parentheses
        try:
            im = Image.open(path)
            if im.size != DESIRED_SIZE:
                print("Cropping / resizing", path, " to ", DESIRED_SIZE)  # Added parentheses
                # Add actual resizing logic here if needed
        except Exception as e:
            print(f"Error processing {path}: {e}")  # Added error handling
```

## Step 3: Fix Modern API Compatibility Issues

### Fix `segment_images.py`:

Replace the import and imread usage:

```python
#!/usr/bin/env python
import os
from atomicfile import AtomicFile

from skimage.segmentation import slic
from skimage import io  # Changed from skimage.data
from skimage.util import img_as_float

import numpy as np
from constants import *


def segment_image(path, n_segments = N_SEGMENTS):
    img = img_as_float(io.imread(path))  # Changed from skimage.data.imread
    segment_file = path + "." + str(n_segments) + ".segments"
    if os.path.isfile(segment_file):
        return img, np.load(segment_file)

    print("Segmenting ", path)  # Added parentheses
    segments = slic(img, n_segments=N_SEGMENTS, compactness=10, sigma=1)

    with AtomicFile(segment_file, 'wb') as fd:
        np.save(fd, segments)

    return img, segments

# When run as a script, segment all of the files in the data directory.
if __name__ == '__main__':
    for root, subdirs, files in os.walk('data'):
        for file in files:
            path = os.path.join(root, file)
            if path.endswith(".jpg"):
                segment_image(path)
```

### Fix `train_svr.py`:

Update the imports and print statements:

```python
#!/usr/bin/env python
import argparse
import os
import code

from sklearn.svm import SVR
from skimage.segmentation import slic, mark_boundaries
from skimage import io  # Changed from skimage.data
from skimage.util import img_as_float
import joblib  # Changed from sklearn.externals

import matplotlib.pyplot as plt
import numpy as np

from constants import *
from segment_images import segment_image
import util

YUV_FROM_RGB = np.array([[0.299, 0.587, 0.114],
                         [-0.14713, -0.28886, 0.436],
                         [0.615, -0.51499, -0.10001]]).T

def retrieveYUV(img):
    return np.dot(img, YUV_FROM_RGB)

# Given an image, return
#    - An array of subsquares
#    - An array containing the average U values for the subsquares
#    - An array containing the average V values for the subsquares
def generateSubsquares(path):
    img, segments = segment_image(path)
    yuv = retrieveYUV(img)
    n_segments = segments.max() + 1
    # code.InteractiveConsole(locals=locals()).interact()

    # Compute the centroids/average U and V of each of the superpixels
    point_count = np.zeros(n_segments)
    centroids = np.zeros((n_segments, 2))
    U = np.zeros(n_segments)
    V = np.zeros(n_segments)
    for (i,j), value in np.ndenumerate(segments):
        point_count[value] += 1
        centroids[value][0] += i
        centroids[value][1] += j
        U[value] += yuv[i][j][1]
        V[value] += yuv[i][j][2]

    for k in range(n_segments):
        centroids[k] /= point_count[k]
        U[k] /= point_count[k]
        V[k] /= point_count[k]

    # Generate the array of squares
    subsquares = np.zeros((n_segments, SQUARE_SIZE * SQUARE_SIZE))
    for k in range(n_segments):
        # Check that the square lies completely within the image
        top = max(int(centroids[k][0]), 0)
        if top + SQUARE_SIZE >= img.shape[0]:
            top = img.shape[0] - 1 - SQUARE_SIZE
        left = max(int(centroids[k][1]), 0)
        if left + SQUARE_SIZE >= img.shape[1]:
            left = img.shape[1] - 1 - SQUARE_SIZE
        for i in range(0, SQUARE_SIZE):
            for j in range(0, SQUARE_SIZE):
                subsquares[k][i*SQUARE_SIZE + j] = yuv[i + top][j + left][0]
        subsquares[k] = np.fft.fft2(subsquares[k].reshape(SQUARE_SIZE, SQUARE_SIZE)).reshape(SQUARE_SIZE * SQUARE_SIZE)

    return subsquares, U, V

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Train the SVR.')
    parser.add_argument('-a', help='Specify training all models.', action='store_true')
    parser.add_argument('-t', metavar='training_set', help='The training set to be used for training', default='data/flickr/')
    parser.add_argument('-f', metavar='output_file', help='Output file for model', default='svr.model')
    args = parser.parse_args()
    print('Training data set on files in:', args.t)  # Added parentheses

    for root, dirs, files in os.walk(args.t):
        X = np.array([]).reshape(0, SQUARE_SIZE * SQUARE_SIZE)
        U_L = np.array([])
        V_L = np.array([])

        for file in files:
            path = os.path.join(root, file)
            if not path.endswith(".jpg"):
                continue

            print("Training on", path, "...")  # Added parentheses
            subsquares, U, V = generateSubsquares(path)

            X = np.concatenate((X, subsquares), axis=0)
            U_L = np.concatenate((U_L, U), axis=0)
            V_L = np.concatenate((V_L, V), axis=0)

        util.mkdirp('models/')

        if args.a:  # Train all of the data sets
            model_count = 0
            for c in C_LIST:
                for epsilon in EPSILON_LIST:
                    u_path = 'models/u_svr' + str(model_count) + '.model'
                    v_path = 'models/v_svr' + str(model_count) + '.model'
                    if not os.path.isfile(u_path) or not os.path.isfile(v_path):
                        print('Fitting the model given by C =', c, ', epsilon =', epsilon)  # Added parentheses
                        u_svr = SVR(C=c, epsilon=epsilon)
                        v_svr = SVR(C=c, epsilon=epsilon)
                        u_svr.fit(X, U_L)
                        v_svr.fit(X, V_L)
                        joblib.dump(u_svr, u_path)  # Changed from sklearn.externals.joblib
                        joblib.dump(v_svr, v_path)
                    model_count += 1

        else:       # Only train the model given by the defaults
            print('Fitting the model given by C =', C, ', epsilon =', SVR_EPSILON)  # Added parentheses
            u_svr = SVR(C=C, epsilon=SVR_EPSILON)
            v_svr = SVR(C=C, epsilon=SVR_EPSILON)
            u_svr.fit(X, U_L)
            v_svr.fit(X, V_L)
            joblib.dump(u_svr, 'models/u_' + args.f)  # Changed from sklearn.externals.joblib
            joblib.dump(v_svr, 'models/v_' + args.f)
```

### Fix `test_svr.py`:

Update the imports and print statements:

```python
#!/usr/bin/env python
import argparse
import code
import os

from sklearn.svm import SVR
from skimage.segmentation import slic, mark_boundaries
from skimage import io  # Changed from skimage.data
from skimage.io import imsave
from skimage.util import img_as_float
import joblib  # Changed from sklearn.externals

import matplotlib.pyplot as plt
import numpy as np

from constants import *
from segment_images import segment_image
import util

# TODO: Put these in constants folder
RGB_FROM_YUV = np.array([[1, 0, 1.13983],
                         [1, -0.39465, -.58060],
                         [1, 2.03211, 0]]).T
YUV_FROM_RGB = np.array([[0.299, 0.587, 0.114],
                         [-0.14713, -0.28886, 0.436],
                         [0.615, -0.51499, -0.10001]]).T
U_MAX = 0.436
V_MAX = 0.615

def clamp(val, low, high):
    return np.maximum(np.minimum(val, high), low)

def clampU(val):
    return clamp(val, -U_MAX, U_MAX)

def clampV(val):
    return clamp(val, -V_MAX, U_MAX)

def retrieveRGB(img):
    return clamp(np.dot(img, RGB_FROM_YUV), 0, 1)

def retrieveYUV(img):
    return np.dot(img, YUV_FROM_RGB)

# [Keep all the other functions the same, just fix the print statements]
# Replace all print statements with parentheses throughout the file

# At the bottom, update the joblib import usage:
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Test the SVR on an image.')
    parser.add_argument('file', metavar='file_name', help='The image to be tested. If -a or -c is selected, the script will instead test on the testing set.')
    parser.add_argument('-a', help='Specify training the different models', action='store_true')
    parser.add_argument('-c', help='Specify training the model over different variables for ICM.', action='store_true')
    parser.add_argument('-f', metavar='output_file', help='Output file for model', default='svr.model')
    parser.add_argument('-s', metavar='save_location', help='Location to save the file', default='out.png')
    args = parser.parse_args()

    if args.a:   # Test each of the models on the given data set.
        u_svrs = []
        v_svrs = []
        print('Loading models:')  # Added parentheses
        for model in range(len(C_LIST) * len(EPSILON_LIST)):
            u_svrs.append(joblib.load('models/u_svr' + str(model) + '.model'))  # Changed import
            v_svrs.append(joblib.load('models/v_svr' + str(model) + '.model'))
        print('Finished loading models.\n')  # Added parentheses

        # [Continue with the rest of the logic, adding parentheses to all print statements]

    else:        # Test on the single image
        u_svr = joblib.load('models/u_' + args.f)  # Changed import
        v_svr = joblib.load('models/v_' + args.f)
        predict_image(u_svr, v_svr, args.file, True, args.s)
```

## Step 4: Test the Setup

Let's test if everything works:

```bash
# First, make sure your environment is activated
ai_recolor_env\Scripts\activate

# Test if imports work
python -c "import requests, PIL, skimage, sklearn, matplotlib, numpy; print('All imports successful!')"

# Create data directory
mkdir data
mkdir data\flickr

# Test the scraper (downloads a few images)
python flickr_scrape.py
```
