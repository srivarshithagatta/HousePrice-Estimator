# Indian House Price Predictor

Django application and machine-learning training workflow for estimating advertised residential property listing prices in Indian Rupees (INR).

## Dataset

Source: [House Price (India) by Juhi Bhojani on Kaggle](https://www.kaggle.com/datasets/juhibhojani/house-price). The original Kaggle `house_prices.csv` file is included at `price_app/data/house_prices.csv`. The `Amount(in rupees)` field is the advertised total listing price, not a verified completed-sale price. Rows marked `Call for Price` cannot be used as supervised targets.

## Setup

```bash
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate
```

Install packages:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Train and evaluate the models:

```bash
python train_model.py
```

The script parses INR prices, area units, BHK and floor details; handles missing values inside the training pipeline; filters implausible price-per-square-foot and price extremes using dataset quantiles; trains only a Linear Regression model on the 80% training partition; and evaluates it on the held-out 20% test partition. The split uses `random_state=42`.

The final fitted preprocessing and prediction pipeline is saved to `price_app/models/house_price_pipeline.pkl`. Metrics and supported locations are saved to `price_app/models/model_metadata.json` and `model_metrics.json`.

Start Django:

```bash
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/.

## Prediction inputs

The model uses BHK, area in square feet, bathrooms, balconies, floor number, total floors, parking spaces, location, status, transaction type, furnishing, facing, overlooking and ownership. Optional fields are imputed using values learned from training data. Unsupported locations are rejected rather than silently guessed.

The supplied CSV does not contain reliable state, street, construction year, renovation year/status or waterfront fields. Those are intentionally not invented or used.

Predictions are returned as INR and displayed using Indian digit grouping, such as `₹1,23,45,678`.

## Limitations

This dataset represents advertised listings, not independently verified completed-sale prices. The model estimates listing prices and should not be described as a certified market valuation. Results depend on the dataset and cleaning rules. Re-train after changing the CSV or preprocessing logic.
