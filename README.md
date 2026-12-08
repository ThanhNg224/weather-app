# Weather App

Run the Flask predictor with Python 3.11:

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python app.py
```

The checked-in SVM artifact records scikit-learn 1.2.2; keep that version and NumPy 1.x
until it is retrained and validated. Load only the bundled, trusted artifact. Tests use
a fake predictor and do not deserialize the model or call the weather provider.

`POST /predict` expects pressure (hPa), maximum and minimum temperatures (°C),
wind speed (m/s), and relative humidity (percent), with keys
`pressure`, `max_temp`, `min_temp`, `wind`, and `humidity`.
