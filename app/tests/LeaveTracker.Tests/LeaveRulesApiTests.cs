using System.Net;
using System.Net.Http.Json;
using System.Text.Json;

namespace LeaveTracker.Tests;

/// <summary>
/// LT-005: HR's leave rules, checked through the same "ask for leave" call the employee page uses.
/// Each test fixes "today" to Thursday 2026-12-10 with the host's <see cref="TestClock"/>.
/// </summary>
public class LeaveRulesApiTests
{
    private const string Alex = "alex.turner@example.com";
    private const string Priya = "priya.shah@example.com";
    private static readonly DateOnly Today = new(2026, 12, 10);

    private static TestAppFactory NewHost()
    {
        var factory = new TestAppFactory();
        factory.Clock.SetToday(Today);
        return factory;
    }

    private static async Task<(HttpStatusCode Status, JsonElement Body)> AskAsync(
        TestAppFactory factory, string email, string firstDay, string lastDay, string type = "annual", string? reason = null)
    {
        using var client = factory.CreateClientAs(await factory.EmployeeIdAsync(email));
        var response = await client.PostAsJsonAsync("/api/leave-requests", new { firstDay, lastDay, type, reason });
        var text = await response.Content.ReadAsStringAsync();
        return (response.StatusCode, JsonDocument.Parse(text).RootElement.Clone());
    }

    private static string[] Errors(JsonElement problem, string field) =>
        problem.GetProperty("errors").TryGetProperty(field, out var messages)
            ? messages.EnumerateArray().Select(m => m.GetString()!).ToArray()
            : [];

    private static async Task<int> RequestCountAsync(TestAppFactory factory, string email)
    {
        using var client = factory.CreateClientAs(await factory.EmployeeIdAsync(email));
        using var json = JsonDocument.Parse(await client.GetStringAsync("/api/me/leave-requests"));
        return json.RootElement.GetArrayLength();
    }

    private static async Task AssertRefusedAsync(
        TestAppFactory factory, string email, (HttpStatusCode Status, JsonElement Body) result, int countBefore)
    {
        Assert.Equal(HttpStatusCode.BadRequest, result.Status);
        Assert.Equal(countBefore, await RequestCountAsync(factory, email)); // nothing kept
    }

    // AC1: leave can't start before today; today itself is fine.
    [Fact]
    public async Task Leave_cannot_start_in_the_past()
    {
        using var factory = NewHost();
        var before = await RequestCountAsync(factory, Alex);

        var past = await AskAsync(factory, Alex, "2026-12-09", "2026-12-09");
        await AssertRefusedAsync(factory, Alex, past, before);
        var message = Assert.Single(Errors(past.Body, "firstDay"));
        Assert.Equal("Leave can't start in the past. The first day (2026-12-09) is before today (2026-12-10).", message);

        var today = await AskAsync(factory, Alex, "2026-12-10", "2026-12-10");
        Assert.Equal(HttpStatusCode.Created, today.Status);
    }

    // AC2: sick leave may start up to 7 days ago (3 and exactly 7 are fine, 8 is not).
    [Theory]
    [InlineData("2026-12-07", true)]  // 3 days ago
    [InlineData("2026-12-03", true)]  // exactly 7 days ago
    [InlineData("2026-12-02", false)] // 8 days ago
    public async Task Sick_leave_can_be_entered_up_to_7_days_late(string firstDay, bool accepted)
    {
        using var factory = NewHost();
        var before = await RequestCountAsync(factory, Alex);

        var result = await AskAsync(factory, Alex, firstDay, firstDay, "sick");

        if (accepted)
        {
            Assert.Equal(HttpStatusCode.Created, result.Status);
            Assert.Equal("pending", result.Body.GetProperty("status").GetString());
        }
        else
        {
            await AssertRefusedAsync(factory, Alex, result, before);
            Assert.Equal(
                "Sick leave can be entered at most 7 days after the fact. The first day (2026-12-02) is 8 days ago.",
                Assert.Single(Errors(result.Body, "firstDay")));
        }
    }

    // AC2: annual and unpaid leave get no grace period.
    [Theory]
    [InlineData("annual")]
    [InlineData("unpaid")]
    public async Task Other_leave_types_have_no_grace_period(string type)
    {
        using var factory = NewHost();
        var before = await RequestCountAsync(factory, Alex);

        var result = await AskAsync(factory, Alex, "2026-12-09", "2026-12-09", type);

        await AssertRefusedAsync(factory, Alex, result, before);
        Assert.Contains("Leave can't start in the past", Assert.Single(Errors(result.Body, "firstDay")));
    }

    // AC3: the existing "last day before first day" rule and message are unchanged, beside the last day.
    [Fact]
    public async Task Last_day_before_first_day_is_still_refused()
    {
        using var factory = NewHost();

        var result = await AskAsync(factory, Alex, "2026-12-16", "2026-12-14");

        Assert.Equal(HttpStatusCode.BadRequest, result.Status);
        Assert.Equal("The last day (2026-12-14) is before the first day (2026-12-16).", Assert.Single(Errors(result.Body, "lastDay")));
    }

    // AC4, changed by LT-006 to working days: exactly 10 working days is allowed, 11 is not.
    [Fact]
    public async Task Request_can_be_at_most_10_working_days()
    {
        using var factory = NewHost();
        var before = await RequestCountAsync(factory, Alex);

        // After Alex's demo request (2026-12-24 to 2026-12-28), so only the length rule is involved.
        var eleven = await AskAsync(factory, Alex, "2026-12-29", "2027-01-12"); // Tuesday to Tuesday two weeks later
        await AssertRefusedAsync(factory, Alex, eleven, before);
        Assert.Equal(
            "A request can be at most 10 working days long. This one has 11 working days (2026-12-29 to 2027-01-12).",
            Assert.Single(Errors(eleven.Body, "lastDay")));

        var ten = await AskAsync(factory, Alex, "2026-12-29", "2027-01-11"); // Tuesday to Monday, 14 calendar days
        Assert.Equal(HttpStatusCode.Created, ten.Status);
        Assert.Equal(10, ten.Body.GetProperty("daysCovered").GetInt32());
    }

    // AC8, extended by LT-006: a request only on a weekend is refused; one that includes weekdays is fine.
    [Theory]
    [InlineData("2026-12-19", "2026-12-19", "2026-12-19 is not a working day.")]
    [InlineData("2026-12-20", "2026-12-20", "2026-12-20 is not a working day.")]
    [InlineData("2026-12-19", "2026-12-20", "2026-12-19 to 2026-12-20 has no working days.")]
    public async Task Weekend_only_request_is_refused(string firstDay, string lastDay, string which)
    {
        using var factory = NewHost();
        var before = await RequestCountAsync(factory, Alex);

        var result = await AskAsync(factory, Alex, firstDay, lastDay);

        await AssertRefusedAsync(factory, Alex, result, before);
        Assert.Equal(
            $"A request that falls only on weekends or company public holidays isn't allowed. {which}",
            Assert.Single(Errors(result.Body, "firstDay")));
    }

    [Theory]
    [InlineData("2026-12-18", "2026-12-21")] // Friday to Monday
    [InlineData("2026-12-20", "2026-12-21")] // Sunday to Monday
    [InlineData("2026-12-18", "2026-12-19")] // Friday to Saturday
    public async Task Request_including_a_weekday_is_allowed(string firstDay, string lastDay)
    {
        using var factory = NewHost();

        var result = await AskAsync(factory, Alex, firstDay, lastDay);

        Assert.Equal(HttpStatusCode.Created, result.Status);
    }

    // AC9: the reason stays optional and at most 500 characters.
    [Fact]
    public async Task Reason_is_optional_and_at_most_500_characters()
    {
        using var factory = NewHost();

        Assert.Equal(HttpStatusCode.Created, (await AskAsync(factory, Alex, "2026-12-14", "2026-12-14", reason: null)).Status);
        Assert.Equal(HttpStatusCode.Created, (await AskAsync(factory, Priya, "2026-12-14", "2026-12-14", reason: new string('x', 500))).Status);

        var tooLong = await AskAsync(factory, Alex, "2026-12-15", "2026-12-15", reason: new string('x', 501));
        Assert.Equal(HttpStatusCode.BadRequest, tooLong.Status);
        Assert.Equal("Reason must be 500 characters or fewer.", Assert.Single(Errors(tooLong.Body, "reason")));
    }

    // AC10: every broken rule is reported at once, each beside the field it concerns.
    [Fact]
    public async Task Several_broken_rules_are_reported_together()
    {
        using var factory = NewHost();
        var before = await RequestCountAsync(factory, Alex);

        // 11 working days long (LT-006) and starting in the past.
        var result = await AskAsync(factory, Alex, "2026-12-01", "2026-12-15", reason: new string('x', 501));

        await AssertRefusedAsync(factory, Alex, result, before);
        Assert.Contains("Leave can't start in the past", Assert.Single(Errors(result.Body, "firstDay")));
        Assert.Contains("This one has 11 working days", Assert.Single(Errors(result.Body, "lastDay")));
        Assert.Single(Errors(result.Body, "reason"));
    }

    // AC10: in the past and only on a weekend: both messages, beside the first day.
    [Fact]
    public async Task Past_weekend_request_gets_both_messages()
    {
        using var factory = NewHost();

        var result = await AskAsync(factory, Alex, "2026-12-05", "2026-12-05"); // a past Saturday

        Assert.Equal(HttpStatusCode.BadRequest, result.Status);
        var messages = Errors(result.Body, "firstDay");
        Assert.Equal(2, messages.Length);
        Assert.Contains(messages, m => m.StartsWith("Leave can't start in the past"));
        Assert.Contains(messages, m => m.StartsWith("A request that falls only on weekends or company public holidays isn't allowed"));
    }

    private static async Task<int> CreatedIdAsync(TestAppFactory factory, string email, string firstDay, string lastDay)
    {
        var (status, body) = await AskAsync(factory, email, firstDay, lastDay);
        Assert.Equal(HttpStatusCode.Created, status);
        return body.GetProperty("id").GetInt32();
    }

    private static async Task DecideAsync(TestAppFactory factory, int requestId, bool approve)
    {
        using var maya = factory.CreateClientAs(await factory.EmployeeIdAsync("maya.manager@example.com"));
        var response = approve
            ? await maya.PostAsJsonAsync($"/api/leave-requests/{requestId}/approve", new { comment = (string?)null })
            : await maya.PostAsJsonAsync($"/api/leave-requests/{requestId}/reject", new { reason = "Release week" });
        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
    }

    // AC5: sharing even one day with a pending or approved request is refused; the next free day is fine.
    [Theory]
    [InlineData(false, "pending")]
    [InlineData(true, "approved")]
    public async Task Overlapping_requests_are_refused(bool approveExisting, string state)
    {
        using var factory = NewHost();
        var existing = await CreatedIdAsync(factory, Alex, "2026-12-14", "2026-12-16");
        if (approveExisting)
        {
            await DecideAsync(factory, existing, approve: true);
        }
        var before = await RequestCountAsync(factory, Alex);

        foreach (var (first, last) in new[] { ("2026-12-16", "2026-12-18"), ("2026-12-11", "2026-12-14"), ("2026-12-15", "2026-12-15"), ("2026-12-11", "2026-12-18") })
        {
            var result = await AskAsync(factory, Alex, first, last);
            await AssertRefusedAsync(factory, Alex, result, before);
            Assert.Equal(
                $"This request overlaps your {state} request for 2026-12-14 to 2026-12-16. Requests can't overlap unless the earlier one was rejected.",
                Assert.Single(Errors(result.Body, "dates")));
        }

        // The days right before and after don't overlap.
        Assert.Equal(HttpStatusCode.Created, (await AskAsync(factory, Alex, "2026-12-17", "2026-12-18")).Status);
        Assert.Equal(HttpStatusCode.Created, (await AskAsync(factory, Alex, "2026-12-11", "2026-12-13")).Status);
    }

    // AC6: a rejected request never blocks the same days.
    [Fact]
    public async Task Rejected_request_does_not_block_the_same_days()
    {
        using var factory = NewHost();
        var existing = await CreatedIdAsync(factory, Alex, "2026-12-14", "2026-12-16");
        await DecideAsync(factory, existing, approve: false);

        var again = await AskAsync(factory, Alex, "2026-12-14", "2026-12-16");

        Assert.Equal(HttpStatusCode.Created, again.Status);
    }

    // AC7: overlaps only count between requests of the same person.
    [Fact]
    public async Task Overlap_only_counts_for_the_same_person()
    {
        using var factory = NewHost();
        await CreatedIdAsync(factory, Priya, "2026-12-14", "2026-12-16");

        var alex = await AskAsync(factory, Alex, "2026-12-14", "2026-12-16");

        Assert.Equal(HttpStatusCode.Created, alex.Status);
    }

    // AC10: the overlap message is on "dates", which the employee page has no field for, so it is shown in the summary next to the form.
    [Fact]
    public async Task Overlap_message_goes_to_the_form_summary_on_the_employee_page()
    {
        using var factory = NewHost();
        using var client = factory.CreateClient();

        var js = await client.GetStringAsync("/js/employee.js");

        Assert.DoesNotContain("dates:", js);
        Assert.Contains("otherMessages.push(text)", js);
        Assert.Contains("setText(formErrors, summary)", js);
    }
}
