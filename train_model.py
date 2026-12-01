import json
import os
import time
import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from price_app.ml.preprocessing import (
    FEATURES,
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
    prepare_dataset
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, 'price_app', 'data', 'house_prices.csv')
MODEL_DIR = os.path.join(BASE_DIR, 'price_app', 'models')

os.makedirs(MODEL_DIR, exist_ok=True)

start = time.time()

print("Loading and preprocessing dataset...", flush=True)

data = prepare_dataset(DATA_PATH)

if len(data) < 100:
    raise ValueError("Not enough valid records after preprocessing.")

X = data[FEATURES].copy()
y = data['price_inr'].astype(float)

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42
)

numeric_pipeline = Pipeline([
    ('imputer', SimpleImputer(strategy='median')),
    ('scaler', StandardScaler())
])

categorical_pipeline = Pipeline([
    ('imputer', SimpleImputer(strategy='most_frequent')),
    ('encoder', OneHotEncoder(
        handle_unknown='ignore',
        min_frequency=5
    ))
])

preprocessor = ColumnTransformer([
    ('numeric', numeric_pipeline, NUMERIC_FEATURES),
    ('categorical', categorical_pipeline, CATEGORICAL_FEATURES)
])

model = Pipeline([
    ('preprocessor', preprocessor),
    ('regressor', LinearRegression())
])

print("Training Linear Regression...", flush=True)

model.fit(X_train, y_train)

raw_predictions = model.predict(X_test)

clipped_predictions = np.maximum(raw_predictions, 0)

baseline_predictions = np.full(
    len(y_test),
    y_train.mean()
)

r2 = r2_score(y_test, raw_predictions)
clipped_r2 = r2_score(y_test, clipped_predictions)

mae = mean_absolute_error(y_test, clipped_predictions)

rmse = np.sqrt(
    mean_squared_error(y_test, clipped_predictions)
)

baseline_r2 = r2_score(y_test, baseline_predictions)

metrics = {
    'selected_model': 'Linear Regression',
    'models_used': ['Linear Regression'],
    'records_after_cleaning': int(len(data)),
    'training_records': int(len(X_train)),
    'testing_records': int(len(X_test)),
    'split': '80% train / 20% test',
    'random_state': 42,
    'target': 'advertised total property price in Indian Rupees (INR)',
    'test_r2': float(clipped_r2),
    'test_r2_raw': float(r2),
    'test_r2_clipped': float(clipped_r2),
    'baseline_r2': float(baseline_r2),
    'test_mae_inr': float(mae),
    'test_rmse_inr': float(rmse),
    'negative_raw_predictions': int(np.sum(raw_predictions < 0)),
    'feature_columns': FEATURES,
    'training_seconds': round(time.time() - start, 2)
}

print("\n========== DATASET INFORMATION ==========")
print("Total cleaned records:", len(data))
print("Training records:", len(X_train))
print("Testing records:", len(X_test))
print("Input features:", len(FEATURES))

print("\nACTUAL TEST PRICE DISTRIBUTION")
print(
    y_test.describe(
        percentiles=[0.25, 0.50, 0.75, 0.90, 0.95, 0.99]
    )
)

print("\nPREDICTED PRICE DISTRIBUTION")
print(
    pd.Series(clipped_predictions).describe(
        percentiles=[0.25, 0.50, 0.75, 0.90, 0.95, 0.99]
    )
)

diagnostics = X_test.copy()

diagnostics['actual_price_inr'] = y_test.to_numpy()
diagnostics['predicted_price_inr'] = clipped_predictions
diagnostics['raw_prediction_inr'] = raw_predictions

diagnostics['absolute_error_inr'] = np.abs(
    y_test.to_numpy() - clipped_predictions
)

diagnostics['percentage_error'] = (
    diagnostics['absolute_error_inr'] /
    diagnostics['actual_price_inr']
) * 100

worst_predictions = diagnostics.sort_values(
    'absolute_error_inr',
    ascending=False
).head(20)

diagnostics_path = os.path.join(
    BASE_DIR,
    'worst_predictions.csv'
)

worst_predictions.to_csv(
    diagnostics_path,
    index=False
)

model_path = os.path.join(
    MODEL_DIR,
    'house_price_pipeline.pkl'
)

joblib.dump(model, model_path, compress=3)

locations = sorted(
    data['location'].dropna().unique().tolist()
)

metadata = {
    'metrics': metrics,
    'locations': locations,
    'features': FEATURES
}

metadata_path = os.path.join(
    MODEL_DIR,
    'model_metadata.json'
)

with open(metadata_path, 'w', encoding='utf-8') as file:
    json.dump(metadata, file, indent=2)

metrics_path = os.path.join(
    BASE_DIR,
    'model_metrics.json'
)

with open(metrics_path, 'w', encoding='utf-8') as file:
    json.dump(metrics, file, indent=2)

print("\nFINAL TEST RESULTS")
print(json.dumps(metrics, indent=2))

print("\n20 WORST PREDICTIONS")
print(worst_predictions.to_string(index=False))

print("\nSaved model:", model_path)
print("Saved metadata:", metadata_path)
print("Saved metrics:", metrics_path)
print("Saved diagnostics:", diagnostics_path)

print("\nTraining completed successfully.")
