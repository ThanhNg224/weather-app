# Weather App

A small weather dashboard and rain-classification experiment. The static browser UI displays a current forecast and upcoming days; a separate Flask endpoint turns weather measurements into a rain/no-rain prediction using a bundled support-vector model.

## What it does

- Search for a city or request browser geolocation to supply a forecast location.
- Display temperature, wind, humidity, and pressure in weather cards.
- Validate numeric inputs and map them into the model’s 66-feature schema before making a prediction.

The browser forecast uses an external weather provider and requires an authorized setup. The local instructions below verify the predictor independently, without provider credentials.

## Run the Flask predictor

Use **Python 3.11**.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python app.py
```

Open `http://127.0.0.1:5000` for a local prediction form. It accepts measurements you enter and does not contact the forecast provider. The legacy forecast page remains a separate static frontend.

### Prediction API

`POST /predict` accepts JSON with these fields:

| Field | Unit |
| --- | --- |
| `pressure` | hPa |
| `min_temp`, `max_temp` | °C |
| `wind` | m/s |
| `humidity` | % relative humidity |

Valid input returns `{"prediction":"Yes"}` or `{"prediction":"No"}`. Invalid measurements return HTTP 400; an unavailable predictor returns HTTP 503.

## Project map and limits

- [`index.html`](index.html) and [`script.js`](script.js): browser interface and forecast integration.
- [`app.py`](app.py) and the [local form](templates/predictor.html): validation, model feature mapping, and credential-free local prediction.
- [`requirements.txt`](requirements.txt): Python lock, including scikit-learn 1.2.2 and NumPy 1.x for the bundled model.
- [`test_app.py`](test_app.py): offline tests for feature mapping, request validation, and API responses using a fake predictor.

The checked-in model is an educational artifact. Load it only from a trusted checkout. The tests do not deserialize it, call a weather provider, or measure real-world forecast accuracy.
