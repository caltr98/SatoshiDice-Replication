"""Show why shared recovery steps count once in a wallet's balance."""
from decimal import Decimal
from pathlib import Path
import csv

SOURCE = Path(__file__).resolve().parents[1]/'results/recovery/results'


def read(name):
    with (SOURCE/name).open(encoding='utf-8', newline='') as stream:
        return [r for r in csv.DictReader(stream) if r['example'] == 'overlap']


def main():
    wagers = {int(r['step_number']): Decimal(r['net_usd']) for r in read('examples.csv')}
    expected = {r['step_label']: Decimal(r['net_usd']) for r in read('examples-accounting.csv')}
    groups = {'first and third': (1, 3), 'second and third': (2, 3),
              'wallet over three': (1, 2, 3)}
    print('BCH, 5 February 2018. Amounts below are rounded to cents.')
    for label, numbers in groups.items():
        terms = [wagers[i] for i in numbers]
        total = sum(terms)
        if total != expected[label]:
            raise ValueError((label, total, expected[label]))
        display = ' '.join(f'{term:+.2f}' for term in terms)
        print(f'{label:18s} {display} = {total:+.2f} USD')
    print('The third wager belongs to both paths. The wallet receives its gain once.')
    print('Use the native coin balance for the actual stopping rule.')


if __name__ == '__main__':
    main()
