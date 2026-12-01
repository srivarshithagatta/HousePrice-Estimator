import json
import os
import joblib
import pandas as pd
from .preprocessing import FEATURES

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODEL_DIR = os.path.join(BASE_DIR, 'price_app', 'models')
PIPELINE_PATH = os.path.join(MODEL_DIR, 'house_price_pipeline.pkl')
METADATA_PATH = os.path.join(MODEL_DIR, 'model_metadata.json')


def load_metadata():
    with open(METADATA_PATH, 'r', encoding='utf-8') as file:
        return json.load(file)


def predict_price(values):
    metadata = load_metadata()
    location = str(values.get('location', '')).strip().title()
    if location not in metadata['locations']:
        raise ValueError('This location is not present in the training dataset. Choose a supported location.')
    row = {feature: values.get(feature) for feature in FEATURES}
    row['location'] = location
    for key in ['bhk', 'area_sqft']:
        if row[key] is None or float(row[key]) <= 0:
            raise ValueError(f'{key} must be greater than zero.')
    for key in ['bathrooms', 'balconies', 'floor_number', 'total_floors', 'parking_spaces']:
        if row[key] == '':
            row[key] = None
        elif row[key] is not None:
            row[key] = float(row[key])
    row['bhk'] = float(row['bhk'])
    row['area_sqft'] = float(row['area_sqft'])
    frame = pd.DataFrame([row], columns=FEATURES)
    pipeline = joblib.load(PIPELINE_PATH)
    prediction = float(pipeline.predict(frame)[0])
    if prediction <= 0:
        raise ValueError('The model returned a non-positive estimate for these inputs.')
    return prediction


def format_inr(amount):
    value = int(round(amount))
    last_three = str(value)[-3:]
    remaining = str(value)[:-3]
    if remaining:
        parts = []
        while len(remaining) > 2:
            parts.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        if remaining:
            parts.insert(0, remaining)
        formatted = ','.join(parts + [last_three])
    else:
        formatted = last_three
    return f'₹{formatted}'
