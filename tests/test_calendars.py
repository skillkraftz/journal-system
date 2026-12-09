"""Week and month math, checked against independent brute-force rules."""
import datetime as dt

import pytest

from pocketjournal.calendars import (days_of_month, month_starts, week_number,
                                     week_start, weeks_of_year)

YEARS = range(2020, 2032)


@pytest.mark.parametrize("year", YEARS)
def test_weeks_are_sunday_first_and_contain_jan_1(year):
    weeks = weeks_of_year(year)
    assert [w for w, _ in weeks] == list(range(1, 53))
    for _, start in weeks:
        assert start.weekday() == 6                       # Sunday
    assert weeks[0][1] <= dt.date(year, 1, 1) < weeks[0][1] + dt.timedelta(days=7)
    for (_, a), (_, b) in zip(weeks, weeks[1:]):
        assert b - a == dt.timedelta(days=7)


@pytest.mark.parametrize("year", YEARS)
def test_week_number_round_trips_over_the_whole_year(year):
    for week, start in weeks_of_year(year):
        for i in range(7):
            assert week_number(start + dt.timedelta(days=i)) == week
    last = week_start(year, 52) + dt.timedelta(days=7)
    for i in range(0, 14):          # December days past week 52
        day = last + dt.timedelta(days=i)
        if day.year == year:
            # dropped, or already next year's week 1 (it starts in December)
            expected = 1 if day >= week_start(year + 1, 1) else None
            assert week_number(day) == expected


@pytest.mark.parametrize("year", YEARS)
def test_every_day_of_the_year_is_placed_exactly_once(year):
    placed = {}
    for week, start in weeks_of_year(year):
        for i in range(7):
            placed[start + dt.timedelta(days=i)] = week
    for month in range(1, 13):
        for day in days_of_month(year, month):
            if day in placed:
                assert week_number(day) == placed[day]
            else:
                assert week_number(day) in (None, 1)


def test_known_weeks():
    assert week_start(2027, 1) == dt.date(2026, 12, 27)   # Jan 1 2027 is a Friday
    assert week_start(2026, 1) == dt.date(2025, 12, 28)
    assert week_number(dt.date(2026, 12, 27)) == 1        # belongs to 2027's week 1
    assert week_number(dt.date(2026, 12, 26)) == 52


def test_bad_arguments():
    with pytest.raises(ValueError):
        week_start(2026, 0)
    with pytest.raises(ValueError):
        week_start(2026, 53)
    with pytest.raises(ValueError):
        days_of_month(2026, 13)


@pytest.mark.parametrize("year", YEARS)
def test_month_starts_snap_to_half_weeks(year):
    starts = month_starts(year)
    assert len(starts) == 13 and starts[0] == 0 and starts[-1] == 52
    assert starts == sorted(starts)
    week1 = week_start(year, 1)
    for month in range(2, 13):
        offset = (dt.date(year, month, 1) - week1).days
        day = offset % 7
        expected = offset // 7 + (0 if day <= 1 else 0.5 if day <= 4 else 1)
        assert starts[month - 1] == expected
        assert starts[month - 1] * 2 == int(starts[month - 1] * 2)
