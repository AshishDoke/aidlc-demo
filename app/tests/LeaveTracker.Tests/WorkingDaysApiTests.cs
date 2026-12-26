using System.Net;
using System.Net.Http.Json;
using System.Text.Json;

namespace LeaveTracker.Tests;

/// <summary>
/// LT-006 AC7–AC11: requests count working days (no weekends, no public holidays), the length and "only weekends or holidays" rules
/// use them, and a request keeps the number it had when it was made. Today is fixed to Tuesday 2026-12-01.
/// </summary>
public class WorkingDaysApiTests
{
    private const string Maya = "maya.manager@example.com";
    private const string Priya = "priya.shah@example.com"; // her only demo request is in the past, so no overlaps

    private static TestAppFactory NewHost()
    {
        var factory = new TestAppFactory();
        factory.Clock.SetToday(new DateOnly(2026, 12, 1));
        return factory;
    }

    private static async Task<int> AddHolidayAsync(TestAppFactory factory, string date, string name)
    {
        using var maya = factory.CreateClientAs(await factory.EmployeeIdAsync(Maya));
        var response = await maya.PostAsJsonAsync("/api/holidays", new { date, name });
        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        using var json = JsonDocument.Parse(await response.Content.ReadAsStringAsync());
        return json.RootElement.GetProperty("id").GetInt32();
    }

    private static async Task RemoveHolidayAsync(TestAppFactory factory, int id)
    {
        using var maya = factory.CreateClientAs(await factory.EmployeeIdAsync(Maya));
        Assert.Equal(HttpStatusCode.NoContent, (await maya.DeleteAsync($"/api/holidays/{id}")).StatusCode);
    }

    private static async Task<(HttpStatusCode Status, JsonElement Body)> AskAsync(TestAppFactory factory, string firstDay, string lastDay)
    {
        using var priya = factory.CreateClientAs(await factory.EmployeeIdAsync(Priya));
        var response = await priya.PostAsJsonAsync("/api/leave-requests", new { firstDay, lastDay, type = "annual" });
        using var json = JsonDocument.Parse(await response.Content.ReadAsStringAsync());
        return (response.StatusCode, json.RootElement.Clone());
    }

    private static async Task<int> CreatedIdAsync(TestAppFactory factory, string firstDay, string lastDay)
    {
        var (status, body) = await AskAsync(factory, firstDay, lastDay);
        Assert.Equal(HttpStatusCode.Created, status);
        return body.GetProperty("id").GetInt32();
    }

    private static async Task<int> DaysShownToPriyaAsync(TestAppFactory factory, int requestId)
    {
        using var priya = factory.CreateClientAs(await factory.EmployeeIdAsync(Priya));
        using var json = JsonDocument.Parse(await priya.GetStringAsync("/api/me/leave-requests"));
        return json.RootElement.EnumerateArray().Single(r => r.GetProperty("id").GetInt32() == requestId).GetProperty("daysCovered").GetInt32();
    }

    private static async Task<int> DaysShownToMayaAsync(TestAppFactory factory, int requestId)
    {
        using var maya = factory.CreateClientAs(await factory.EmployeeIdAsync(Maya));
        using var json = JsonDocument.Parse(await maya.GetStringAsync("/api/team/leave-requests/pending"));
        return json.RootElement.EnumerateArray().Single(r => r.GetProperty("id").GetInt32() == requestId).GetProperty("daysCovered").GetInt32();
    }

    private static async Task<int> MyRequestCountAsync(TestAppFactory factory)
    {
        using var priya = factory.CreateClientAs(await factory.EmployeeIdAsync(Priya));
        using var json = JsonDocument.Parse(await priya.GetStringAsync("/api/me/leave-requests"));
        return json.RootElement.GetArrayLength();
    }

    private static string[] Errors(JsonElement problem, string field) =>
        problem.GetProperty("errors").TryGetProperty(field, out var messages)
            ? messages.EnumerateArray().Select(m => m.GetString()!).ToArray()
            : [];

    // AC7: weekends and holidays inside the request are left out, everywhere the number is shown.
    [Fact]
    public async Task Days_leave_out_weekends_and_holidays_everywhere()
    {
        using var factory = NewHost();
        await AddHolidayAsync(factory, "2026-12-25", "Christmas Day");

        var (status, body) = await AskAsync(factory, "2026-12-24", "2026-12-28"); // Thursday to Monday
        Assert.Equal(HttpStatusCode.Created, status);
        var id = body.GetProperty("id").GetInt32();
        Assert.Equal(2, body.GetProperty("daysCovered").GetInt32());
        Assert.Equal(2, await DaysShownToPriyaAsync(factory, id));
        Assert.Equal(2, await DaysShownToMayaAsync(factory, id));

        var week = await CreatedIdAsync(factory, "2026-12-14", "2026-12-18"); // Monday to Friday
        Assert.Equal(5, await DaysShownToPriyaAsync(factory, week));
    }

    // AC8: only holidays, or holidays plus a weekend, is refused like a weekend-only request.
    [Theory]
    [InlineData("2026-12-25", "2026-12-25", "2026-12-25 is not a working day.")]
    [InlineData("2026-12-25", "2026-12-27", "2026-12-25 to 2026-12-27 has no working days.")]
    public async Task Request_only_on_holidays_and_weekends_is_refused(string firstDay, string lastDay, string which)
    {
        using var factory = NewHost();
        await AddHolidayAsync(factory, "2026-12-25", "Christmas Day");
        var before = await MyRequestCountAsync(factory);

        var (status, body) = await AskAsync(factory, firstDay, lastDay);

        Assert.Equal(HttpStatusCode.BadRequest, status);
        Assert.Equal(
            $"A request that falls only on weekends or company public holidays isn't allowed. {which}",
            Assert.Single(Errors(body, "firstDay")));
        Assert.Equal(before, await MyRequestCountAsync(factory));
    }

    // AC9: the limit is 10 working days, and holidays don't count towards it.
    [Fact]
    public async Task Limit_is_10_working_days()
    {
        using var factory = NewHost();

        var (ten, tenBody) = await AskAsync(factory, "2026-12-07", "2026-12-18"); // 12 calendar days, 10 working days
        Assert.Equal(HttpStatusCode.Created, ten);
        Assert.Equal(10, tenBody.GetProperty("daysCovered").GetInt32());

        var (eleven, elevenBody) = await AskAsync(factory, "2026-12-21", "2027-01-04"); // 11 working days, no holidays yet
        Assert.Equal(HttpStatusCode.BadRequest, eleven);
        Assert.Equal(
            "A request can be at most 10 working days long. This one has 11 working days (2026-12-21 to 2027-01-04).",
            Assert.Single(Errors(elevenBody, "lastDay")));
    }

    [Fact]
    public async Task Eleven_working_days_example_from_the_spec_is_refused()
    {
        using var factory = NewHost();

        var (status, body) = await AskAsync(factory, "2026-12-07", "2026-12-21");

        Assert.Equal(HttpStatusCode.BadRequest, status);
        Assert.Equal(
            "A request can be at most 10 working days long. This one has 11 working days (2026-12-07 to 2026-12-21).",
            Assert.Single(Errors(body, "lastDay")));
    }

    [Fact]
    public async Task Holiday_inside_brings_a_longer_range_within_the_limit()
    {
        using var factory = NewHost();
        await AddHolidayAsync(factory, "2026-12-25", "Christmas Day");

        var (status, body) = await AskAsync(factory, "2026-12-14", "2026-12-28"); // 11 weekdays, one of them a holiday

        Assert.Equal(HttpStatusCode.Created, status);
        Assert.Equal(10, body.GetProperty("daysCovered").GetInt32());
    }

    // AC10: adding or removing a holiday later doesn't change existing requests, and they stay decidable.
    [Fact]
    public async Task Existing_requests_keep_their_days_when_holidays_change()
    {
        using var factory = NewHost();
        var before = await CreatedIdAsync(factory, "2026-12-24", "2026-12-28"); // made with no holidays: 3 days
        Assert.Equal(3, await DaysShownToPriyaAsync(factory, before));

        var christmas = await AddHolidayAsync(factory, "2026-12-25", "Christmas Day");
        Assert.Equal(3, await DaysShownToPriyaAsync(factory, before));
        Assert.Equal(3, await DaysShownToMayaAsync(factory, before));

        await RemoveHolidayAsync(factory, christmas);
        Assert.Equal(3, await DaysShownToPriyaAsync(factory, before));

        using var maya = factory.CreateClientAs(await factory.EmployeeIdAsync(Maya));
        var approved = await maya.PostAsJsonAsync($"/api/leave-requests/{before}/approve", new { comment = (string?)null });
        Assert.Equal(HttpStatusCode.OK, approved.StatusCode);
    }

    [Fact]
    public async Task Request_made_while_a_holiday_existed_keeps_its_days_after_removal()
    {
        using var factory = NewHost();
        var christmas = await AddHolidayAsync(factory, "2026-12-25", "Christmas Day");
        var id = await CreatedIdAsync(factory, "2026-12-24", "2026-12-28");
        Assert.Equal(2, await DaysShownToPriyaAsync(factory, id));

        await RemoveHolidayAsync(factory, christmas);

        Assert.Equal(2, await DaysShownToPriyaAsync(factory, id));
        Assert.Equal(2, await DaysShownToMayaAsync(factory, id));
    }

    // AC11: overlap still counts calendar days, so sharing only a holiday still overlaps.
    [Fact]
    public async Task Sharing_only_a_holiday_still_overlaps()
    {
        using var factory = NewHost();
        await AddHolidayAsync(factory, "2026-12-25", "Christmas Day");
        await CreatedIdAsync(factory, "2026-12-23", "2026-12-25"); // Wednesday to the Friday holiday

        var (status, body) = await AskAsync(factory, "2026-12-25", "2026-12-29"); // the holiday to Tuesday

        Assert.Equal(HttpStatusCode.BadRequest, status);
        Assert.StartsWith("This request overlaps your pending request for 2026-12-23 to 2026-12-25.", Assert.Single(Errors(body, "dates")));
    }
}
