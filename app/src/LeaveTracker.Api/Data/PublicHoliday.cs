namespace LeaveTracker.Api.Data;

/// <summary>A day in the shared list of public holidays (LT-006). No two holidays share a date.</summary>
public class PublicHoliday
{
    public int Id { get; set; }

    public DateOnly Date { get; set; }

    /// <summary>The holiday's name, trimmed, for example "Christmas Day".</summary>
    public string Name { get; set; } = string.Empty;
}
