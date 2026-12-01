import re
import numpy as np
import pandas as pd

NUMERIC_FEATURES = [
    'bhk', 'area_sqft', 'bathrooms', 'balconies', 'floor_number',
    'total_floors', 'parking_spaces'
]
CATEGORICAL_FEATURES = [
    'location', 'status', 'transaction', 'furnishing', 'facing',
    'overlooking', 'ownership'
]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def parse_price(value):
    if pd.isna(value):
        return np.nan
    text = str(value).strip().lower().replace(',', '').replace('₹', '').replace('inr', '').strip()
    if not text or 'call for price' in text or text in {'nan', 'none', '-'}:
        return np.nan
    match = re.search(r'([-+]?[0-9]*\.?[0-9]+)\s*(cr|crore|crores|lac|lakh|lakhs)?', text)
    if not match:
        return np.nan
    amount = float(match.group(1))
    unit = match.group(2)
    if unit in {'cr', 'crore', 'crores'}:
        amount *= 10000000
    elif unit in {'lac', 'lakh', 'lakhs'}:
        amount *= 100000
    return amount if amount > 0 else np.nan


def parse_area(value):
    if pd.isna(value):
        return np.nan
    text = str(value).lower().replace(',', '').strip()
    match = re.search(r'([0-9]+(?:\.[0-9]+)?)', text)
    if not match:
        return np.nan
    amount = float(match.group(1))
    if any(unit in text for unit in ['sq yd', 'sq. yd', 'sq yard', 'sq yards', 'square yard']):
        amount *= 9
    elif any(unit in text for unit in ['sq m', 'sq. m', 'sqm', 'square meter', 'square metre']):
        amount *= 10.7639
    return amount if amount > 0 else np.nan


def parse_bhk(title):
    if pd.isna(title):
        return np.nan
    match = re.search(r'\b(\d+(?:\.\d+)?)\s*(?:bhk|bedroom)', str(title).lower())
    if match:
        return float(match.group(1))
    return np.nan


def parse_floor(value):
    if pd.isna(value):
        return np.nan, np.nan
    text = str(value).lower().strip()
    match = re.search(r'(ground|lower ground|upper ground|basement|stilt|\d+)\s*(?:st|nd|rd|th)?\s+out\s+of\s+(\d+)', text)
    if match:
        floor_text, total = match.groups()
        floor = {'ground': 0, 'lower ground': 0, 'upper ground': 1, 'basement': -1, 'stilt': 0}.get(floor_text)
        if floor is None:
            floor = float(floor_text)
        return floor, float(total)
    match = re.search(r'(ground|lower ground|upper ground|basement|stilt|\d+)', text)
    if match:
        floor_text = match.group(1)
        floor = {'ground': 0, 'lower ground': 0, 'upper ground': 1, 'basement': -1, 'stilt': 0}.get(floor_text)
        return (float(floor_text) if floor is None else floor), np.nan
    return np.nan, np.nan


def parse_count(value):
    if pd.isna(value):
        return np.nan
    match = re.search(r'\d+(?:\.\d+)?', str(value).replace(',', ''))
    return float(match.group()) if match else np.nan


def clean_category(value):
    if pd.isna(value):
        return np.nan
    text = re.sub(r'\s+', ' ', str(value)).strip()
    if not text or text.lower() in {'nan', 'none', 'not available', '-', 'na'}:
        return np.nan
    return text.title()


def prepare_dataset(csv_path):
    raw = pd.read_csv(csv_path, low_memory=False)
    df = pd.DataFrame(index=raw.index)
    df['price_inr'] = raw['Amount(in rupees)'].map(parse_price)
    df['bhk'] = raw['Title'].map(parse_bhk)
    carpet = raw['Carpet Area'].map(parse_area)
    super_area = raw['Super Area'].map(parse_area)
    df['area_sqft'] = carpet.fillna(super_area)
    df['location'] = raw['location'].map(clean_category)
    df['status'] = raw['Status'].map(clean_category)
    df['transaction'] = raw['Transaction'].map(clean_category)
    df['furnishing'] = raw['Furnishing'].map(clean_category)
    df['facing'] = raw['facing'].map(clean_category)
    df['overlooking'] = raw['overlooking'].map(clean_category)
    df['ownership'] = raw['Ownership'].map(clean_category)
    df['bathrooms'] = raw['Bathroom'].map(parse_count)
    df['balconies'] = raw['Balcony'].map(parse_count)
    floor_values = raw['Floor'].map(parse_floor)
    df['floor_number'] = floor_values.map(lambda item: item[0])
    df['total_floors'] = floor_values.map(lambda item: item[1])
    df['parking_spaces'] = raw['Car Parking'].map(parse_count)
    df = df.replace([np.inf, -np.inf], np.nan)
    df = df[df['price_inr'].notna()]
    df = df[df['location'].notna()]
    df = df[df['bhk'].between(1, 20)]
    df = df[df['area_sqft'].between(100, 20000)]
    df = df[df['price_inr'].between(100000, 1000000000)]
    df = df[df['bathrooms'].isna() | df['bathrooms'].between(1, 30)]
    df = df[df['balconies'].isna() | df['balconies'].between(0, 20)]
    df = df[df['parking_spaces'].isna() | df['parking_spaces'].between(0, 30)]
    price_per_sqft = df['price_inr'] / df['area_sqft']
    low_ppsf, high_ppsf = price_per_sqft.quantile([0.01, 0.99])
    low_price, high_price = df['price_inr'].quantile([0.01, 0.99])
    df = df[price_per_sqft.between(low_ppsf, high_ppsf)]
    df = df[df['price_inr'].between(low_price, high_price)]
    df = df.drop_duplicates()
    return df.reset_index(drop=True)
