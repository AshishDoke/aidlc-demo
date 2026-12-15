using LeaveTracker.Api.Data;
using Microsoft.EntityFrameworkCore;

namespace LeaveTracker.Tests;

/// <summary>
/// LT-006: a database made before LT-006 (no holiday table, no stored working days) is upgraded at start, and the old requests are
/// recounted once in working days (spec Q1). The upgrade is idempotent and does nothing to a fresh database.
/// </summary>
public class DatabaseUpgradeTests
{
    /// <summary>Turns a fresh database into the LT-005 shape and adds one employee with two requests.</summary>
    private static async Task MakeLt005DatabaseAsync(TestDb testDb)
    {
        await using var db = testDb.CreateContext();
        await db.Database.ExecuteSqlRawAsync("""DROP TABLE IF EXISTS "PublicHolidays";""");
        await db.Database.ExecuteSqlRawAsync("""ALTER TABLE "LeaveRequests" DROP COLUMN "WorkingDays";""");
        await db.Database.ExecuteSqlRawAsync("""ALTER TABLE "Employees" DROP COLUMN "LeaveBalance";""");
        await db.Database.ExecuteSqlRawAsync(
            """
                INSERT INTO "Employees" ("Name", "Email", "NormalizedEmail", "IsManager", "ManagerId")
                VALUES ('Maya Manager', 'maya@example.com', 'maya@example.com', 1, NULL);
                """);
        // 2026-12-14 (Mon) to 2026-12-18 (Fri): 5 working days. 2026-12-18 (Fri) to 2026-12-21 (Mon): 2 working days.
        await db.Database.ExecuteSqlRawAsync(
            """
                INSERT INTO "LeaveRequests" ("EmployeeId", "FirstDay", "LastDay", "Type", "Reason", "Status")
                VALUES (1, '2026-12-14', '2026-12-18', 'Annual', NULL, 'Pending'),
                       (1, '2026-12-18', '2026-12-21', 'Annual', NULL, 'Approved');
                """);
    }
    private static async Task<bool> TableExistsAsync(LeaveDbContext db, string table) =>
        await db.Database
            .SqlQueryRaw<int>("""SELECT COUNT(*) AS "Value" FROM sqlite_master WHERE type = 'table' AND name = {0}""", table)
            .SingleAsync() == 1;

    [Fact]
    public async Task Old_database_gets_holiday_table_and_recounted_working_days()
    {
        using var testDb = new TestDb();
        await MakeLt005DatabaseAsync(testDb);

        await using (var db = testDb.CreateContext())
        {
            Assert.False(await TableExistsAsync(db, "PublicHolidays"));
            await DatabaseUpgrade.UpgradeAsync(db);
        }

        await using (var db = testDb.CreateContext())
        {
            Assert.True(await TableExistsAsync(db, "PublicHolidays"));
            var days = await db.LeaveRequests.OrderBy(r => r.Id).Select(r => r.WorkingDays).ToListAsync();
            Assert.Equal(new[] { 5, 2 }, days);

            var maya = await db.Employees.SingleAsync();
            Assert.Equal(0, maya.LeaveBalance);

            // The upgraded database works with the normal model: holidays can be kept, and the date stays unique.
            db.PublicHolidays.Add(new PublicHoliday { Date = new DateOnly(2026, 12, 25), Name = "Christmas Day" });
            await db.SaveChangesAsync();
        }

        await using (var db = testDb.CreateContext())
        {
            db.PublicHolidays.Add(new PublicHoliday { Date = new DateOnly(2026, 12, 25), Name = "Again" });
            await Assert.ThrowsAsync<DbUpdateException>(() => db.SaveChangesAsync());
        }
    }

    [Fact]
    public async Task Running_the_upgrade_twice_changes_nothing()
    {
        using var testDb = new TestDb();
        await MakeLt005DatabaseAsync(testDb);

        await using (var db = testDb.CreateContext())
        {
            await DatabaseUpgrade.UpgradeAsync(db);
        }

        await using (var db = testDb.CreateContext())
        {
            db.PublicHolidays.Add(new PublicHoliday { Date = new DateOnly(2026, 12, 25), Name = "Christmas Day" });
            await db.SaveChangesAsync();
            await DatabaseUpgrade.UpgradeAsync(db);
        }

        await using (var db = testDb.CreateContext())
        {
            Assert.Equal(new[] { 5, 2 }, await db.LeaveRequests.OrderBy(r => r.Id).Select(r => r.WorkingDays).ToListAsync());
            Assert.Equal(1, await db.PublicHolidays.CountAsync());
        }
    }

    [Fact]
    public async Task Fresh_database_is_unaffected()
    {
        using var testDb = new TestDb();

        await using (var db = testDb.CreateContext())
        {
            await DatabaseUpgrade.UpgradeAsync(db);
            await DemoSeeder.SeedAsync(db);
        }

        await using (var db = testDb.CreateContext())
        {
            Assert.Equal(4, await db.LeaveRequests.CountAsync());
            Assert.All(await db.LeaveRequests.ToListAsync(), r => Assert.InRange(r.WorkingDays, 1, 10));
            Assert.Equal(0, await db.PublicHolidays.CountAsync());
        }
    }
}
