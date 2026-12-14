"""Use the standard unittest loader but reject an empty suite."""

import sys
import unittest


def run():
    suite = unittest.defaultTestLoader.discover("tests")
    if not suite.countTestCases():
        print("No tests discovered in tests/", file=sys.stderr)
        return 2
    return 0 if unittest.TextTestRunner().run(suite).wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(run())
