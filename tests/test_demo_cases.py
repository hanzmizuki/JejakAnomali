"""Every case in the competition demo (demo/DEMO.md) must still give the
result the script promises. Run `python -m demo.make_demo` for the table."""
from demo.make_demo import verify


def test_demo_cases_still_match_the_script():
    assert verify() == 0
