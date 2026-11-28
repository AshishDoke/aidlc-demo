namespace LeaveTracker.Tests;

/// <summary>
/// A settable clock for tests (LT-005). "Today" is the UTC date, so results never depend on the test machine's time zone.
/// </summary>
public sealed class TestClock(DateTimeOffset utcNow) : TimeProvider
{
    /// <summary>The fixed "now" of the test host: Monday 2 November 2026, noon UTC. Every fixed test date lies after it.</summary>
    public static readonly DateTimeOffset DefaultNow = new(2026, 11, 2, 12, 0, 0, TimeSpan.Zero);

    public TestClock()
        : this(DefaultNow)
    {
    }

    public DateTimeOffset UtcNow { get; set; } = utcNow;

    /// <summary>Today's date as the leave rules see it.</summary>
    public DateOnly Today => DateOnly.FromDateTime(UtcNow.UtcDateTime);

    /// <summary>Sets "now" to noon UTC on the given day.</summary>
    public void SetToday(DateOnly day) => UtcNow = new DateTimeOffset(day.ToDateTime(new TimeOnly(12, 0)), TimeSpan.Zero);

    public override DateTimeOffset GetUtcNow() => UtcNow;

    public override TimeZoneInfo LocalTimeZone => TimeZoneInfo.Utc;
}
