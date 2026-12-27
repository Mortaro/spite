# Time

```gdscript
uses clock = Clock()
var now = clock.now()                       # an exact moment
var meeting = now + Duration(90, 'minutes')
uses zones = TimeZones()
var zone = zones.find("America/New_York")
crash zone
console.print("{meeting.to_string_in(zone)}")   # what a clock in New York shows then
```

An exact moment is an `Instant`. It is the same everywhere. What a clock on the wall shows depends on where the wall is, so that needs a time zone. Spite
keeps the two apart, and you can't mix them up by accident.

| Class | What it is | Example |
|---|---|---|
| `Instant` | an exact moment | `2024-03-10T07:00:00Z` |
| `Duration` | an exact length, down to nanoseconds | `PT1H30M` |
| `Date` | a day in the calendar | `2024-03-10` |
| `Time` | what a clock shows | `02:30:00` |
| `DateTime` | both together, with no zone | `2024-03-10T02:30:00` |
| `Period` | years, months and days | `P1Y2M3D` |
| `TimeZone` | the rules of one place | `America/New_York` |
| `TimeZones` | finds a zone by its name | |
| `Clock` | the current time, and a stopwatch | |

Three mistakes can't happen:

- **Taking a clock's reading for a moment.** Going from one to the other always names the zone.
- **Taking a day for 24 hours.** On the day the clocks change it isn't. A `Duration` has no days. A `Period` has, and it is added to dates and not to
  moments.
- **Overlooking that a clock's reading may happen twice, or never.** When the clocks change, you say which moment you mean.

The first one is an error while compiling:

```gdscript title=time_reading_is_not_instant/time_reading_is_not_instant.spite entry error
uses console = Console()

func TimeReadingIsNotInstant() {
    var meeting_day = Date(2024, 3, 10)
    var meeting_time = Time(9, 30, 0, 0)
    var meeting = DateTime(meeting_day, meeting_time)
    var launch_since_1970 = Duration(1710054000, 'seconds')
    var launch = Instant(launch_since_1970)
    console.print(meeting == launch)
}
```
```diagnostic
an Instant cannot be used where a DateTime is needed
```

## `Clock`

There is one: `uses clock = Clock()`.

| Write | You get |
|---|---|
| `clock.now()` | the current moment, an `Instant` |
| `clock.elapsed()` | a `Duration` since some moment in the past. Alone it says nothing: subtract two of them |

To measure how long something takes, use `elapsed` and not `now`. It only ever goes forward, while the clock of the machine may be corrected at any time:
`var taken = clock.elapsed() - started`. To measure one function, [`Benchmark`](testing.md#benchmark) does that for you.

```gdscript title=measured_nap/measured_nap.spite entry
uses console = Console()
uses clock = Clock()
uses program = Program()

func MeasuredNap() {
    var before = clock.now()
    var started = clock.elapsed()
    var nap = Duration(20, 'milliseconds')
    program.sleep(nap)
    var taken = clock.elapsed() - started
    var after = clock.now()
    console.print(taken > nap, after > before)
}
```
```output
true true
```

## `Instant`, `Duration`

`Duration(90, 'minutes')` makes a length. The units are `'nanoseconds'`, `'microseconds'`, `'milliseconds'`, `'seconds'`, `'minutes'` and `'hours'`, the
values of `Duration.Unit`. Everything in the library that waits takes one, such as `program.sleep(duration)`.

| Write | You get |
|---|---|
| `length.total('seconds')` | the whole length in that unit, as a whole number. What is left over is dropped |
| `length.fraction('seconds')` | the same as a `Float`: 1.5 for 1500 milliseconds. An animation wants this one |
| `length.part('minutes')` | only that part of hours, minutes and seconds: 30 for an hour and a half. `'milliseconds'` and smaller give what is beyond the full seconds |
| `length + other`, `length - other` | both together, or the difference |
| `length * 3` | three times as long |
| `-length`, `length.negated` | the same length backwards |
| `length.is_negative`, `length.is_zero` | whether it goes backwards, whether it is nothing |
| `length == other`, `length < other`, `length > other` | which is longer |

An `Instant` usually comes from `clock.now()` or from a text. `Instant(since_1970)` makes one from the `Duration` since 1970 began in UTC.

| Write | You get |
|---|---|
| `moment + length` | the moment that much later. To go back, add a negative one: `moment + -length` |
| `moment - other` | the `Duration` between two moments |
| `moment == other`, `moment < other`, `moment > other` | which comes first |
| `moment.since_1970` | the `Duration` since 1970 began in UTC |
| `moment.to_date_time_in(zone)` | what a clock there shows at that moment, a `DateTime` |
| `moment.to_string_in(zone)` | the same as a text: `2024-03-10T03:00:00-04:00` |

```gdscript title=time_instants/time_instants.spite entry
uses console = Console()

var _launch_seconds_since_1970 = 1710054000
var _lap_milliseconds = 90500
var _half_second_milliseconds = 500
var _two_hours_in_minutes = 120

func TimeInstants() {
    var launch_since_1970 = Duration(_launch_seconds_since_1970, 'seconds')
    var launch = Instant(launch_since_1970)
    var hour = Duration(1, 'hours')
    var later = launch + hour
    var earlier = launch + -hour
    var between = later - earlier
    console.print(launch, later, earlier, between)
    var lap = Duration(_lap_milliseconds, 'milliseconds')
    var minutes = lap.total('minutes')
    var seconds = lap.part('seconds')
    var half = Duration(-_half_second_milliseconds, 'milliseconds')
    console.print(lap, minutes, seconds, half, lap * 2)
    var in_order = earlier < launch and launch < later
    var two_hours = Duration(_two_hours_in_minutes, 'minutes')
    console.print(in_order, between == two_hours)
}
```
```output
2024-03-10T07:00:00Z 2024-03-10T08:00:00Z 2024-03-10T06:00:00Z PT2H
PT1M30.5S 1 30 -PT0.5S PT3M1S
true true
```

```gdscript title=song_length/song_length.spite entry
uses console = Console()

func SongLength() {
    var song: Duration = "PT1.5S"
    var seconds = song.fraction('seconds')
    var whole = song.total('seconds')
    console.print(seconds, whole)
    var back = song.negated
    var nothing = song + back
    console.print(back, back.is_negative, nothing.is_zero)
    var since_1970 = Duration(1, 'hours')
    var moment = Instant(since_1970)
    console.print(moment, moment.since_1970, song - since_1970)
}
```
```output
1.5 1
-PT1.5S true true
1970-01-01T01:00:00Z PT1H -PT59M58.5S
```

## `Date`, `Time`, `DateTime`, `Period`

`Date(2024, 2, 29)` is a day. `Time(9, 30, 0, 0)` is a time of day in hours, minutes, seconds and nanoseconds. `DateTime(date, time)` is both. A
day that doesn't exist, such as `Date(2023, 2, 29)`, **stops the program**. If it comes from outside, [read it from a text](#text) and look for
`null`.

| Write | You get |
|---|---|
| `date.year`, `date.month`, `date.day` | its parts, as numbers |
| `date.weekday` | a `Date.Weekday`: `'monday'`, `'tuesday'`, `'wednesday'`, `'thursday'`, `'friday'`, `'saturday'` or `'sunday'` |
| `date.day_of_year` | 1 for January 1 |
| `date.days_in_month`, `date.days_in_year` | how long its month and its year are |
| `date.is_leap_year` | whether its year has a February 29 |
| `date.days_since_1970` | how many days after January 1, 1970 it is, negative before |
| `date.days_until(other)` | how many days lie between them, negative if `other` comes first |
| `date.period_until(other)` | the same as years, months and days: somebody's age |
| `date + period` | the day that much later |

| Write | You get |
|---|---|
| `time.hour`, `time.minute`, `time.second`, `time.nanosecond` | its parts |
| `time.second_of_day` | how many seconds after midnight |
| `both.date`, `both.time` | the two halves of a `DateTime` |
| `both + period` | the same time of day, that much later |
| `both.to_instant_in(zone, 'compatible')` | the moment at which a clock there shows this ([more](#timezone-timezones)) |

All three compare with `==`, `<` and `>`.

A `Period` is a number of days, months or years: `Period(2, 'weeks')`. The units are `'days'`, `'weeks'`, `'months'` and `'years'`, the values of
`Period.Unit`.

| Write | You get |
|---|---|
| `period.years`, `period.months`, `period.days` | its parts. Weeks are kept as days |
| `period + other` | both together, part by part |
| `-period`, `period.negated` | backwards |
| `period.is_zero` | whether it is nothing |
| `period == other` | whether all parts are the same. `<` doesn't exist, since a month may be longer than 30 days or not |

```gdscript title=time_calendar/time_calendar.spite entry
uses console = Console()

var _leap_year = 2024
var _common_year = 2023
var _birth_year = 1990
var _current_year = 2024

func TimeCalendar() {
    var end_of_january = Date(_leap_year, 1, 31)
    var month = Period(1, 'months')
    var leap = end_of_january + month
    var common = Date(_common_year, 1, 31) + month
    var fortnight = leap + Period(2, 'weeks')
    console.print(leap, common, fortnight, leap.weekday, leap.day_of_year)
    var born = Date(_birth_year, 5, 15)
    var today = Date(_current_year, 3, 10)
    var age = born.period_until(today)
    var days = born.days_until(today)
    console.print(age, days, today.is_leap_year, today.days_in_month)
    var half_past_nine = Time(9, 30, 0, 0)
    var meeting = DateTime(today, half_past_nine)
    var next_meeting = meeting + Period(1, 'months')
    console.print(meeting, next_meeting)
}
```
```output
2024-02-29 2023-02-28 2024-03-14 thursday 60
P33Y9M24D 12353 true 31
2024-03-10T09:30:00 2024-04-10T09:30:00
```

Months are added first, then days. January 31 and one month is the last day of February. To go back, add a negative one: `day + -month`.

```gdscript title=calendar_parts/calendar_parts.spite entry
uses console = Console()

func CalendarParts() {
    var day: Date = "2024-03-10"
    console.print(day.year, day.month, day.day, day.days_in_year, day.days_since_1970)
    var alarm: Time = "06:45:10.5"
    console.print(alarm.hour, alarm.minute, alarm.second, alarm.nanosecond, alarm.second_of_day)
    var both = DateTime(day, alarm)
    console.print(both.date == day, both.time == alarm)
    var length: Period = "P1Y2M3D"
    var longer = length + Period(1, 'weeks')
    console.print(longer.years, longer.months, longer.days)
    var nothing = length + length.negated
    var is_back = -length == length.negated
    console.print(nothing.is_zero, is_back)
}
```
```output
2024 3 10 366 19792
6 45 10 500000000 24310
true true
1 2 10
true true
```

## `TimeZone`, `TimeZones`

There is one `TimeZones`, which finds a zone for you:

| Write | You get |
|---|---|
| `zones.find("America/New_York")` | the zone with that name, or `null` |
| `zones.system()` | the zone of the machine, or `null` when it can't be told |
| `zones.utc` | UTC |
| `zones.fixed_offset(offset)` | one that is always the same `Duration` away from UTC |
| `zones.read_tzif("Moon/Base", data)` | the zone in a time zone file that you bring along, or `null` if the bytes aren't one |

| Write | You get |
|---|---|
| `zone.identifier` | its name |
| `zone.offset_at(moment)` | the `Duration` it is away from UTC then |

`TimeZone("Moon/Base", offset)` makes a fixed one with a name of your own. An offset of a day or more **stops the program**.

When clocks go forward, some readings never happen. When they go back, some happen twice. The last argument of `to_instant_in`, a
`TimeZone.Ambiguity`, says what you want then:

| | It happens twice | It never happens |
|---|---|---|
| `'earlier'` | the first of the two | the moment before the gap |
| `'later'` | the second one | the moment after the gap |
| `'compatible'` | the first one | the moment after the gap |

`'compatible'` is what most calendars do. A meeting at 02:30 on the night when the clock jumps from 02:00 to 03:00 is at 03:30.

```gdscript title=time_zones_named/time_zones_named.spite entry
uses console = Console()
uses zones = TimeZones()

var _launch_seconds_since_1970 = 1710054000
var _clock_change_year = 2024

func TimeZonesNamed() {
    var new_york = zones.find("America/New_York")
    crash new_york
    var launch_since_1970 = Duration(_launch_seconds_since_1970, 'seconds')
    var launch = Instant(launch_since_1970)
    var shown = launch.to_string_in(new_york)
    var offset = new_york.offset_at(launch)
    console.print(launch, shown, offset)
    var skipped_day = Date(_clock_change_year, 3, 10)
    var skipped_time = Time(2, 30, 0, 0)
    var skipped = DateTime(skipped_day, skipped_time)
    var repeated_day = Date(_clock_change_year, 11, 3)
    var repeated_time = Time(1, 30, 0, 0)
    var repeated = DateTime(repeated_day, repeated_time)
    var after_gap = skipped.to_instant_in(new_york, 'compatible')
    var first = repeated.to_instant_in(new_york, 'earlier')
    var second = repeated.to_instant_in(new_york, 'later')
    var after_gap_text = after_gap.to_string_in(new_york)
    var first_text = first.to_string_in(new_york)
    var second_text = second.to_string_in(new_york)
    console.print(after_gap_text, first_text, second_text)
    var nowhere = zones.find("Atlantis/Capital")
    if nowhere {
        console.print("found", nowhere.identifier)
    } else {
        console.print("no such zone")
    }
}
```
```output
2024-03-10T07:00:00Z 2024-03-10T03:00:00-04:00 -PT4H
2024-03-10T03:30:00-04:00 2024-11-03T01:30:00-04:00 2024-11-03T01:30:00-05:00
no such zone
```

"The same time tomorrow" may be 23 or 25 hours away. Read the date and time, add a `Period`, and go back to a moment:

```gdscript title=time_tomorrow/time_tomorrow.spite entry
uses console = Console()
uses zones = TimeZones()

var _saturday_seconds_since_1970 = 1709996400

func TimeTomorrow() {
    var new_york = zones.find("America/New_York")
    crash new_york
    var saturday_since_1970 = Duration(_saturday_seconds_since_1970, 'seconds')
    var saturday = Instant(saturday_since_1970)
    var local = saturday.to_date_time_in(new_york)
    var tomorrow = local + Period(1, 'days')
    var sunday = tomorrow.to_instant_in(new_york, 'compatible')
    var elapsed = sunday - saturday
    var sunday_text = sunday.to_string_in(new_york)
    console.print(local, sunday_text, elapsed)
}
```
```output
2024-03-09T10:00:00 2024-03-10T10:00:00-04:00 PT23H
```

```gdscript title=moon_base/moon_base.spite entry
uses console = Console()
uses zones = TimeZones()

func MoonBase() {
    var offset = Duration(90, 'minutes')
    var base = TimeZone("Moon/Base", offset)
    var launch: Instant = "2024-03-10T07:00:00Z"
    var shown = launch.to_date_time_in(base)
    console.print(base.identifier, shown)
    var machine = zones.system()
    if machine {
        console.print("this machine knows its zone")
    }
    var data: Buffer = "no zone at all"
    var wrong = zones.read_tzif("Moon/Base", data)
    if wrong == null {
        console.print("these bytes are no zone")
    }
}
```
```output
Moon/Base 2024-03-10T08:30:00
this machine knows its zone
these bytes are no zone
```

### Fixed offsets and UTC

A fixed offset, such as `+05:30`, suits a text that holds one. It isn't right for a place, whose distance to UTC changes over the year:

```gdscript title=time_offsets/time_offsets.spite entry
uses console = Console()
uses zones = TimeZones()

var _launch_seconds_since_1970 = 1710054000
var _india_offset_minutes = 330

func TimeOffsets() {
    var launch_since_1970 = Duration(_launch_seconds_since_1970, 'seconds')
    var launch = Instant(launch_since_1970)
    var india_offset = Duration(_india_offset_minutes, 'minutes')
    var india = zones.fixed_offset(india_offset)
    var universal = zones.utc
    var india_text = launch.to_string_in(india)
    var universal_text = launch.to_string_in(universal)
    console.print(india.identifier, india_text, universal.identifier, universal_text)
}
```
```output
+05:30 2024-03-10T12:30:00+05:30 UTC 2024-03-10T07:00:00+00:00
```

### Where zones come from

From the operating system, so when a country changes its rules, your program knows it with the next update of the system. On Windows this needs Windows 10
version 1903 or later. On Linux the rules are the files in `/usr/share/zoneinfo`, and `system()` first looks
at the variable `TZ`, if it is set. `find` wants the name exactly as it is written on both: `america/new_york` is `null`.

On a machine that has none, such as a small container, or if your program should always use the same rules, bring a file along:
`zones.read_tzif` reads it.

## Text

Times are written and read in the form that ISO 8601 describes. To write one, use it as text. To read one, assign the text to a type that may be null:

| Write | Reads | Is `null` for |
|---|---|---|
| `var read: Instant? = text` | `2024-03-10T07:00:00Z`, `2024-03-10T03:00:00-04:00[America/New_York]` | one without an offset |
| `var read: DateTime? = text` | `2024-03-10T02:30:00`, `2024-03-10 02:30` | one with an offset |
| `var read: Date? = text` | `2024-02-29` | `2023-02-29`, which doesn't exist |
| `var read: Time? = text` | `09:30`, `23:59:59.5` | `24:00` |
| `var read: Duration? = text` | `PT1H30M`, `-PT0.5S` | `P1D`, since a day is a `Period` |
| `var read: Period? = text` | `P1Y2M3D`, `P2W` | `PT1H`, since an hour is a `Duration` |

A text with an offset is a moment, and one without is what a clock shows. Reading one as the other would lose something, so it is `null`. If a text names
an offset and a zone that don't fit together, it is `null` as well.

```gdscript title=time_text_reading/time_text_reading.spite entry
uses console = Console()

func TimeTextReading() {
    var exact: Instant? = "2024-03-10T03:00:00-04:00[America/New_York]"
    crash exact
    var local: DateTime = "2024-03-10 02:30"
    var lap: Duration = "PT90M"
    console.print(exact, local, lap)
    var no_offset_text = "2024-03-10T02:30:00"
    var no_offset: Instant? = no_offset_text
    if no_offset {
        console.print("unexpected")
    } else {
        console.print("a local reading is not an instant")
    }
    var wrong_zone: Instant? = "2024-03-10T03:00:00-05:00[America/New_York]"
    if wrong_zone {
        console.print("unexpected")
    } else {
        console.print("New York was not five hours behind")
    }
    var no_such_day_text = "2023-02-29"
    var no_such_day: Date? = no_such_day_text
    if no_such_day {
        console.print("unexpected")
    } else {
        console.print("2023 has no February 29")
    }
}
```
```output
2024-03-10T07:00:00Z 2024-03-10T02:30:00 PT1H30M
a local reading is not an instant
New York was not five hours behind
2023 has no February 29
```

## What time does not cover

There are no other calendars (a text that names one, such as `[u-ca=hebrew]`, is `null`), no leap seconds (`23:59:60` is `null`), no patterns for formatting, no names of months, and no short names of zones such as
`EST`.

## Why this design

Many languages began with one type that was a moment and a clock's reading at once, and their programs still have the bugs. So here:

- **Only moments are stored.** A zone is used when you show one, or read one in. There is no type that holds a moment together with its zone.
- **Exact lengths and calendar lengths are two types.** Whether a day has 24 hours is then never a question.
- **You choose in the difficult case.** A default would be wrong for somebody, and nobody would notice.
- **Programs carry no copy of the zones.** It would go out of date, and with it every program that was built with it.
