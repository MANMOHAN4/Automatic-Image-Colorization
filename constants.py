# Default constants for training the SVR
SVR_EPSILON = 0.08
N_SEGMENTS = 300
SQUARE_SIZE = 12
C = 0.25

# For evaluating different values of C and epsilon
C_LIST = [0.0625, 0.125, 0.25, 0.5]
EPSILON_LIST = [0.04, 0.06, 0.08, 0.10]

WEIGHT_DIFF_LIST = []
THRESHOLD_LIST = [15]

# Constants for running ICM on the MRF
ICM_ITERATIONS = 5
ITER_EPSILON = 0.01
COVAR = 0.25
WEIGHT_DIFF = 1.0
THRESHOLD = 15
