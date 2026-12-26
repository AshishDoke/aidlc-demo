using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using LeaveTracker.Api.Services;
using Microsoft.EntityFrameworkCore;

namespace LeaveTracker.Tests;

/// <summary>LT-006 AC1–AC6: the shared list of public holidays, kept by managers and visible to anyone.</summary>
public class HolidayApiTests
{
    private const string Maya = "maya.manager@example.com";
    private const string Alex = "alex.turner@example.com";

    private static TestAppFactory NewHost(string today = "2026-12-01")
    {
        var factory = new TestAppFactory();
        factory.Clock.SetToday(DateOnly.Parse(today));
        return factory;
    }

    private static async Task<(HttpStatusCode Status, JsonElement Body)> SendAsync(HttpClient client, HttpMethod method, string path, object? body = null)
    {
        using var request = new HttpRequestMessage(method, path);
        if (body is not null)
        {
            request.Content = JsonContent.Create(body);
        }

        var response = await client.SendAsync(request);
        var text = await response.Content.ReadAsStringAsync();
        var json = string.IsNullOrEmpty(text) ? default : JsonDocument.Parse(text).RootElement.Clone();
        return (response.StatusCode, json);
    }

    private static async Task<HttpClient> ClientAsAsync(TestAppFactory factory, string email) =>
        factory.CreateClientAs(await factory.EmployeeIdAsync(email));

    private static async Task<int> AddAsync(HttpClient client, string date, string name)
    {
        var (status, body) = await SendAsync(client, HttpMethod.Post, "/api/holidays", new { date, name });
        Assert.Equal(HttpStatusCode.Created, status);
        return body.GetProperty("id").GetInt32();
    }

    private static async Task<List<(string Date, string Name)>> ListAsync(HttpClient client, string path)
    {
        var (status, body) = await SendAsync(client, HttpMethod.Get, path);
        Assert.Equal(HttpStatusCode.OK, status);
        return body.EnumerateArray()
            .Select(h => (h.GetProperty("date").GetString()!, h.GetProperty("name").GetString()!))
            .ToList();
    }

    private static string[] Errors(JsonElement body, string field) =>
        body.GetProperty("errors").GetProperty(field).EnumerateArray().Select(e => e.GetString()!).ToArray();

    // AC1: a manager adds a holiday; it is kept and anyone sees it in both lists.
    [Fact]
    public async Task Manager_adds_a_holiday_and_anyone_sees_it()
    {
        using var factory = NewHost();
        using var maya = await ClientAsAsync(factory, Maya);

        var (status, body) = await SendAsync(maya, HttpMethod.Post, "/api/holidays", new { date = "2026-12-25", name = "  Christmas Day " });

        Assert.Equal(HttpStatusCode.Created, status);
        var id = body.GetProperty("id").GetInt32();
        Assert.Equal("2026-12-25", body.GetProperty("date").GetString());
        Assert.Equal("Christmas Day", body.GetProperty("name").GetString());

        using var anyone = factory.CreateClient();
        Assert.Equal(new[] { ("2026-12-25", "Christmas Day") }, await ListAsync(anyone, "/api/holidays"));
        Assert.Equal(new[] { ("2026-12-25", "Christmas Day") }, await ListAsync(anyone, "/api/holidays/upcoming"));
        Assert.True(id > 0);
    }

    // AC2: a manager changes the name and the date, and removes a holiday.
    [Fact]
    public async Task Manager_changes_and_removes_a_holiday()
    {
        using var factory = NewHost();
        using var maya = await ClientAsAsync(factory, Maya);
        var id = await AddAsync(maya, "2026-12-25", "Christmas Day");

        var (status, body) = await SendAsync(maya, HttpMethod.Put, $"/api/holidays/{id}", new { date = "2026-12-24", name = "Christmas" });
        Assert.Equal(HttpStatusCode.OK, status);
        Assert.Equal("2026-12-24", body.GetProperty("date").GetString());

        using var anyone = factory.CreateClient();
        Assert.Equal(new[] { ("2026-12-24", "Christmas") }, await ListAsync(anyone, "/api/holidays"));
        Assert.Equal(new[] { ("2026-12-24", "Christmas") }, await ListAsync(anyone, "/api/holidays/upcoming"));

        var (removed, _) = await SendAsync(maya, HttpMethod.Delete, $"/api/holidays/{id}");
        Assert.Equal(HttpStatusCode.NoContent, removed);
        Assert.Empty(await ListAsync(anyone, "/api/holidays"));
        Assert.Empty(await ListAsync(anyone, "/api/holidays/upcoming"));
    }

    [Fact]
    public async Task Changing_or_removing_an_unknown_holiday_is_not_found()
    {
        using var factory = NewHost();
        using var maya = await ClientAsAsync(factory, Maya);

        var (put, putBody) = await SendAsync(maya, HttpMethod.Put, "/api/holidays/999", new { date = "2026-12-25", name = "X" });
        var (delete, _) = await SendAsync(maya, HttpMethod.Delete, "/api/holidays/999");

        Assert.Equal(HttpStatusCode.NotFound, put);
        Assert.Equal("No company public holiday with id 999.", putBody.GetProperty("detail").GetString());
        Assert.Equal(HttpStatusCode.NotFound, delete);
    }

    // AC3: someone who is not a manager can't change the list.
    [Fact]
    public async Task Non_manager_cannot_change_the_list()
    {
        using var factory = NewHost();
        using var maya = await ClientAsAsync(factory, Maya);
        var id = await AddAsync(maya, "2026-12-25", "Christmas Day");
        using var alex = await ClientAsAsync(factory, Alex);

        var attempts = new[]
        {
            await SendAsync(alex, HttpMethod.Post, "/api/holidays", new { date = "2026-12-31", name = "New Year's Eve" }),
            await SendAsync(alex, HttpMethod.Put, $"/api/holidays/{id}", new { date = "2026-12-26", name = "Boxing Day" }),
            await SendAsync(alex, HttpMethod.Delete, $"/api/holidays/{id}"),
        };

        Assert.All(attempts, a =>
        {
            Assert.Equal(HttpStatusCode.Forbidden, a.Status);
            Assert.Equal("Only managers can change the list of company public holidays.", a.Body.GetProperty("detail").GetString());
        });
        Assert.Equal(new[] { ("2026-12-25", "Christmas Day") }, await ListAsync(alex, "/api/holidays"));
    }

    [Fact]
    public async Task Changing_the_list_without_saying_who_you_are_is_refused()
    {
        using var factory = NewHost();
        using var anyone = factory.CreateClient();

        var (status, body) = await SendAsync(anyone, HttpMethod.Post, "/api/holidays", new { date = "2026-12-25", name = "Christmas Day" });

        Assert.Equal(HttpStatusCode.BadRequest, status);
        Assert.Equal("Who are you?", body.GetProperty("title").GetString());
        Assert.Empty(await ListAsync(anyone, "/api/holidays"));
    }

    // AC4: no two holidays on the same date, on add or on change.
    [Fact]
    public async Task Duplicate_date_is_refused_on_add_and_on_change()
    {
        using var factory = NewHost();
        using var maya = await ClientAsAsync(factory, Maya);
        await AddAsync(maya, "2026-12-25", "Christmas Day");
        var boxing = await AddAsync(maya, "2026-12-26", "Boxing Day");

        var (added, addedBody) = await SendAsync(maya, HttpMethod.Post, "/api/holidays", new { date = "2026-12-25", name = "Again" });
        var (moved, movedBody) = await SendAsync(maya, HttpMethod.Put, $"/api/holidays/{boxing}", new { date = "2026-12-25", name = "Boxing Day" });

        Assert.Equal(HttpStatusCode.BadRequest, added);
        Assert.Equal("2026-12-25 is already a company public holiday (Christmas Day).", Assert.Single(Errors(addedBody, "date")));
        Assert.Equal(HttpStatusCode.BadRequest, moved);
        Assert.Equal("2026-12-25 is already a company public holiday (Christmas Day).", Assert.Single(Errors(movedBody, "date")));
        Assert.Equal(
            new[] { ("2026-12-25", "Christmas Day"), ("2026-12-26", "Boxing Day") },
            await ListAsync(maya, "/api/holidays"));
    }

    [Fact]
    public async Task Saving_a_holiday_under_its_own_date_is_not_a_duplicate()
    {
        using var factory = NewHost();
        using var maya = await ClientAsAsync(factory, Maya);
        var id = await AddAsync(maya, "2026-12-25", "Christmas Day");

        var (status, _) = await SendAsync(maya, HttpMethod.Put, $"/api/holidays/{id}", new { date = "2026-12-25", name = "Christmas" });

        Assert.Equal(HttpStatusCode.OK, status);
    }

    // AC5: a name is required, a past date is refused, today is fine.
    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("   ")]
    public async Task Holiday_needs_a_name(string? name)
    {
        using var factory = NewHost();
        using var maya = await ClientAsAsync(factory, Maya);

        var (status, body) = await SendAsync(maya, HttpMethod.Post, "/api/holidays", new { date = "2026-12-25", name });

        Assert.Equal(HttpStatusCode.BadRequest, status);
        Assert.Equal("A company public holiday needs a name.", Assert.Single(Errors(body, "name")));
        Assert.Empty(await ListAsync(maya, "/api/holidays"));
    }

    [Fact]
    public async Task Name_longer_than_500_characters_is_refused()
    {
        using var factory = NewHost();
        using var maya = await ClientAsAsync(factory, Maya);

        var (status, body) = await SendAsync(maya, HttpMethod.Post, "/api/holidays", new { date = "2026-12-25", name = new string('x', 501) });
        var (ok, _) = await SendAsync(maya, HttpMethod.Post, "/api/holidays", new { date = "2026-12-26", name = new string('x', 500) });

        Assert.Equal(HttpStatusCode.BadRequest, status);
        Assert.Equal("Name must be 500 characters or fewer.", Assert.Single(Errors(body, "name")));
        Assert.Equal(HttpStatusCode.Created, ok);
    }

    [Fact]
    public async Task Holiday_in_the_past_is_refused_and_today_is_allowed()
    {
        using var factory = NewHost("2026-12-01");
        using var maya = await ClientAsAsync(factory, Maya);

        var (past, pastBody) = await SendAsync(maya, HttpMethod.Post, "/api/holidays", new { date = "2026-11-30", name = "Yesterday" });
        var (today, _) = await SendAsync(maya, HttpMethod.Post, "/api/holidays", new { date = "2026-12-01", name = "Today" });

        Assert.Equal(HttpStatusCode.BadRequest, past);
        Assert.Equal(
            "A company public holiday can't be added in the past. 2026-11-30 is before today (2026-12-01).",
            Assert.Single(Errors(pastBody, "date")));
        Assert.Equal(HttpStatusCode.Created, today);
    }

    [Theory]
    [InlineData(null, "Date is required.")]
    [InlineData("", "Date is required.")]
    [InlineData("25/12/2026", "Date must be a date like 2026-12-25 (year-month-day).")]
    public async Task Missing_or_bad_date_is_refused(string? date, string message)
    {
        using var factory = NewHost();
        using var maya = await ClientAsAsync(factory, Maya);

        var (status, body) = await SendAsync(maya, HttpMethod.Post, "/api/holidays", new { date, name = "Christmas Day" });

        Assert.Equal(HttpStatusCode.BadRequest, status);
        Assert.Equal(message, Assert.Single(Errors(body, "date")));
    }

    // Spec Q2: a past holiday can still be renamed or removed, but no holiday can be moved into the past.
    [Fact]
    public async Task Past_holiday_can_be_renamed_and_removed_but_not_moved_into_the_past()
    {
        using var factory = NewHost("2026-12-01");
        using var maya = await ClientAsAsync(factory, Maya);
        var christmas = await AddAsync(maya, "2026-12-25", "Christmas Day");
        var stNicholas = await AddAsync(maya, "2026-12-06", "St Nicholas");
        factory.Clock.SetToday(new DateOnly(2026, 12, 10)); // St Nicholas is now in the past

        var (renamed, _) = await SendAsync(maya, HttpMethod.Put, $"/api/holidays/{stNicholas}", new { date = "2026-12-06", name = "Saint Nicholas" });
        var (moved, movedBody) = await SendAsync(maya, HttpMethod.Put, $"/api/holidays/{christmas}", new { date = "2026-12-09", name = "Christmas Day" });
        var (removed, _) = await SendAsync(maya, HttpMethod.Delete, $"/api/holidays/{stNicholas}");

        Assert.Equal(HttpStatusCode.OK, renamed);
        Assert.Equal(HttpStatusCode.BadRequest, moved);
        Assert.Equal(
            "A company public holiday can't be moved in the past. 2026-12-09 is before today (2026-12-10).",
            Assert.Single(Errors(movedBody, "date")));
        Assert.Equal(HttpStatusCode.NoContent, removed);
        Assert.Equal(new[] { ("2026-12-25", "Christmas Day") }, await ListAsync(maya, "/api/holidays"));
    }

    // AC6: upcoming = today and later, soonest first; past ones are hidden there but still in the full list.
    [Fact]
    public async Task Upcoming_shows_today_and_later_soonest_first()
    {
        using var factory = NewHost("2026-12-01");
        using var maya = await ClientAsAsync(factory, Maya);
        await AddAsync(maya, "2026-12-09", "Ninth");
        await AddAsync(maya, "2026-12-10", "Tenth");
        await AddAsync(maya, "2026-12-31", "New Year's Eve");
        await AddAsync(maya, "2026-12-25", "Christmas Day");
        factory.Clock.SetToday(new DateOnly(2026, 12, 10));

        using var anyone = factory.CreateClient();
        Assert.Equal(
            new[] { ("2026-12-10", "Tenth"), ("2026-12-25", "Christmas Day"), ("2026-12-31", "New Year's Eve") },
            await ListAsync(anyone, "/api/holidays/upcoming"));
        Assert.Equal(
            new[] { "2026-12-09", "2026-12-10", "2026-12-25", "2026-12-31" },
            (await ListAsync(anyone, "/api/holidays")).Select(h => h.Date).ToArray());
    }

    [Fact]
    public async Task Upcoming_is_empty_when_there_are_no_holidays()
    {
        using var factory = NewHost();
        using var anyone = factory.CreateClient();

        Assert.Empty(await ListAsync(anyone, "/api/holidays/upcoming"));
    }

    // Design risk (two managers at once): the service refuses a known duplicate, and the database's unique date is the backstop.
    [Fact]
    public async Task Duplicate_date_is_enforced_by_the_service_and_by_the_database()
    {
        using var factory = NewHost();
        var mayaId = await factory.EmployeeIdAsync(Maya);
        await using (var db = factory.CreateDbContext())
        {
            db.PublicHolidays.Add(new LeaveTracker.Api.Data.PublicHoliday { Date = new DateOnly(2026, 12, 25), Name = "Christmas Day" });
            await db.SaveChangesAsync();
        }

        await using (var db = factory.CreateDbContext())
        {
            var service = new PublicHolidayService(db, factory.Clock);
            var ex = await Assert.ThrowsAsync<RuleViolationException>(() =>
                service.AddAsync(mayaId, new HolidayInput(new DateOnly(2026, 12, 25), "Again")));
            Assert.Equal("2026-12-25 is already a company public holiday (Christmas Day).", Assert.Single(ex.Errors["date"]));
        }

        await using (var db = factory.CreateDbContext())
        {
            db.PublicHolidays.Add(new LeaveTracker.Api.Data.PublicHoliday { Date = new DateOnly(2026, 12, 25), Name = "Again" });
            await Assert.ThrowsAsync<DbUpdateException>(() => db.SaveChangesAsync());
        }
    }
}
