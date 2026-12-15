using LeaveTracker.Api.Services;
using Microsoft.EntityFrameworkCore;

namespace LeaveTracker.Api.Data;

/// <summary>
/// Brings a database made by an earlier version up to date (LT-006). <c>EnsureCreated</c> only builds a new database, so a
/// <c>leave.db</c> from LT-001..LT-005 would lack the holiday table and the stored working days. Safe to run on every start:
/// each step does nothing when it is already done, and on a fresh database every step is a no-op.
/// </summary>
public static class DatabaseUpgrade
{
    public static async Task UpgradeAsync(LeaveDbContext db, CancellationToken ct = default)
    {
        // Same shape as EnsureCreated makes for a new database.
        await db.Database.ExecuteSqlRawAsync(
            """
            CREATE TABLE IF NOT EXISTS "PublicHolidays" (
                "Id" INTEGER NOT NULL CONSTRAINT "PK_PublicHolidays" PRIMARY KEY AUTOINCREMENT,
                "Date" TEXT NOT NULL,
                "Name" TEXT NOT NULL
            );
            """,
            ct);
        await db.Database.ExecuteSqlRawAsync(
            """CREATE UNIQUE INDEX IF NOT EXISTS "IX_PublicHolidays_Date" ON "PublicHolidays" ("Date");""", ct);

        var hasWorkingDays = await db.Database
            .SqlQueryRaw<int>("""SELECT COUNT(*) AS "Value" FROM pragma_table_info('LeaveRequests') WHERE name = 'WorkingDays'""")
            .SingleAsync(ct);
        if (hasWorkingDays == 0)
        {
            await db.Database.ExecuteSqlRawAsync(
                """ALTER TABLE "LeaveRequests" ADD COLUMN "WorkingDays" INTEGER NOT NULL DEFAULT 0;""", ct);
        }

        var hasLeaveBalance = await db.Database
            .SqlQueryRaw<int>("""SELECT COUNT(*) AS "Value" FROM pragma_table_info('Employees') WHERE name = 'LeaveBalance'""")
            .SingleAsync(ct);
        if (hasLeaveBalance == 0)
        {
            await db.Database.ExecuteSqlRawAsync(
                """ALTER TABLE "Employees" ADD COLUMN "LeaveBalance" INTEGER NOT NULL DEFAULT 0;""", ct);
        }

        // One-time recount (LT-006 spec Q1). A request asked for under the current rules always has at least one working day,
        // so 0 means "made before LT-006, not counted yet". Holidays did not exist then, so only weekends are left out.
        var uncounted = await db.LeaveRequests.Where(r => r.WorkingDays == 0).ToListAsync(ct);
        if (uncounted.Count == 0)
        {
            return;
        }

        foreach (var request in uncounted)
        {
            request.WorkingDays = LeaveRequestService.CountWorkingDays(request.FirstDay, request.LastDay, NoHolidays);
        }

        await db.SaveChangesAsync(ct);
    }

    private static readonly IReadOnlySet<DateOnly> NoHolidays = new HashSet<DateOnly>();
}
