import math
import unittest

import c14age


class RadiocarbonAgeTests(unittest.TestCase):
    def test_modern_sample_has_age_zero(self):
        self.assertAlmostEqual(c14age.radiocarbon_age(1.0), 0.0)

    def test_half_of_modern(self):
        expected = c14age.LIBBY_MEAN_LIFE * math.log(2)
        self.assertAlmostEqual(c14age.radiocarbon_age(0.5), expected)

    def test_lower_f14c_is_older(self):
        self.assertGreater(c14age.radiocarbon_age(0.2), c14age.radiocarbon_age(0.4))

    def test_zero_and_negative_are_refused(self):
        for value in (0, -0.1):
            with self.assertRaises(ValueError):
                c14age.radiocarbon_age(value)


class UncertaintyTests(unittest.TestCase):
    def test_one_percent_error(self):
        self.assertAlmostEqual(c14age.age_uncertainty(0.5, 0.005), 80.33, places=2)

    def test_negative_error_is_refused(self):
        with self.assertRaises(ValueError):
            c14age.age_uncertainty(0.5, -0.01)


class ContaminationTests(unittest.TestCase):
    def test_no_contamination_changes_nothing(self):
        self.assertEqual(c14age.remove_modern_carbon(0.5, 0.01, 0), (0.5, 0.01))

    def test_ten_percent(self):
        clean, error = c14age.remove_modern_carbon(0.55, 0.009, 10)
        self.assertAlmostEqual(clean, 0.5)
        self.assertAlmostEqual(error, 0.01)

    def test_impossible_percentages(self):
        for percent in (-1, 100, 150):
            with self.assertRaises(ValueError):
                c14age.remove_modern_carbon(0.5, 0.01, percent)


class DeltaTests(unittest.TestCase):
    def test_modern_in_1950_is_zero(self):
        self.assertAlmostEqual(c14age.delta_14c(1.0, 1950), 0.0)

    def test_later_measurement_is_lower(self):
        self.assertLess(c14age.delta_14c(1.0, 2020), 0)


class DescriptionTests(unittest.TestCase):
    def test_normal_age(self):
        self.assertEqual(c14age.describe_age(5568.4), "5568 years")

    def test_too_old(self):
        self.assertEqual(c14age.describe_age(60000), "> 50000 years")

    def test_post_bomb(self):
        self.assertEqual(c14age.describe_age(-200), "modern (after 1950)")


if __name__ == "__main__":
    unittest.main()
