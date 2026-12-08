import unittest
from unittest.mock import patch

from app import app, preprocess_input


MEASUREMENTS = dict(pressure=1002, max_temp=27.5, min_temp=19.0, wind=3.5, humidity=60)


class WeatherTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_model_feature_positions_and_units(self):
        features = preprocess_input(**MEASUREMENTS)[0]
        self.assertEqual(len(features), 66)
        for index, expected in {0: 19, 1: 27.5, 6: 12.6, 7: 12.6, 8: 60, 9: 60, 10: 1002, 11: 1002}.items():
            self.assertAlmostEqual(features[index], expected)

    @patch('app.get_model')
    def test_predict_calls_model_with_feature_vector(self, model):
        model.return_value.predict.return_value = [1]
        response = self.client.post('/predict', json=MEASUREMENTS)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {'prediction': 'Yes'})
        model.return_value.predict.assert_called_once()

    @patch('app.get_model')
    def test_invalid_weather_is_rejected_before_model_load(self, model):
        for invalid in [None, [], {}, {**MEASUREMENTS, 'humidity': 101},
                        {**MEASUREMENTS, 'wind': True}, {**MEASUREMENTS, 'min_temp': 50},
                        {**MEASUREMENTS, 'pressure': 0}]:
            with self.subTest(invalid=invalid):
                self.assertEqual(self.client.post('/predict', json=invalid).status_code, 400)
        model.assert_not_called()

    @patch('app.get_model')
    def test_local_form_renders_without_loading_or_calling_the_model(self, model):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Local rain predictor', response.data)
        for name in MEASUREMENTS:
            self.assertIn(f'name="{name}"'.encode(), response.data)
        model.assert_not_called()

    @patch('app.get_model')
    def test_local_form_reports_prediction_and_preserves_input(self, model):
        model.return_value.predict.return_value = [0]
        response = self.client.post('/', data=MEASUREMENTS)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Model prediction: No rain', response.data)
        self.assertIn(b'value="27.5"', response.data)
        model.return_value.predict.assert_called_once()

    @patch('app.get_model')
    def test_local_form_escapes_invalid_input_and_skips_model(self, model):
        response = self.client.post('/', data={**MEASUREMENTS, 'humidity': '<invalid>'})
        self.assertEqual(response.status_code, 400)
        self.assertIn(b'humidity must be a finite number', response.data)
        self.assertIn(b'value="&lt;invalid&gt;"', response.data)
        model.assert_not_called()

    @patch('app.get_model', side_effect=RuntimeError('test-only diagnostic'))
    def test_model_unavailable_is_consistent_and_redacts_detail(self, model):
        with self.assertLogs(app.logger, level='ERROR'):
            form = self.client.post('/', data=MEASUREMENTS)
            api = self.client.post('/predict', json=MEASUREMENTS)
        self.assertEqual(form.status_code, 503)
        self.assertEqual(api.status_code, 503)
        self.assertIn(b'The local predictor is unavailable.', form.data)
        self.assertEqual(api.json, {'error': 'Prediction unavailable'})
        self.assertNotIn(b'test-only diagnostic', form.data + api.data)


if __name__ == '__main__':
    unittest.main()
