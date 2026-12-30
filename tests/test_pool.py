"""Exercise overlap, break-even, interruption and right-censoring with the native engine."""
from collections import Counter
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from replay import build


def make_input(work):
    # All transactions belong to a single wallet at increasing heights.
    # The first and second losses open separate tracks. The third wager
    # fits both. The fifth wager starts a new loss after both tracks close.
    wagers = [
        (50, -50, 100), (25, -25, 50), (50, 50, 100), (50, 50, 100),
        (50, -50, 100), (100, -100, 200), (50, 0, 0),
        (50, -50, 100), (100, -100, 200)
    ]
    with (work/'BCH.txt').open('w', encoding='utf-8') as out, \
         (work/'recovery/heights.txt').open('w', encoding='utf-8') as heights:
        for i, (stake, net, prize) in enumerate(wagers, 1):
            # One satoshi per stake unit, a constant dollar price and 2x gross return.
            price = 10**12
            print(1, i, 0, i, stake, net, price, 1, 1, 1, i, i, i, prize*87360000000, file=out)
            print('BCH', i, i, file=heights)
    (work/'BCH.edges').touch()


def records(path):
    with path.open(encoding='utf-8') as stream:
        return [tuple(map(int, row)) for row in csv.reader(stream)]


class Recovery(unittest.TestCase):
    def test_pool(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for name in ('orders', 'recovery/orders'):
                (work/name).mkdir(parents=True)
            build(work/'bin')
            make_input(work)
            subprocess.run([work/'bin/orders', 'BCH', '0'], cwd=work, check=True)
            subprocess.run([work/'bin/pool', 'BCH', '0'], cwd=work/'recovery', check=True)
            tracks = records(work/'recovery/BCH.tracks')
            # opening, terminal, length, flags, state, cumulative balance
            observed = {(t[1], t[2], t[3], t[4], t[7], t[8]) for t in tracks}
            expected = {
                (1, 3, 2, 1, 1, 0),     # Flat closes exactly at break-even.
                (2, 3, 2, 6, 0, 25),    # Both progression rules close in profit.
                (4, 4, 1, 0, 0, 50),    # An unmatched win is a singleton.
                (5, 6, 2, 6, 3, -150),  # Unknown prize interrupts the track.
                (8, 9, 2, 6, 2, -150),  # Observation ends with a deficit.
            }
            self.assertEqual(len(tracks), len(expected))
            self.assertEqual(observed, expected)
            memberships = records(work/'recovery/BCH.steps')
            self.assertEqual(Counter(memberships), Counter([
                (1, 1), (1, 3), (2, 2), (2, 3), (4, 4), (5, 5), (5, 6),
                (8, 8), (8, 9)
            ]))
            # The wallet counts wager 3 once, even though two tracks contain it.
            self.assertEqual(len({i for _, i in memberships}), 8)


if __name__ == '__main__':
    unittest.main()
