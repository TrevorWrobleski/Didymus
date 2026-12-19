"""Numerical checks for the paired comparison and evaluation."""

import tempfile
import unittest

from pathlib import Path

import numpy as np

from didymus.core import (
    fit,
    price,
    posterior_mean,
    directional_mean,
    expected_value,
    break_even,
)

from didymus.scenario import (
    benchmark,
    pass_counts,
    GAPS,
    VOLUMES,
    WORLD,
    COMMON,
)

from scripts.swebench import (
    Pair,
    choose,
    score,
    conditional_distribution,
)

from examples.report import read_csv


class BenchmarkTests(unittest.TestCase):

    def test_constructed_sample(self):
        x = benchmark()

        self.assertEqual(int(x.sum()), 50)
        self.assertEqual(pass_counts(x), (38, 38))

    def test_prefixes(self):
        for sample in (0, 1, 2):
            previous = benchmark(sample, 1)

            for scale in (2, 4, 6):
                current = benchmark(sample, scale)

                self.assertTrue(np.all(current >= previous))
                self.assertEqual(int(current.sum()), 50 * scale)

                previous = current

    def test_worlds_normalized(self):
        for world in (WORLD, COMMON):
            np.testing.assert_allclose(
                world.sum(axis=(1, 2)),
                np.ones(len(world)),
            )

    def test_reproducible_samples(self):
        np.testing.assert_array_equal(
            benchmark(1, 4),
            benchmark(1, 4),
        )


class EstimationTests(unittest.TestCase):

    def test_posterior_normalized(self):
        result = posterior_mean(benchmark())

        np.testing.assert_allclose(
            result.sum(axis=(1, 2)),
            np.ones(4),
        )

    def test_brief_break_even(self):
        model = fit(benchmark()[0], GAPS[0])

        crossing, direction = break_even(model, 0.25)

        self.assertAlmostEqual(crossing, 1.80)
        self.assertEqual(direction, "below")

    def test_brief_mean(self):
        model = fit(benchmark()[0], GAPS[0])

        result = price(model, 6, 0.25)

        self.assertAlmostEqual(result.mean, -1.40)
        self.assertAlmostEqual(model.dm, 5 / 15)

    def test_symmetric_prior_sensitivity(self):
        model = fit(
            benchmark()[0],
            GAPS[0],
            mass=4.5,
        )

        crossing, _ = break_even(model)

        self.assertAlmostEqual(crossing, 2.22)

    def test_expected_savings(self):
        values = expected_value(
            posterior_mean(benchmark()),
            GAPS,
        )

        np.testing.assert_allclose(
            values,
            [
                -1.4,
                0.1 + 0.25 * 5 / 17,
                0.2 - 5.75 * 2 / 12,
                0.26,
            ],
        )

        self.assertAlmostEqual(
            float(VOLUMES @ GAPS),
            120.82,
        )

        self.assertAlmostEqual(
            float(VOLUMES @ values),
            -195.92509803921567,
        )

    def test_arm_reversal(self):
        table = benchmark()[2]

        a = expected_value(
            posterior_mean(table),
            GAPS[2],
        )

        b = expected_value(
            posterior_mean(table.T),
            -GAPS[2],
        )

        self.assertAlmostEqual(float(a), -float(b))

    def test_zero_failure_costs(self):
        model = fit(benchmark()[0], 0.60)
        result = price(model, 0, 0)

        self.assertAlmostEqual(result.mean, 0.60)
        self.assertAlmostEqual(result.probability, 1.0)
        self.assertAlmostEqual(result.evpi, 0)
        self.assertEqual(result.action, "Switch to B")

    def test_exact_tie(self):
        model = fit(benchmark()[0], 0.0)
        result = price(model, 0, 0)

        self.assertEqual(result.action, "Tie")
        self.assertEqual(result.loss_a, 0)
        self.assertEqual(result.loss_b, 0)

    def test_opportunity_loss_identity(self):
        for t, gap in zip(benchmark(), GAPS):
            result = price(fit(t, gap))

            self.assertAlmostEqual(
                result.loss_a - result.loss_b,
                result.mean,
            )

            self.assertGreaterEqual(result.evpi, 0)

    def test_probability_and_interval_bounds(self):
        result = price(fit(benchmark()[0], 0.60))

        self.assertTrue(0 <= result.probability <= 1)
        self.assertLessEqual(result.low, result.high)

        self.assertGreaterEqual(result.low, 0.60 - 6)
        self.assertLessEqual(result.high, 0.60 + 6)

    def test_agreements_are_informative(self):
        mostly_agree = np.array([
            [10, 0],
            [0, 10],
        ])

        mostly_disagree = np.array([
            [0, 10],
            [10, 0],
        ])

        a = fit(mostly_agree, 0)
        b = fit(mostly_disagree, 0)

        self.assertAlmostEqual(a.dm, b.dm)

        self.assertLess(
            a.draws[:, 0].var(),
            b.draws[:, 0].var(),
        )

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            fit(np.zeros((3, 3)), 1)

        with self.assertRaises(ValueError):
            fit([[1, -1], [0, 1]], 1)

        with self.assertRaises(ValueError):
            fit([[1, 0], [0, 1]], np.nan)

        with self.assertRaises(ValueError):
            fit([[1, 0], [0, 1]], 1, mass=0)

        with self.assertRaises(ValueError):
            price(fit(benchmark()[0], 1), -1, 0)


class PoolingTests(unittest.TestCase):

    def test_pooled_tables_normalized(self):
        p = directional_mean(benchmark())

        self.assertTrue(np.all(p >= 0))

        np.testing.assert_allclose(
            p.sum(axis=(1, 2)),
            np.ones(4),
        )

    def test_one_group_needs_no_pooling(self):
        t = benchmark()[0:1]

        np.testing.assert_allclose(
            directional_mean(t),
            posterior_mean(t),
        )

    def test_pooling_preserves_pair_masses(self):
        t = benchmark()

        a = directional_mean(t)
        b = posterior_mean(t)

        np.testing.assert_allclose(
            a + a.transpose(0, 2, 1),
            b + b.transpose(0, 2, 1),
        )

    def test_pooling_is_symmetric(self):
        t = benchmark()

        np.testing.assert_allclose(
            directional_mean(t.transpose(0, 2, 1)),
            directional_mean(t).transpose(0, 2, 1),
        )


class PublicComparisonTests(unittest.TestCase):

    def test_exact_null_distribution(self):
        result = conditional_distribution([2, 2], 2)

        self.assertAlmostEqual(sum(result.values()), 1)
        self.assertAlmostEqual(result[0], 4 / 6)
        self.assertAlmostEqual(result[2], 2 / 6)

    def test_no_disagreements(self):
        result = conditional_distribution([0, 0], 0)

        self.assertEqual(result, {0: 1.0})

    def test_held_out_selection(self):
        training = [
            Pair("repo__name-1", 0, 0, 1.0, 0.2),
            Pair("repo__name-2", 1, 1, 0.8, 0.1),
        ]

        prediction = choose(
            training,
            "repo__name",
            prices=(5,),
        )

        self.assertEqual(prediction["winner"], 1)
        self.assertEqual(prediction["mean_5"], 1)

    def test_fixed_and_broken(self):
        rows = [
            Pair("r__a-1", 0, 1, 1.0, 0.1),
            Pair("r__a-2", 1, 0, 1.0, 0.1),
            Pair("r__a-3", 0, 0, 1.0, 0.1),
        ]

        result = score(rows, [0, 0, 1])

        self.assertEqual(result.fixed, 1)
        self.assertEqual(result.broken, 1)
        self.assertEqual(result.resolved, 2)
        self.assertAlmostEqual(result.cost, 2.1)


class CSVTests(unittest.TestCase):

    def test_duplicate_tasks_rejected(self):
        contents = (
            "task_id,routine,a,b,cost_a,cost_b\n"
            "a,Brief,pass,miss,1,0.2\n"
            "a,Brief,pass,pass,1,0.2\n"
        )

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.csv"
            path.write_text(contents, encoding="utf-8")

            with self.assertRaises(ValueError):
                read_csv(path)

    def test_semantic_pairing(self):
        contents = (
            "task_id,routine,a,b,cost_a,cost_b\n"
            "a,Brief,pass,miss,1,0.2\n"
            "b,Brief,miss,pass,1,0.2\n"
        )

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.csv"
            path.write_text(contents, encoding="utf-8")

            groups = read_csv(path, binary=True)

        self.assertEqual(len(groups), 1)

        np.testing.assert_array_equal(
            groups[0][1],
            [[0, 1], [1, 0]],
        )


if __name__ == "__main__":
    unittest.main()
