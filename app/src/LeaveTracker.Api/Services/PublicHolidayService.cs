using LeaveTracker.Api.Data;
using Microsoft.EntityFrameworkCore;

namespace LeaveTracker.Api.Services;

/// <summary>Input for adding or changing a public holiday. A null date means none was given.</summary>
public sealed record HolidayInput(DateOnly? Date, string? Name);

/// <summary>
/// The only way to read and change the shared list of public holidays (LT-006). Anyone may read it. Only managers may change it.
/// A holiday needs a name (at most 500 characters), a date that is not in the past (checked on add and when the date changes,
/// so a past holiday can still be renamed or removed), and a date no other holiday has.
/// </summary>
public sealed class PublicHolidayService(LeaveDbContext db, TimeProvider? clock = null)
{
    public const int NameMaxLength = 500;

    public const string OnlyManagersMessage = "Only managers can change the list of company public holidays.";

    private readonly TimeProvider _clock = clock ?? TimeProvider.System;

    /// <summary>Today, the same way the leave rules see it: the clock's local calendar date (LT-005 spec Q1).</summary>
    public DateOnly Today() => DateOnly.FromDateTime(_clock.GetLocalNow().DateTime);

    /// <summary>Every holiday, soonest first (the manager page, spec Q10).</summary>
    public Task<List<PublicHoliday>> GetAllAsync(CancellationToken ct = default) =>
        db.PublicHolidays.AsNoTracking().OrderBy(h => h.Date).ToListAsync(ct);

    /// <summary>Holidays from today onwards, soonest first (the employee page).</summary>
    public Task<List<PublicHoliday>> GetUpcomingAsync(CancellationToken ct = default)
    {
        var today = Today();
        return db.PublicHolidays.AsNoTracking().Where(h => h.Date >= today).OrderBy(h => h.Date).ToListAsync(ct);
    }

    public async Task<PublicHoliday> AddAsync(int actorId, HolidayInput input, CancellationToken ct = default)
    {
        await EnsureManagerAsync(actorId, ct);
        var (date, name) = await ValidateAsync(input, existing: null, ct);

        var holiday = new PublicHoliday { Date = date, Name = name };
        db.PublicHolidays.Add(holiday);
        await SaveAsync(date, ct);
        return holiday;
    }

    public async Task<PublicHoliday> UpdateAsync(int actorId, int id, HolidayInput input, CancellationToken ct = default)
    {
        await EnsureManagerAsync(actorId, ct);
        var holiday = await FindAsync(id, ct);
        var (date, name) = await ValidateAsync(input, holiday, ct);

        holiday.Date = date;
        holiday.Name = name;
        await SaveAsync(date, ct);
        return holiday;
    }

    public async Task RemoveAsync(int actorId, int id, CancellationToken ct = default)
    {
        await EnsureManagerAsync(actorId, ct);
        var holiday = await FindAsync(id, ct);
        db.PublicHolidays.Remove(holiday);
        await db.SaveChangesAsync(ct);
    }

    private async Task EnsureManagerAsync(int actorId, CancellationToken ct)
    {
        if (!await db.Employees.AnyAsync(e => e.Id == actorId && e.IsManager, ct))
        {
            throw new RuleViolationException("employeeId", OnlyManagersMessage, RuleKind.Forbidden);
        }
    }

    private async Task<PublicHoliday> FindAsync(int id, CancellationToken ct) =>
        await db.PublicHolidays.SingleOrDefaultAsync(h => h.Id == id, ct)
        ?? throw new RuleViolationException("id", $"No company public holiday with id {id}.", RuleKind.NotFound);

    /// <summary>Checks every rule and reports all broken ones together. Returns the date and the trimmed name.</summary>
    private async Task<(DateOnly Date, string Name)> ValidateAsync(HolidayInput input, PublicHoliday? existing, CancellationToken ct)
    {
        var errors = new RuleErrors();

        var name = input.Name?.Trim() ?? string.Empty;
        if (name.Length == 0)
        {
            errors.Add("name", "A company public holiday needs a name.");
        }
        else if (name.Length > NameMaxLength)
        {
            errors.Add("name", $"Name must be {NameMaxLength} characters or fewer.");
        }

        if (input.Date is not { } date)
        {
            errors.Add("date", "Date is required.");
        }
        else
        {
            var today = Today();
            var dateChanges = existing is null || existing.Date != date;
            if (dateChanges && date < today)
            {
                errors.Add(
                    "date",
                    $"A company public holiday can't {(existing is null ? "be added" : "be moved")} in the past. " +
                    $"{date:yyyy-MM-dd} is before today ({today:yyyy-MM-dd}).");
            }

            var clash = await db.PublicHolidays.AsNoTracking()
                .Where(h => h.Date == date && (existing == null || h.Id != existing.Id))
                .Select(h => h.Name)
                .FirstOrDefaultAsync(ct);
            if (clash is not null)
            {
                errors.Add("date", AlreadyAHoliday(date, clash));
            }
        }

        errors.ThrowIfAny();
        return (input.Date!.Value, name);
    }

    /// <summary>Saves, turning a unique-date clash (two managers at once) into the normal duplicate-date message.</summary>
    private async Task SaveAsync(DateOnly date, CancellationToken ct)
    {
        try
        {
            await db.SaveChangesAsync(ct);
        }
        catch (DbUpdateException)
        {
            var clash = await db.PublicHolidays.AsNoTracking().Where(h => h.Date == date).Select(h => h.Name).FirstOrDefaultAsync(ct);
            if (clash is null)
            {
                throw;
            }

            throw new RuleViolationException("date", AlreadyAHoliday(date, clash));
        }
    }

    private static string AlreadyAHoliday(DateOnly date, string name) => $"{date:yyyy-MM-dd} is already a company public holiday ({name}).";
}
