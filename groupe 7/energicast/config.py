
"""
Configuration centrale du projet EnergiCast.

Auteur : Kouchih Douae
Groupe : 7
Responsabilite : Data & Machine Learning
"""

from pathlib import Path


# ==================================================
# 1. Chemins du projet
# ==================================================

ROOT_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

MODELS_DIR = ROOT_DIR / "models"
DOCS_DIR = ROOT_DIR / "docs"

CLEAN_DATA_PATH = PROCESSED_DIR / "energicast_clean.csv"
FEATURES_DATA_PATH = PROCESSED_DIR / "energicast_features.csv"
EDA_SUMMARY_PATH = PROCESSED_DIR / "eda_summary.json"

MODEL_PATH = MODELS_DIR / "best_model.joblib"
METRICS_PATH = MODELS_DIR / "metrics.json"


# ==================================================
# 2. Informations sur le batiment
# ==================================================

BUILDING_ID = "Hog_office_Bill"
SITE_ID = "Hog"
BUILDING_TYPE = "Office"
BUILDING_SURFACE = 13375.5


# ==================================================
# 3. Colonnes principales
# ==================================================

TIMESTAMP_COLUMN = "timestamp"
TARGET_COLUMN = "electricity_kwh"
TEMPERATURE_COLUMN = "temperature"

FREQUENCY = "h"


# ==================================================
# 4. Feature Engineering
# ==================================================

LAGS = [1, 2, 3, 24, 48, 168]

ROLLING_WINDOWS = [3, 24, 168]

CALENDAR_FEATURES = [
    "hour",
    "day_of_week",
    "month",
    "is_weekend",
    "hour_sin",
    "hour_cos",
    "day_sin",
    "day_cos",
    "month_sin",
    "month_cos",
]

FEATURE_COLUMNS = (
    [TEMPERATURE_COLUMN]
    + CALENDAR_FEATURES
    + [f"lag_{lag}" for lag in LAGS]
    + [f"rolling_mean_{w}" for w in ROLLING_WINDOWS]
    + [f"rolling_std_{w}" for w in ROLLING_WINDOWS]
)


# ==================================================
# 5. Decoupage chronologique
# ==================================================

TRAIN_RATIO = 0.70
VALIDATION_RATIO = 0.15
TEST_RATIO = 0.15


# ==================================================
# 6. Parametres Machine Learning
# ==================================================

RANDOM_STATE = 42

FORECAST_HORIZON = 1
MAX_FORECAST_HORIZON = 24

MIN_HISTORY_HOURS = max(
    max(LAGS),
    max(ROLLING_WINDOWS)
)
