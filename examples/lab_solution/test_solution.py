import unittest

import solution


class ReadQuantityTests(unittest.TestCase):
    def test_millilitres(self):
        self.assertAlmostEqual(solution.read_quantity("250 mL", solution.TO_LITRES), 0.25)

    def test_micromolar(self):
        self.assertAlmostEqual(solution.read_quantity("5 uM", solution.TO_MOLAR), 5e-6)

    def test_missing_unit(self):
        with self.assertRaises(ValueError):
            solution.read_quantity("250", solution.TO_LITRES)

    def test_unknown_unit(self):
        with self.assertRaises(ValueError):
            solution.read_quantity("250 cups", solution.TO_LITRES)

    def test_zero_and_negative(self):
        for text in ("0 mL", "-5 mL"):
            with self.assertRaises(ValueError):
                solution.read_quantity(text, solution.TO_LITRES)


class MassTests(unittest.TestCase):
    def test_one_molar_one_litre_is_the_molar_mass(self):
        for name, molar_mass in solution.MOLAR_MASS.items():
            self.assertAlmostEqual(solution.mass_to_weigh(name, 1, 1), molar_mass)

    def test_saline(self):
        self.assertAlmostEqual(solution.mass_to_weigh("NaCl", 0.15, 0.5), 4.383)

    def test_unknown_substance(self):
        with self.assertRaises(ValueError):
            solution.mass_to_weigh("unobtainium", 1, 1)


class DilutionTests(unittest.TestCase):
    def test_ten_times(self):
        self.assertAlmostEqual(solution.stock_volume(1, 0.1, 1), 0.1)

    def test_same_concentration(self):
        self.assertAlmostEqual(solution.stock_volume(2, 2, 0.5), 0.5)

    def test_stronger_target_is_refused(self):
        with self.assertRaises(ValueError):
            solution.stock_volume(1, 2, 1)


class DisplayTests(unittest.TestCase):
    def test_volumes(self):
        self.assertEqual(solution.show_volume(1.5), "1.500 L")
        self.assertEqual(solution.show_volume(0.025), "25.00 mL")
        self.assertEqual(solution.show_volume(5e-6), "5.00 uL")

    def test_masses(self):
        self.assertEqual(solution.show_mass(4.383), "4.383 g")
        self.assertEqual(solution.show_mass(0.0125), "12.50 mg")


if __name__ == "__main__":
    unittest.main()
