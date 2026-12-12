"""Small tests without a network or a copy of the original survey."""

import csv
from decimal import Decimal as D
from fractions import Fraction as F
from unittest import TestCase
from xml.etree import ElementTree
from replicate import ROOT, available, check_snapshot
from src.bounds import decisions, person, project, tails, sign
from src.survey import check


def saved(name):
    with (ROOT / 'results' / f'{name}.csv').open(encoding='utf8', newline='') as stream:
        return list(csv.DictReader(stream))


class Method(TestCase):
    def test_vintage(self):
        with self.assertRaisesRegex(ValueError, 'Unexpected ECB vintage'):
            check(b'another edition')

    def test_overwrite(self):
        with self.assertRaises(FileExistsError):
            available(ROOT / 'results')

    def test_precision(self):
        self.assertEqual(tails(('30', '70'), 'digits', 1, 1, True, True), (D('69.5'), D('70.5')))
        self.assertEqual(
            tails(('30.0', '70'), 'digits', 1, 1, True, True), (D('69.95'), D('70.05'))
        )

    def test_split_bin(self):
        self.assertEqual(tails(('20', '30', '50'), 'exact', 2, 1, True, True), (50, 80))

    def test_identical_margins(self):
        x = ((D(70), D(60)),) * 2
        r = person(x, x, True)
        self.assertEqual(
            [r[k] for k in ('free_lo', 'free_hi', 'fixed_lo', 'fixed_hi')], [-30, 30, 0, 0]
        )

    def test_strict(self):
        self.assertEqual(sign(0, 1), 'nonnegative')
        a, b = (((D(k), D(100)),) * 2 for k in [30, 35])
        (r,) = decisions([person(a, b, True)], {'exact': 1}, {})
        self.assertEqual((r['free_gt0'], r['free_gt5'], r['fixed_gt5']), (1, 0, 0))

    def test_outer(self):
        self.assertEqual(project(F(50), F(100), 1, 1), (-25, 100))


class Exhibits(TestCase):
    def test_snapshot(self):
        check_snapshot()

    def test_inventory(self):
        self.assertEqual(
            [len(saved(x)) for x in ('coverage', 'transitions', 'summary', 'common', 'breakdowns')],
            [111, 17982, 648, 999, 139],
        )
        self.assertEqual([len(saved(f'table_{i:02}')) for i in range(1, 8)], [6, 4, 6, 5, 6, 3, 3])
        self.assertEqual(sum(int(x['exact']) for x in saved('coverage')), 4442)

    def test_results(self):
        self.assertEqual([int(x['mean_total']) for x in saved('table_02')], [103, 5, 3, 2])
        self.assertEqual(
            [int(x['narrower']) for x in saved('table_03')], [109, 108, 108, 109, 108, 108]
        )
        self.assertEqual(saved('table_04')[0]['delta0'], '17/540')
        self.assertEqual([int(x['rises']) for x in saved('table_05')], [16, 14, 29, 29, 8, 8])
        self.assertEqual([int(x['free_gt5']) for x in saved('table_06')], [2, 1, 1])
        self.assertEqual(
            [list(x.values())[1:] for x in saved('table_07')],
            [['0.61', '12.55', '17.66'], ['-0.30', '10.55', '15.56'], ['-1.83', '9.25', '15.13']],
        )

    def test_hero(self):
        group = [
            x
            for x in saved('transitions')
            if (x['t'], x['pi'], x['growth'], x['rule']) == ('2022Q3', '3.0', '1.0', 'half')
        ]
        rows = {(r['panel'], r['drop14']): r for r in group}
        for key, n, a, b in [
            (('exact', '0'), 33, 44.03, 65.89),
            (('reported', '0'), 41, 15.93, 72.55),
            (('reported', '1'), 40, 15.56, 73.29),
        ]:
            x = rows[key]
            self.assertEqual(
                (int(x['N']), round(float(x['free_lo']), 2), round(float(x['free_hi']), 2)),
                (n, a, b),
            )

    def test_figures(self):
        for i in (1, 2):
            ElementTree.parse(ROOT / 'results' / f'figure_0{i}.svg')
        self.assertEqual(
            [round(float(x['independent']), 8) for x in saved('figure_01')],
            [4.939375, 54.86878788, 0.10357422],
        )
        q = saved('figure_02')
        self.assertEqual({x['critical'] for x in q}, {'17/540', '25/2'})
        self.assertEqual(
            [round(float(x['lower']), 8) for x in q],
            [
                0.02125,
                -0.04625,
                1.18181818,
                0.81818182,
                0.74242424,
                0.66666667,
                0.48484848,
                0.45454545,
                -0.18181818,
                -0.30303030,
                -0.30303030,
            ],
        )
