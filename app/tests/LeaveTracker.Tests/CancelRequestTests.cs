using LeaveTracker.Api.Data;
using LeaveTracker.Api.Services;
using Microsoft.EntityFrameworkCore;

namespace LeaveTracker.Tests;

public class CancelRequestTests
{
    private readonly DbContextOptions<LeaveDbContext> _dbOptions;

    public CancelRequestTests()
    {
        _dbOptions = new DbContextOptionsBuilder<LeaveDbContext>()
            .UseInMemoryDatabase(databaseName: Guid.NewGuid().ToString())
            .Options;
    }

    [Fact]
    public async Task Cancel_pending_request_should_succeed()
    {
        // Arrange
        await using var db = new LeaveDbContext(_dbOptions);
        var employee = new Employee { Name = "Test Employee", LeaveBalance = 10 };
        db.Employees.Add(employee);
        await db.SaveChangesAsync();

        var request = new LeaveRequest
        {
            EmployeeId = employee.Id,
            FirstDay = DateOnly.FromDateTime(DateTime.Today.AddDays(1)),
            LastDay = DateOnly.FromDateTime(DateTime.Today.AddDays(2)),
            WorkingDays = 2,
            Type = LeaveType.Annual,
            Status = LeaveStatus.Pending
        };
        db.LeaveRequests.Add(request);
        await db.SaveChangesAsync();

        var service = new LeaveRequestService(db);

        // Act
        var result = await service.CancelAsync(request.Id, employee.Id);

        // Assert
        Assert.Equal(LeaveStatus.Cancelled, result.Status);
    }

    [Fact]
    public async Task Cancel_should_restore_leave_balance()
    {
        // Arrange
        await using var db = new LeaveDbContext(_dbOptions);
        var employee = new Employee { Name = "Test Employee", LeaveBalance = 8 };
        db.Employees.Add(employee);
        await db.SaveChangesAsync();

        var request = new LeaveRequest
        {
            EmployeeId = employee.Id,
            FirstDay = DateOnly.FromDateTime(DateTime.Today.AddDays(1)),
            LastDay = DateOnly.FromDateTime(DateTime.Today.AddDays(2)),
            WorkingDays = 2,
            Type = LeaveType.Annual,
            Status = LeaveStatus.Pending
        };
        db.LeaveRequests.Add(request);
        await db.SaveChangesAsync();

        var service = new LeaveRequestService(db);

        // Act
        await service.CancelAsync(request.Id, employee.Id);

        // Assert
        var updatedEmployee = await db.Employees.FindAsync(employee.Id);
        Assert.NotNull(updatedEmployee);
        Assert.Equal(10, updatedEmployee.LeaveBalance);
    }

    [Fact]
    public async Task Cannot_cancel_request_with_past_start_date()
    {
        // Arrange
        await using var db = new LeaveDbContext(_dbOptions);
        var employee = new Employee { Name = "Test Employee", LeaveBalance = 10 };
        db.Employees.Add(employee);
        await db.SaveChangesAsync();

        var request = new LeaveRequest
        {
            EmployeeId = employee.Id,
            FirstDay = DateOnly.FromDateTime(DateTime.Today.AddDays(-1)),
            LastDay = DateOnly.FromDateTime(DateTime.Today.AddDays(1)),
            WorkingDays = 3,
            Type = LeaveType.Annual,
            Status = LeaveStatus.Pending
        };
        db.LeaveRequests.Add(request);
        await db.SaveChangesAsync();

        var service = new LeaveRequestService(db);

        // Act & Assert
        var ex = await Assert.ThrowsAsync<RuleViolationException>(
            () => service.CancelAsync(request.Id, employee.Id));
        Assert.Equal("firstDay", ex.Errors.Keys.First());
    }

    [Fact]
    public async Task Cannot_cancel_approved_request()
    {
        // Arrange
        await using var db = new LeaveDbContext(_dbOptions);
        var employee = new Employee { Name = "Test Employee", LeaveBalance = 10 };
        db.Employees.Add(employee);
        await db.SaveChangesAsync();

        var request = new LeaveRequest
        {
            EmployeeId = employee.Id,
            FirstDay = DateOnly.FromDateTime(DateTime.Today.AddDays(1)),
            LastDay = DateOnly.FromDateTime(DateTime.Today.AddDays(2)),
            WorkingDays = 2,
            Type = LeaveType.Annual,
            Status = LeaveStatus.Approved
        };
        db.LeaveRequests.Add(request);
        await db.SaveChangesAsync();

        var service = new LeaveRequestService(db);

        // Act & Assert
        var ex = await Assert.ThrowsAsync<RuleViolationException>(
            () => service.CancelAsync(request.Id, employee.Id));
        Assert.Equal("status", ex.Errors.Keys.First());
    }

    [Fact]
    public async Task Cannot_cancel_another_employees_request()
    {
        // Arrange
        await using var db = new LeaveDbContext(_dbOptions);
        var employee1 = new Employee { Name = "Test Employee 1", LeaveBalance = 10 };
        var employee2 = new Employee { Name = "Test Employee 2", LeaveBalance = 10 };
        db.Employees.AddRange(employee1, employee2);
        await db.SaveChangesAsync();

        var request = new LeaveRequest
        {
            EmployeeId = employee1.Id,
            FirstDay = DateOnly.FromDateTime(DateTime.Today.AddDays(1)),
            LastDay = DateOnly.FromDateTime(DateTime.Today.AddDays(2)),
            WorkingDays = 2,
            Type = LeaveType.Annual,
            Status = LeaveStatus.Pending
        };
        db.LeaveRequests.Add(request);
        await db.SaveChangesAsync();

        var service = new LeaveRequestService(db);

        // Act & Assert
        var ex = await Assert.ThrowsAsync<RuleViolationException>(
            () => service.CancelAsync(request.Id, employee2.Id));
        Assert.Equal("requestId", ex.Errors.Keys.First());
    }
}
