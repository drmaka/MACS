import unittest
from core import check


def node(key='r', parent=None, time=0, arrival=0, withdrawal=0):
    return dict(id=key, parent=parent, time=time, arrival={'x:E': arrival, 'x:L': 0}, loss={'x:E': 0, 'x:L': 0}, withdrawal={'x:E': withdrawal, 'x:L': 0})


class Tests(unittest.TestCase):
    def run_check(self, nodes):
        return check(nodes, {'x:E': 10, 'x:L': 0}, {'x': 12})

    def test_seed(self):
        self.assertEqual(self.run_check([node(withdrawal=10)])['r']['x:E'], 0)

    def test_branch(self):
        s = self.run_check([node(), node('a', 'r', 1, withdrawal=3), node('b', 'r', 1, withdrawal=7)])
        self.assertEqual((s['a']['x:E'], s['b']['x:E']), (7, 3))

    def test_deficit(self):
        with self.assertRaisesRegex(ValueError, 'stock deficit'):
            self.run_check([node(withdrawal=11)])

    def test_capacity_before_withdrawal(self):
        with self.assertRaisesRegex(ValueError, 'capacity'):
            self.run_check([node(arrival=3, withdrawal=3)])

    def test_tree(self):
        with self.assertRaisesRegex(ValueError, 'tree'):
            self.run_check([node(parent='missing')])

    def test_time(self):
        with self.assertRaisesRegex(ValueError, 'time'):
            self.run_check([node(), node('a', 'r', 0)])


if __name__ == '__main__':
    unittest.main()
