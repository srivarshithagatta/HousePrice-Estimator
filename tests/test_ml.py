import unittest
import math
from price_app.ml.preprocessing import parse_price, parse_area, parse_bhk, parse_floor, prepare_dataset
from price_app.ml.prediction import predict_price, format_inr, load_metadata

class ParsingTests(unittest.TestCase):
    def test_price_units(self):
        self.assertEqual(parse_price('42 Lac'), 4200000)
        self.assertEqual(parse_price('1.40 Cr'), 14000000)
        self.assertTrue(math.isnan(parse_price('Call for Price')))

    def test_area_units(self):
        self.assertEqual(parse_area('100 sq yd'), 900)
        self.assertAlmostEqual(parse_area('100 sq m'), 1076.39, places=2)

    def test_bhk(self):
        self.assertEqual(parse_bhk('3 BHK Ready to Move Flat'), 3)
        self.assertTrue(parse_bhk('Residential Apartment').__class__ is float)

    def test_floor(self):
        self.assertEqual(parse_floor('10 out of 11'), (10.0, 11.0))

    def test_inr_grouping(self):
        self.assertEqual(format_inr(12345678), '₹1,23,45,678')

    def test_pipeline_prediction(self):
        metadata = load_metadata()
        location = 'Hyderabad' if 'Hyderabad' in metadata['locations'] else metadata['locations'][0]
        result = predict_price({
            'location': location, 'bhk': 2, 'area_sqft': 1100,
            'bathrooms': 2, 'balconies': 1, 'floor_number': 3,
            'total_floors': 10, 'parking_spaces': 1,
            'status': 'Ready To Move', 'transaction': 'Resale',
            'furnishing': 'Semi-Furnished', 'facing': 'East',
            'overlooking': 'Garden/Park', 'ownership': 'Freehold'
        })
        self.assertGreater(result, 0)

    def test_unknown_location_rejected(self):
        with self.assertRaises(ValueError):
            predict_price({'location': 'Unknown City', 'bhk': 2, 'area_sqft': 1000})

if __name__ == '__main__':
    unittest.main()
