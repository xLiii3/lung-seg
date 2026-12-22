from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
IMAGE_DIR = RAW_DIR / "CXR_png"
MASK_DIR = RAW_DIR / "masks"
SPLITS_PATH = DATA_DIR / "splits.csv"
ARTIFACT_DIR = ROOT / "artifacts"

for path in (DATA_DIR, RAW_DIR, ARTIFACT_DIR):
    path.mkdir(parents=True, exist_ok=True)

IMG_SIZE = 256
BASE_CH = 32
BATCH_SIZE = 8
EPOCHS = 30
LR = 1e-3
SEED = 42
THRESHOLD = 0.5

TRAIN_RATIO = 0.70
VAL_RATIO = 0.15
TEST_RATIO = 0.15
