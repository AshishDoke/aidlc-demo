using LeaveTracker.Api.Data;
using Microsoft.EntityFrameworkCore;

namespace LeaveTracker.Api.Services;

/// <summary>Input for recording a new leave request.</summary>
public sealed record NewLeaveRequest(int EmployeeId, DateOnly? FirstDay, DateOnly? LastDay, LeaveType? Type, string? Reason);

/// <summary>
/// The only way to add leave requests and record decisions. Enforces the LT-001 rules for keeping requests,
/// the LT-002 rules for asking (self only) and deciding (own team, pending only, rejection needs a reason),
/// and the HR rules for asking (LT-005: not in the past, no overlap; LT-006: at most 10 working days, not only weekends or holidays).
/// </summary>
public sealed class LeaveRequestService(LeaveDbContext db, TimeProvider? clock = null)
{
    public const int TextMaxLength = 500;

    /// <summary>The longest request, in working days (LT-006; LT-005 counted calendar days).</summary>
    public const int MaxDays = 10;

    /// <summary>LT-005 rule 1: how many days back sick leave may start.</summary>
    public const int SickGraceDays = 7;

    private readonly TimeProvider _clock = clock ?? TimeProvider.System;

    /// <summary>Today as the leave rules see it: the clock's local calendar date (LT-005 spec Q1).</summary>
    public DateOnly Today() => DateOnly.FromDateTime(_clock.GetLocalNow().DateTime);

    /// <summary>Calendar days from first to last day, both included (a single day is 1).</summary>
    public static int DaysCovered(DateOnly firstDay, DateOnly lastDay) => lastDay.DayNumber - firstDay.DayNumber + 1;

    /// <summary>
    /// LT-006: days from first to last day (both included) that are neither a Saturday, a Sunday nor in <paramref name="holidays"/>.
    /// A holiday on a weekend is not counted twice.
    /// </summary>
    public static int CountWorkingDays(DateOnly firstDay, DateOnly lastDay, IReadOnlySet<DateOnly> holidays)
    {
        var count = 0;
        for (var day = firstDay; day <= lastDay; day = day.AddDays(1))
        {
            if (!IsWeekend(day) && !holidays.Contains(day))
            {
                count++;
            }
        }

        return count;
    }

    /// <summary>All requests of one employee, any state, most recently made first (Q5: descending id = insertion order).</summary>
    public Task<List<LeaveRequest>> GetForEmployeeAsync(int employeeId, CancellationToken ct = default) =>
        db.LeaveRequests.AsNoTracking()
            .Include(r => r.Employee)
            .Include(r => r.DecidedBy)
            .Where(r => r.EmployeeId == employeeId)
            .OrderByDescending(r => r.Id)
            .ToListAsync(ct);

    /// <summary>
    /// Pending requests of a manager's direct reports (Q3), earliest first day first (Q6).
    /// Refused for someone who is not a manager.
    /// </summary>
    public async Task<List<LeaveRequest>> GetPendingForTeamAsync(int managerId, CancellationToken ct = default)
    {
        var isManager = await db.Employees.AnyAsync(e => e.Id == managerId && e.IsManager, ct);
        if (!isManager)
        {
            throw new RuleViolationException(
                "employeeId", "Only managers can see team requests. You are not a manager.", RuleKind.Forbidden);
        }

        return await db.LeaveRequests.AsNoTracking()
            .Include(r => r.Employee)
            .Include(r => r.DecidedBy)
            .Where(r => r.Status == LeaveStatus.Pending && r.Employee!.ManagerId == managerId)
            .OrderBy(r => r.FirstDay)
            .ThenBy(r => r.Id)
            .ToListAsync(ct);
    }

    /// <summary>
    /// An employee asks for leave for themselves (LT-002). Refused when the request names someone else.
    /// </summary>
    public Task<LeaveRequest> AskForSelfAsync(int currentEmployeeId, NewLeaveRequest input, CancellationToken ct = default)
    {
        if (input.EmployeeId != currentEmployeeId)
        {
            throw new RuleViolationException(
                "employeeId", "You can only ask for leave for yourself.", RuleKind.Forbidden);
        }

        return AddAsync(input, ct: ct);
    }

    /// <summary>Records a new request. It always starts as Pending with no decision.</summary>
    /// <param name="today">The day the rules treat as today. Defaults to the clock's local date. The demo seeder passes its seed day.</param>
    public async Task<LeaveRequest> AddAsync(NewLeaveRequest input, DateOnly? today = null, CancellationToken ct = default)
    {
        var errors = new RuleErrors();

        if (!await db.Employees.AnyAsync(e => e.Id == input.EmployeeId, ct))
        {
            errors.Add("employeeId", $"No employee with id {input.EmployeeId} exists, so the request has no valid requester.");
        }

        if (input.FirstDay is null)
        {
            errors.Add("firstDay", "First day is required.");
        }

        if (input.LastDay is null)
        {
            errors.Add("lastDay", "Last day is required.");
        }

        if (input.FirstDay is { } first && input.LastDay is { } last && last < first)
        {
            errors.Add("lastDay", $"The last day ({last:yyyy-MM-dd}) is before the first day ({first:yyyy-MM-dd}).");
        }

        if (input.Type is null || !Enum.IsDefined(input.Type.Value))
        {
            errors.Add("type", "Leave type must be annual, sick or unpaid.");
        }

        var reason = string.IsNullOrWhiteSpace(input.Reason) ? null : input.Reason.Trim();
        if (reason is { Length: > TextMaxLength })
        {
            errors.Add("reason", $"Reason must be {TextMaxLength} characters or fewer.");
        }

        var holidays = await HolidaysBetweenAsync(input.FirstDay, input.LastDay, ct);
        CheckHrRules(input, today ?? Today(), holidays, errors);
        await CheckOverlapAsync(input, errors, ct);

        errors.ThrowIfAny();

        var request = new LeaveRequest
        {
            EmployeeId = input.EmployeeId,
            FirstDay = input.FirstDay!.Value,
            LastDay = input.LastDay!.Value,
            // LT-006 rule 6: counted once, with the holiday list as it is now, and never recalculated.
            WorkingDays = CountWorkingDays(input.FirstDay!.Value, input.LastDay!.Value, holidays),
            Type = input.Type!.Value,
            Reason = reason,
            Status = LeaveStatus.Pending,
        };
        db.LeaveRequests.Add(request);
        await db.SaveChangesAsync(ct);
        return request;
    }

    /// <summary>The public holidays between the two days (both included). Empty when the dates are missing or reversed.</summary>
    private async Task<IReadOnlySet<DateOnly>> HolidaysBetweenAsync(DateOnly? firstDay, DateOnly? lastDay, CancellationToken ct)
    {
        if (firstDay is not { } first || lastDay is not { } last || last < first)
        {
            return new HashSet<DateOnly>();
        }

        var dates = await db.PublicHolidays.AsNoTracking()
            .Where(h => h.Date >= first && h.Date <= last)
            .Select(h => h.Date)
            .ToListAsync(ct);
        return dates.ToHashSet();
    }

    /// <summary>
    /// HR rules checked when asking for leave: not in the past (sick leave up to 7 calendar days late, LT-005), at most 10 working days,
    /// and not only on weekends or public holidays (both LT-006). Every broken rule is added, so all of them are reported together.
    /// </summary>
    private static void CheckHrRules(NewLeaveRequest input, DateOnly today, IReadOnlySet<DateOnly> holidays, RuleErrors errors)
    {
        if (input.FirstDay is { } start && start < today)
        {
            if (input.Type != LeaveType.Sick)
            {
                errors.Add("firstDay", $"Leave can't start in the past. The first day ({start:yyyy-MM-dd}) is before today ({today:yyyy-MM-dd}).");
            }
            else if (start < today.AddDays(-SickGraceDays))
            {
                errors.Add(
                    "firstDay",
                    $"Sick leave can be entered at most {SickGraceDays} days after the fact. " +
                    $"The first day ({start:yyyy-MM-dd}) is {today.DayNumber - start.DayNumber} days ago.");
            }
        }

        if (input.FirstDay is not { } first || input.LastDay is not { } last || last < first)
        {
            return; // missing or reversed dates are reported by the basic checks
        }

        var workingDays = CountWorkingDays(first, last, holidays);
        if (workingDays > MaxDays)
        {
            errors.Add(
                "lastDay",
                $"A request can be at most {MaxDays} working days long. This one has {workingDays} working days ({first:yyyy-MM-dd} to {last:yyyy-MM-dd}).");
        }

        if (workingDays == 0)
        {
            var which = first == last ? $"{first:yyyy-MM-dd} is not a working day." : $"{first:yyyy-MM-dd} to {last:yyyy-MM-dd} has no working days.";
            errors.Add("firstDay", $"A request that falls only on weekends or company public holidays isn't allowed. {which}");
        }
    }

    /// <summary>
    /// LT-005 rule 4: a new request may not share any day (both ends included) with the same person's pending or approved request.
    /// Rejected requests never block. Reported on the "dates" field, which the employee page shows in the summary next to the form.
    /// </summary>
    private async Task CheckOverlapAsync(NewLeaveRequest input, RuleErrors errors, CancellationToken ct)
    {
        if (input.FirstDay is not { } first || input.LastDay is not { } last || last < first)
        {
            return;
        }

        var clash = await db.LeaveRequests.AsNoTracking()
            .Where(r => r.EmployeeId == input.EmployeeId
                        && r.Status != LeaveStatus.Rejected
                        && r.FirstDay <= last
                        && r.LastDay >= first)
            .OrderBy(r => r.FirstDay)
            .ThenBy(r => r.Id)
            .Select(r => new { r.FirstDay, r.LastDay, r.Status })
            .FirstOrDefaultAsync(ct);

        if (clash is not null)
        {
            errors.Add(
                "dates",
                $"This request overlaps your {clash.Status.ToString().ToLowerInvariant()} request for " +
                $"{clash.FirstDay:yyyy-MM-dd} to {clash.LastDay:yyyy-MM-dd}. Requests can't overlap unless the earlier one was rejected.");
        }
    }

    private static bool IsWeekend(DateOnly day) => day.DayOfWeek is DayOfWeek.Saturday or DayOfWeek.Sunday;

    /// <summary>
    /// A manager approves or rejects a pending request from their own team. Rules are checked in this order,
    /// and the first failure wins: request exists (NotFound), decider is a manager (Forbidden), requester reports to the
    /// decider (Forbidden), request is pending (Conflict), a rejection has a reason and text is at most 500 (Validation).
    /// </summary>
    /// <param name="decidedAtUtc">The decision time. Defaults to now. The demo seeder passes past times.</param>
    public async Task<LeaveRequest> RecordDecisionAsync(
        int requestId, int deciderId, bool approve, string? comment, DateTime? decidedAtUtc = null, CancellationToken ct = default)
    {
        var request = await db.LeaveRequests
            .Include(r => r.Employee)
            .Include(r => r.DecidedBy)
            .SingleOrDefaultAsync(r => r.Id == requestId, ct)
            ?? throw new RuleViolationException("requestId", $"No leave request with id {requestId}.", RuleKind.NotFound);

        var decider = await db.Employees.AsNoTracking()
            .Where(e => e.Id == deciderId)
            .Select(e => new { e.Name, e.IsManager })
            .SingleOrDefaultAsync(ct);
        if (decider is null)
        {
            throw new RuleViolationException("decidedById", $"No employee with id {deciderId} exists.");
        }

        if (!decider.IsManager)
        {
            throw new RuleViolationException(
                "decidedById", $"{decider.Name} is not a manager, so they cannot decide on leave requests.", RuleKind.Forbidden);
        }

        if (request.Employee?.ManagerId != deciderId)
        {
            throw new RuleViolationException(
                "requestId",
                $"This request is from {request.Employee?.Name}, who is not in your team. You can only decide on requests from your own team.",
                RuleKind.Forbidden);
        }

        if (request.Status != LeaveStatus.Pending)
        {
            var how = request.Status.ToString().ToLowerInvariant();
            var by = request.DecidedBy is null ? string.Empty : $" by {request.DecidedBy.Name}";
            throw new RuleViolationException(
                "status", $"This request was already {how}{by}; only pending requests can be decided.", RuleKind.Conflict);
        }

        var errors = new RuleErrors();
        var trimmedComment = string.IsNullOrWhiteSpace(comment) ? null : comment.Trim();
        if (!approve && trimmedComment is null)
        {
            errors.Add("reason", "A rejection needs a reason. Please say why the request is rejected.");
        }

        if (trimmedComment is { Length: > TextMaxLength })
        {
            errors.Add(approve ? "comment" : "reason", $"{(approve ? "Comment" : "Reason")} must be {TextMaxLength} characters or fewer.");
        }

        errors.ThrowIfAny();

        var at = decidedAtUtc ?? _clock.GetUtcNow().UtcDateTime;
        request.Status = approve ? LeaveStatus.Approved : LeaveStatus.Rejected;
        request.DecidedById = deciderId;
        request.DecidedAtUtc = at.Kind == DateTimeKind.Utc ? at : DateTime.SpecifyKind(at.ToUniversalTime(), DateTimeKind.Utc);
        request.DecisionComment = trimmedComment;
        await db.SaveChangesAsync(ct);
        return request;
    }

    public async Task<LeaveRequest> CancelAsync(int requestId, int employeeId, CancellationToken ct = default)
    {
        var request = await db.LeaveRequests
            .Include(r => r.Employee)
            .SingleOrDefaultAsync(r => r.Id == requestId, ct)
            ?? throw new RuleViolationException("requestId", $"No leave request with id {requestId}.", RuleKind.NotFound);

        if (request.EmployeeId != employeeId)
        {
            throw new RuleViolationException(
                "requestId", "You can only cancel your own leave requests.", RuleKind.Forbidden);
        }

        if (request.Status != LeaveStatus.Pending)
        {
            throw new RuleViolationException(
                "status", $"This request is already {request.Status.ToString().ToLowerInvariant()}; only pending requests can be cancelled.", RuleKind.Conflict);
        }

        if (request.FirstDay < Today())
        {
            throw new RuleViolationException(
                "firstDay", "This request has already started and can no longer be cancelled.", RuleKind.Conflict);
        }

        request.Status = LeaveStatus.Cancelled;
        // This is a simplification. In a real system, we'd need to consider the leave year and other factors.
        if (request.Employee != null) {
            request.Employee.LeaveBalance += request.WorkingDays;
        }
        await db.SaveChangesAsync(ct);
        return request;
    }
}
