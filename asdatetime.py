"""Small date/time types that work for any integer year (no 1..9999 limit).

All arithmetic is direct (O(1)): a date is turned into a day number, the
offset is added, and the day number is turned back into a date.

The calendar is Gregorian, except that stepping through dates skips
5-14 October 1582.
"""

SECONDS_PER_DAY = 86400
_MONTH_LENGTHS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


class timedelta:

    __slots__ = ("total_seconds",)

    def __init__(self, days: int, hours: int, minutes: int, seconds: int) -> None:
        if not all(isinstance(value, int) for value in (days, hours, minutes, seconds)):
            raise TypeError("All timedelta arguments must be integers.")
        self.total_seconds = days * 86400 + hours * 3600 + minutes * 60 + seconds

    def __add__(self, other: "timedelta") -> "timedelta":
        if not isinstance(other, timedelta):
            return NotImplemented
        return timedelta(0, 0, 0, self.total_seconds + other.total_seconds)

    def __sub__(self, other: "timedelta") -> "timedelta":
        if not isinstance(other, timedelta):
            return NotImplemented
        return timedelta(0, 0, 0, self.total_seconds - other.total_seconds)

    def __neg__(self) -> "timedelta":
        return timedelta(0, 0, 0, -self.total_seconds)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, timedelta):
            return NotImplemented
        return self.total_seconds == other.total_seconds

    def __lt__(self, other: "timedelta") -> bool:
        return self.total_seconds < other.total_seconds

    def __le__(self, other: "timedelta") -> bool:
        return self.total_seconds <= other.total_seconds

    def __gt__(self, other: "timedelta") -> bool:
        return self.total_seconds > other.total_seconds

    def __ge__(self, other: "timedelta") -> bool:
        return self.total_seconds >= other.total_seconds


def max_day_in_month(year: int, month: int) -> int:
    if not isinstance(year, int) or not isinstance(month, int):
        raise TypeError("year and month must be integers")
    if month < 1 or month > 12:
        return 0
    if month == 2 and year % 4 == 0 and (year % 100 != 0 or year % 400 == 0):
        return 29
    return _MONTH_LENGTHS[month - 1]


def _days_from_date(year: int, month: int, day: int) -> int:
    """Gregorian date -> day number (0 = 0000-03-01). month must be 1..12."""
    if month <= 2:
        year -= 1
    era, year_of_era = divmod(year, 400)
    day_of_year = (153 * ((month + 9) % 12) + 2) // 5 + day - 1
    day_of_era = year_of_era * 365 + year_of_era // 4 - year_of_era // 100 + day_of_year
    return era * 146097 + day_of_era


def _date_from_days(days: int) -> tuple[int, int, int]:
    """Inverse of _days_from_date."""
    era, day_of_era = divmod(days, 146097)
    year_of_era = (
        day_of_era - day_of_era // 1460 + day_of_era // 36524 - day_of_era // 146096
    ) // 365
    day_of_year = day_of_era - (365 * year_of_era + year_of_era // 4 - year_of_era // 100)
    shifted_month = (5 * day_of_year + 2) // 153
    day = day_of_year - (153 * shifted_month + 2) // 5 + 1
    month = shifted_month + 3 if shifted_month < 10 else shifted_month - 9
    return year_of_era + era * 400 + (month <= 2), month, day


# First skipped day, and how many days are skipped
_GAP_START = _days_from_date(1582, 10, 5)
_GAP_DAYS = 10


class datetime:

    __slots__ = ("year", "month", "day", "hour", "minute", "second")

    def __init__(
        self, year: int, month: int, day: int, hour: int, minute: int, second: int
    ) -> None:
        if not all(
            isinstance(v, int) for v in (year, month, day, hour, minute, second)
        ):
            raise TypeError("All datetime components must be integers.")
        self.year = year
        self.month = month
        self.day = day
        self.hour = hour
        self.minute = minute
        self.second = second

    def _seconds(self) -> int:
        """Seconds since 0000-03-01 00:00:00 (fields may be out of range)."""
        year, month = self.year, self.month
        if not 1 <= month <= 12:
            carry, month = divmod(month - 1, 12)
            year += carry
            month += 1
        days = _days_from_date(year, month, 1) + self.day - 1
        return days * SECONDS_PER_DAY + self.hour * 3600 + self.minute * 60 + self.second

    def _set_seconds(self, total: int) -> None:
        days, rest = divmod(total, SECONDS_PER_DAY)
        self.year, self.month, self.day = _date_from_days(days)
        self.hour, rest = divmod(rest, 3600)
        self.minute, self.second = divmod(rest, 60)

    def normalize(self) -> None:
        self._set_seconds(self._seconds())

    def _in_gap(self) -> bool:
        return self.year == 1582 and self.month == 10 and 5 <= self.day <= 14

    def adjust_gregorian(self, adding: bool) -> None:
        if self._in_gap():
            self.day = 15 if adding else 4

    def _shift(self, amount: int, unit: int) -> None:
        """Move by `amount` steps of `unit` seconds, skipping the 1582 gap."""
        if amount == 0:
            return
        forward = amount > 0
        if self._in_gap():
            # Not a real date: take one step, then snap out of the gap
            step = 1 if forward else -1
            self._set_seconds(self._seconds() + step * unit)
            self.adjust_gregorian(forward)
            amount -= step

        total = self._seconds()
        if total >= (_GAP_START + _GAP_DAYS) * SECONDS_PER_DAY:
            total -= _GAP_DAYS * SECONDS_PER_DAY
        total += amount * unit
        if total >= _GAP_START * SECONDS_PER_DAY:
            total += _GAP_DAYS * SECONDS_PER_DAY
        self._set_seconds(total)

    def add_second(self) -> None:
        self._shift(1, 1)

    def add_minute(self) -> None:
        self._shift(1, 60)

    def add_hour(self) -> None:
        self._shift(1, 3600)

    def add_day(self) -> None:
        self._shift(1, SECONDS_PER_DAY)

    def sub_second(self) -> None:
        self._shift(-1, 1)

    def sub_minute(self) -> None:
        self._shift(-1, 60)

    def sub_hour(self) -> None:
        self._shift(-1, 3600)

    def sub_day(self) -> None:
        self._shift(-1, SECONDS_PER_DAY)

    # As before, a negative count does nothing in the add_*/sub_* methods
    def add_seconds(self, seconds: int) -> None:
        self._shift(max(seconds, 0), 1)

    def add_minutes(self, minutes: int) -> None:
        self._shift(max(minutes, 0), 60)

    def add_hours(self, hours: int) -> None:
        self._shift(max(hours, 0), 3600)

    def add_days(self, days: int) -> None:
        self._shift(max(days, 0), SECONDS_PER_DAY)

    def sub_seconds(self, seconds: int) -> None:
        self._shift(-max(seconds, 0), 1)

    def sub_minutes(self, minutes: int) -> None:
        self._shift(-max(minutes, 0), 60)

    def sub_hours(self, hours: int) -> None:
        self._shift(-max(hours, 0), 3600)

    def sub_days(self, days: int) -> None:
        self._shift(-max(days, 0), SECONDS_PER_DAY)

    def __add__(self, td: timedelta) -> "datetime":
        if not isinstance(td, timedelta):
            return NotImplemented
        result = self.copy()
        result._shift(td.total_seconds, 1)
        return result

    def __sub__(self, other: object):
        if isinstance(other, timedelta):
            return self + (-other)
        if isinstance(other, datetime):
            if self == other:
                return timedelta(0, 0, 0, 0)
            forward = self >= other
            a, b = other.copy(), self.copy()
            if b._in_gap():
                # The first real time at or past b, in the direction of travel
                b = datetime(1582, 10, 15, 0, 0, 0) if forward else datetime(1582, 10, 4, 23, 59, 59)
            count = 0
            if a._in_gap():
                a._shift(1 if forward else -1, 1)
                count = 1 if forward else -1
            start, end = a._seconds(), b._seconds()
            gap_end = (_GAP_START + _GAP_DAYS) * SECONDS_PER_DAY
            if start >= gap_end:
                start -= _GAP_DAYS * SECONDS_PER_DAY
            if end >= gap_end:
                end -= _GAP_DAYS * SECONDS_PER_DAY
            rest = end - start
            # If the first step out of the gap already reached b, stop there
            if count and (rest < 0 if forward else rest > 0):
                rest = 0
            return timedelta(0, 0, 0, count + rest)
        return NotImplemented

    def _key(self) -> tuple[int, int, int, int, int, int]:
        return (self.year, self.month, self.day, self.hour, self.minute, self.second)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, datetime):
            return NotImplemented
        return self._key() == other._key()

    def __lt__(self, other: "datetime") -> bool:
        return self._key() < other._key()

    def __le__(self, other: "datetime") -> bool:
        return self._key() <= other._key()

    def __gt__(self, other: "datetime") -> bool:
        return self._key() > other._key()

    def __ge__(self, other: "datetime") -> bool:
        return self._key() >= other._key()

    def copy(self) -> "datetime":
        return datetime(
            self.year, self.month, self.day, self.hour, self.minute, self.second
        )

    def isoformat(self) -> str:
        return f"{self.year:04d}-{self.month:02d}-{self.day:02d}T{self.hour:02d}:{self.minute:02d}:{self.second:02d}"
