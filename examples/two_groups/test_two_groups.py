import unittest

import two_groups as tg

A = [5.1, 4.9, 6.2, 5.8, 6.0]
B = [4.1, 5.0, 4.4, 4.8, 3.9]


class BasicTests(unittest.TestCase):
    def test_mean(self):
        self.assertAlmostEqual(tg.mean([1, 2, 3, 4]), 2.5)

    def test_variance(self):
        self.assertAlmostEqual(tg.variance([2, 4, 4, 4, 5, 5, 7, 9]), 32 / 7)


class WelchTests(unittest.TestCase):
    def test_same_groups_give_zero(self):
        t, df = tg.welch(A, A)
        self.assertEqual(t, 0)
        self.assertAlmostEqual(df, 8)

    def test_sign_follows_the_order(self):
        self.assertGreater(tg.welch(A, B)[0], 0)
        self.assertAlmostEqual(tg.welch(A, B)[0], -tg.welch(B, A)[0])

    def test_degrees_of_freedom_are_in_range(self):
        df = tg.welch(A, B)[1]
        self.assertGreater(df, 4)
        self.assertLessEqual(df, 8)


class PValueTests(unittest.TestCase):
    def test_zero_t(self):
        self.assertAlmostEqual(tg.two_sided_p(0, 10), 1.0)

    def test_table_value(self):
        # t = 2.228 with 10 degrees of freedom is the 5% critical value
        self.assertAlmostEqual(tg.two_sided_p(2.228, 10), 0.05, places=4)

    def test_one_degree_of_freedom(self):
        # For df = 1 the t distribution is the Cauchy distribution
        self.assertAlmostEqual(tg.two_sided_p(1, 1), 0.5)

    def test_symmetric(self):
        self.assertAlmostEqual(tg.two_sided_p(1.7, 6), tg.two_sided_p(-1.7, 6))


class EffectSizeTests(unittest.TestCase):
    def test_one_standard_deviation(self):
        self.assertAlmostEqual(tg.cohens_d([2, 3, 4], [1, 2, 3]), 1.0)

    def test_words(self):
        self.assertEqual(tg.describe_effect(0.1), "very small")
        self.assertEqual(tg.describe_effect(0.3), "small")
        self.assertEqual(tg.describe_effect(-0.6), "medium")
        self.assertEqual(tg.describe_effect(1.2), "large")


class InputTests(unittest.TestCase):
    def test_reads_numbers(self):
        self.assertEqual(tg.read_numbers("1, 2.5,3"), [1.0, 2.5, 3.0])

    def test_one_value_is_refused(self):
        with self.assertRaises(ValueError):
            tg.read_numbers("1")


if __name__ == "__main__":
    unittest.main()
