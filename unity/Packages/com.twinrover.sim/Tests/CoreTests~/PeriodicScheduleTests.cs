using System;
using TwinRover.Sim.Core;
using Xunit;

public class PeriodicScheduleTests
{
    static int CountDue(double rateHz, double step, double seconds)
    {
        var schedule = new PeriodicSchedule(rateHz);
        var count = 0;
        var t = 0.0;
        for (var i = 0; t < seconds; i++)
        {
            t = i * step;   // Unity's fixed time, read each step
            if (t < seconds && schedule.Due(t)) count++;
        }
        return count;
    }

    [Theory]
    [InlineData(0.02)]        // Unity's default fixed step
    [InlineData(1.0 / 60)]    // divides 0.1 s only in exact math, not in floating point
    [InlineData(0.03)]        // doesn't divide 0.1 s
    public void KeepsTheAverageRate(double step) =>
        Assert.InRange(CountDue(10, step, 600), 5999, 6001);

    [Fact]
    public void TheFirstCallIsDueAndTheNextWaitsAPeriod()
    {
        var s = new PeriodicSchedule(10);
        Assert.True(s.Due(0.0));
        Assert.False(s.Due(0.05));
        Assert.False(s.Due(0.1 - 1e-4));  // a real step early is not due
        Assert.True(s.Due(0.1 - 1e-9));   // rounding just under the grid still counts
    }

    [Fact]
    public void APauseDoesntCauseABurst()
    {
        var s = new PeriodicSchedule(10);
        s.Due(0);
        Assert.True(s.Due(10));
        Assert.False(s.Due(10.02));
    }

    [Fact]
    public void APauseOfOneWholePeriodRestartsTheGrid()
    {
        // Late by more than one period but less than two: the next scan is a period after this one.
        var s = new PeriodicSchedule(10);
        s.Due(0);
        Assert.True(s.Due(0.25));
        Assert.False(s.Due(0.27));
        Assert.True(s.Due(0.35));
    }

    [Theory]
    [InlineData(0.0)]
    [InlineData(-1.0)]
    [InlineData(double.PositiveInfinity)]
    [InlineData(double.NaN)]
    public void RejectsABadRate(double rate) =>
        Assert.Throws<ArgumentOutOfRangeException>(() => new PeriodicSchedule(rate));
}
