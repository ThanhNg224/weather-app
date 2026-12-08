from functools import lru_cache
from math import isfinite
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
import joblib
import pandas as pd
import numpy as np

app = Flask(__name__)
CORS(app)

@lru_cache(maxsize=1)
def get_model():
    # The bundled model is a repository artifact; never load uploaded model files.
    return joblib.load(Path(__file__).with_name('svm_model.joblib'))

def preprocess_input(*, pressure, max_temp, min_temp, wind, humidity):

    feature_columns = ['MinTemp', 'MaxTemp', 'Rainfall', 'Evaporation', 'Sunshine',
                       'WindGustSpeed', 'WindSpeed9am', 'WindSpeed3pm', 'Humidity9am',
                       'Humidity3pm', 'Pressure9am', 'Pressure3pm', 'Cloud9am', 'Cloud3pm',
                       'Temp9am', 'Temp3pm', 'RainToday_No', 'RainToday_Yes', 'WindGustDir_E',
                       'WindGustDir_ENE', 'WindGustDir_ESE', 'WindGustDir_N', 'WindGustDir_NE',
                       'WindGustDir_NNE', 'WindGustDir_NNW', 'WindGustDir_NW', 'WindGustDir_S',
                       'WindGustDir_SE', 'WindGustDir_SSE', 'WindGustDir_SSW', 'WindGustDir_SW',
                       'WindGustDir_W', 'WindGustDir_WNW', 'WindGustDir_WSW', 'WindDir9am_E',
                       'WindDir9am_ENE', 'WindDir9am_ESE', 'WindDir9am_N', 'WindDir9am_NE',
                       'WindDir9am_NNE', 'WindDir9am_NNW', 'WindDir9am_NW', 'WindDir9am_S',
                       'WindDir9am_SE', 'WindDir9am_SSE', 'WindDir9am_SSW', 'WindDir9am_SW',
                       'WindDir9am_W', 'WindDir9am_WNW', 'WindDir9am_WSW', 'WindDir3pm_E',
                       'WindDir3pm_ENE', 'WindDir3pm_ESE', 'WindDir3pm_N', 'WindDir3pm_NE',
                       'WindDir3pm_NNE', 'WindDir3pm_NNW', 'WindDir3pm_NW', 'WindDir3pm_S',
                       'WindDir3pm_SE', 'WindDir3pm_SSE', 'WindDir3pm_SSW', 'WindDir3pm_SW',
                       'WindDir3pm_W', 'WindDir3pm_WNW', 'WindDir3pm_WSW']
    df = pd.DataFrame(columns=feature_columns)
    df.loc[0] = np.zeros(len(feature_columns))  # Initialize with zeros

    # hardcoded values
    df.loc[0, 'MinTemp'] = 19.5
    df.loc[0, 'MaxTemp'] = 22.4
    df.loc[0, 'Rainfall'] = 0
    df.loc[0, 'Evaporation'] = 6.2
    df.loc[0, 'Sunshine'] = 13.1
    df.loc[0, 'WindGustDir_W'] = 1
    df.loc[0, 'WindGustSpeed'] = 41
    df.loc[0, 'WindDir9am_S'] = 0
    df.loc[0, 'WindDir3pm_SSW'] = 1
    df.loc[0, 'WindSpeed9am'] = 17
    df.loc[0, 'WindSpeed3pm'] = 20
    df.loc[0, 'Humidity9am'] = 60
    df.loc[0, 'Humidity3pm'] = 70
    df.loc[0, 'Pressure9am'] = 1017.6
    df.loc[0, 'Pressure3pm'] = 1017.4
    df.loc[0, 'Cloud9am'] = 8
    df.loc[0, 'Cloud3pm'] = 5
    df.loc[0, 'Temp9am'] = 20.7
    df.loc[0, 'Temp3pm'] = 26.9
    df.loc[0, 'RainToday_No'] = 1
    df.loc[0, 'RainToday_Yes'] = 0

    # live data
    df.loc[0, 'Pressure9am'] = pressure
    df.loc[0, 'Pressure3pm'] = pressure
    df.loc[0, 'MaxTemp'] = max_temp
    df.loc[0, 'MinTemp'] = min_temp
    df.loc[0, 'Humidity9am'] = humidity
    df.loc[0, 'Humidity3pm'] = humidity
    # Browser input is m/s; the training feature schema uses km/h.
    df.loc[0, 'WindSpeed9am'] = wind * 3.6
    df.loc[0, 'WindSpeed3pm'] = wind * 3.6


    return df.values

MEASUREMENTS = (
    ('pressure', 'Atmospheric pressure', 'hPa', '1013.2'),
    ('max_temp', 'Maximum temperature', '°C', '28'),
    ('min_temp', 'Minimum temperature', '°C', '20'),
    ('wind', 'Wind speed', 'm/s', '4'),
    ('humidity', 'Relative humidity', '%', '65'),
)


def parse_input(data):
    if not isinstance(data, dict):
        raise ValueError('Expected a JSON weather object')
    fields = {}
    for name, _, _, _ in MEASUREMENTS:
        value = data.get(name)
        try:
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not isfinite(value):
                raise ValueError
        except (ValueError, OverflowError):
            raise ValueError(f'{name} must be a finite number') from None
        fields[name] = value
    if (
        fields['pressure'] <= 0
        or fields['wind'] < 0
        or not 0 <= fields['humidity'] <= 100
        or fields['min_temp'] > fields['max_temp']
    ):
        raise ValueError('Weather measurements are outside the expected ranges')
    return fields


@app.post('/predict')
def predict():
    try:
        fields = parse_input(request.get_json(silent=True))
    except ValueError as exc:
        return jsonify({'error': str(exc)}), 400

    try:
        return jsonify({'prediction': classify_rain(fields)})
    except Exception:
        app.logger.exception('Rain prediction failed')
        return jsonify({'error': 'Prediction unavailable'}), 503


def classify_rain(fields):
    features = preprocess_input(**fields)
    prediction = get_model().predict(features)[0]
    return 'Yes' if prediction == 1 else 'No'


@app.route('/', methods=['GET', 'POST'])
def predictor_page():
    values = request.form if request.method == 'POST' else {}
    error = prediction = None
    status = 200

    if request.method == 'POST':
        numeric_values = {}
        for name, _, _, _ in MEASUREMENTS:
            try:
                numeric_values[name] = float(values.get(name, ''))
            except (ValueError, OverflowError):
                numeric_values[name] = None
        try:
            fields = parse_input(numeric_values)
        except ValueError as exc:
            error, status = str(exc), 400
        else:
            try:
                prediction = classify_rain(fields)
            except Exception:
                app.logger.exception('Local rain prediction failed')
                error, status = 'The local predictor is unavailable.', 503

    return render_template(
        'predictor.html',
        measurements=MEASUREMENTS,
        values=values,
        prediction=prediction,
        error=error,
    ), status


if __name__ == '__main__':
    app.run()
