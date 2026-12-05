using TwinRover.Sim.Core.Sensors;
using Xunit;

public class ContactLatchTests
{
    [Fact]
    public void PressedWhileTouching()
    {
        var latch = new ContactLatch();
        Assert.False(latch.Sample());
        latch.Begin(7);
        Assert.True(latch.Sample());
        Assert.True(latch.Sample());
        latch.End(7);
        Assert.False(latch.Sample());
    }

    [Fact]
    public void ABriefHitBetweenSamplesStillCountsOnce()
    {
        var latch = new ContactLatch();
        latch.Begin(3);
        latch.End(3);
        Assert.False(latch.Touching);
        Assert.True(latch.Sample());
        Assert.False(latch.Sample());
    }

    [Fact]
    public void StaysPressedUntilTheLastContactEnds()
    {
        var latch = new ContactLatch();
        latch.Begin(1);
        latch.Begin(2);
        latch.End(1);
        Assert.True(latch.Sample());
        latch.End(2);
        Assert.False(latch.Sample());
    }

    [Fact]
    public void EndingAContactThatNeverBeganIsHarmless()
    {
        var latch = new ContactLatch();
        latch.End(9);
        Assert.False(latch.Sample());
    }
}
