using LeaveTracker.Api.Data;

namespace LeaveTracker.Api.Contracts;

/// <summary>Body for adding or changing a public holiday. The date is text (yyyy-MM-dd) so a bad value gets a plain-words message.</summary>
public sealed record SaveHolidayRequest(string? Date, string? Name);

public sealed record HolidayResponse(int Id, DateOnly Date, string Name)
{
    public static HolidayResponse From(PublicHoliday h) => new(h.Id, h.Date, h.Name);
}
