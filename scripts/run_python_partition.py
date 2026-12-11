"""Partition the existing tests/ unittest discovery without excluding test IDs."""
import argparse
import hashlib
import os
import unittest


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('partition', choices=('general', 'operating-world'))
    args = parser.parse_args()
    loader = unittest.TestLoader()
    tests = list(flatten(loader.discover('tests', pattern='test_*.py')))
    if loader.errors:
        raise SystemExit('\n'.join(loader.errors))
    ids = [case.id() for case in tests]
    if len(ids) != len(set(ids)):
        raise SystemExit('Duplicate discovered test IDs')
    world = [case for case in tests if case.id().startswith('test_government_operating_world_')]
    general = [case for case in tests if not case.id().startswith('test_government_operating_world_')]
    if not world or not general or len(world) + len(general) != len(tests):
        raise SystemExit('Invalid discovery partition')
    digest = hashlib.sha256('\n'.join(sorted(ids)).encode()).hexdigest()
    selected = world if args.partition == 'operating-world' else general
    print(f'Discovery {digest}: {len(tests)} total; general={len(general)}, operating-world={len(world)}; running {args.partition}', flush=True)
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(selected))
    if not result.wasSuccessful() or result.testsRun != len(selected):
        raise SystemExit(1)
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as out:
            print(f'discovery={digest}', file=out)


if __name__ == '__main__':
    main()
