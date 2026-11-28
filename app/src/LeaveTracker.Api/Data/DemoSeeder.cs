using LeaveTracker.Api.Services;
using Microsoft.EntityFrameworkCore;

namespace LeaveTracker.Api.Data;

/// <summary>
/// Creates the fictional demo team the first time the app starts. Does nothing when any
/// employee already exists, so restarting never duplicates it.
/// The example requests go through the normal leave rules (LT-005), so their dates are chosen to be valid on any day:
/// a date that would fall on a weekend moves to the next Monday.
/// </summary>
public static class DemoSeeder
{
    public static async Task SeedAsync(LeaveDbContext db, DateTime? nowUtc = null, CancellationToken ct = default)
    {
        if (await db.Employees.AnyAsync(ct))
        {
            return;
        }

        var now = nowUtc ?? DateTime.UtcNow;
        var today = DateOnly.FromDateTime(now);

        await using var transaction = await db.Database.BeginTransactionAsync(ct);

        var employees = new EmployeeService(db);
        var maya = await employees.AddAsync(new NewEmployee("Maya Manager", "maya.manager@example.com", true, null), ct);
        var alex = await employees.AddAsync(new NewEmployee("Alex Turner", "alex.turner@example.com", false, maya.Id), ct);
        var priya = await employees.AddAsync(new NewEmployee("Priya Shah", "priya.shah@example.com", false, maya.Id), ct);
        var sam = await employees.AddAsync(new NewEmployee("Sam Lee", "sam.lee@example.com", false, maya.Id), ct);

        var requests = new LeaveRequestService(db);

        // Five-day ranges always include a weekday.
        await requests.AddAsync(
            new NewLeaveRequest(alex.Id, today.AddDays(14), today.AddDays(18), LeaveType.Annual, "Family holiday"), today, ct);

        // Sick leave entered late: starts at most 7 days ago (inside the grace period) and on a weekday.
        var sickStart = NextWeekday(today.AddDays(-7));
        var sick = await requests.AddAsync(
            new NewLeaveRequest(priya.Id, sickStart, sickStart.AddDays(1), LeaveType.Sick, "Flu"), today, ct);
        await requests.RecordDecisionAsync(sick.Id, maya.Id, approve: true, "Get well soon.", now.AddDays(-8), ct);

        var unpaidDay = NextWeekday(today.AddDays(30));
        var unpaid = await requests.AddAsync(
            new NewLeaveRequest(sam.Id, unpaidDay, unpaidDay, LeaveType.Unpaid, "Moving house"), today, ct);
        await requests.RecordDecisionAsync(
            unpaid.Id, maya.Id, approve: false, "Busy release week, please pick another day.", now.AddDays(-1), ct);

        var annual = await requests.AddAsync(
            new NewLeaveRequest(sam.Id, today.AddDays(45), today.AddDays(49), LeaveType.Annual, null), today, ct);
        await requests.RecordDecisionAsync(annual.Id, maya.Id, approve: true, null, now.AddDays(-1), ct);

        await transaction.CommitAsync(ct);
    }

    /// <summary>The day itself if it is a weekday, otherwise the following Monday.</summary>
    private static DateOnly NextWeekday(DateOnly day) => day.DayOfWeek switch
    {
        DayOfWeek.Saturday => day.AddDays(2),
        DayOfWeek.Sunday => day.AddDays(1),
        _ => day,
    };
}
