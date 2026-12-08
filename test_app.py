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


if __name__ == '__main__':
    unittest.main()
