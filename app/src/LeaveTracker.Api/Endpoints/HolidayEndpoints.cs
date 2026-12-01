using System.Globalization;
using LeaveTracker.Api.Contracts;
using LeaveTracker.Api.Data;
using LeaveTracker.Api.Services;

namespace LeaveTracker.Api.Endpoints;

/// <summary>Public holiday endpoints (LT-006). Reading is open to anyone. Changing needs a manager's X-Employee-Id.</summary>
public static class HolidayEndpoints
{
    public static IEndpointRouteBuilder MapHolidayEndpoints(this IEndpointRouteBuilder app)
    {
        var group = app.MapGroup("/api/holidays");

        group.MapGet("/", async (PublicHolidayService service, CancellationToken ct) =>
            Results.Ok((await service.GetAllAsync(ct)).Select(HolidayResponse.From)));

        group.MapGet("/upcoming", async (PublicHolidayService service, CancellationToken ct) =>
            Results.Ok((await service.GetUpcomingAsync(ct)).Select(HolidayResponse.From)));

        group.MapPost("/", (SaveHolidayRequest body, HttpContext http, LeaveDbContext db, PublicHolidayService service, CancellationToken ct) =>
            AsManagerAsync(http, db, ct, async me =>
            {
                if (!TryParse(body, out var input, out var parseError))
                {
                    return parseError!;
                }

                var created = await service.AddAsync(me.Id, input, ct);
                return Results.Created($"/api/holidays/{created.Id}", HolidayResponse.From(created));
            }));

        group.MapPut("/{id:int}", (int id, SaveHolidayRequest body, HttpContext http, LeaveDbContext db, PublicHolidayService service, CancellationToken ct) =>
            AsManagerAsync(http, db, ct, async me =>
            {
                if (!TryParse(body, out var input, out var parseError))
                {
                    return parseError!;
                }

                var updated = await service.UpdateAsync(me.Id, id, input, ct);
                return Results.Ok(HolidayResponse.From(updated));
            }));

        group.MapDelete("/{id:int}", (int id, HttpContext http, LeaveDbContext db, PublicHolidayService service, CancellationToken ct) =>
            AsManagerAsync(http, db, ct, async me =>
            {
                await service.RemoveAsync(me.Id, id, ct);
                return Results.NoContent();
            }));

        return app;
    }

    /// <summary>Resolves who is calling, then runs the action. Rule violations become the usual problem results.</summary>
    private static async Task<IResult> AsManagerAsync(HttpContext http, LeaveDbContext db, CancellationToken ct, Func<Employee, Task<IResult>> action)
    {
        var (me, whoError) = await CurrentEmployee.ResolveAsync(http, db, ct);
        if (me is null)
        {
            return whoError!;
        }

        if (!me.IsManager)
        {
            return new RuleViolationException("employeeId", PublicHolidayService.OnlyManagersMessage, RuleKind.Forbidden).ToResult();
        }

        try
        {
            return await action(me);
        }
        catch (RuleViolationException ex)
        {
            return ex.ToResult();
        }
    }

    private static bool TryParse(SaveHolidayRequest body, out HolidayInput input, out IResult? error)
    {
        error = null;
        DateOnly? date = null;
        var text = body.Date?.Trim();
        if (!string.IsNullOrEmpty(text))
        {
            if (!DateOnly.TryParseExact(text, "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out var parsed))
            {
                input = new HolidayInput(null, body.Name);
                error = Results.ValidationProblem(
                    new Dictionary<string, string[]> { ["date"] = ["Date must be a date like 2026-12-25 (year-month-day)."] },
                    title: "Please correct the holiday");
                return false;
            }

            date = parsed;
        }

        input = new HolidayInput(date, body.Name);
        return true;
    }
}
