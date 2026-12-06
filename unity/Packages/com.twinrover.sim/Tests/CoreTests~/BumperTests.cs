using Newtonsoft.Json.Linq;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Sensors;
using Xunit;

public class BumperSettingsTests
{
    static SensorSpec Spec(string json) => new SensorSpec { Name = "bumper", Type = "contact", Params = JObject.Parse(json) };

    [Fact]
    public void RateDefaultsTo20Hz() => Assert.Equal(20.0, BumperSettings.FromSpec(Spec("{}")).RateHz);

    [Fact]
    public void ReadsTheRate() => Assert.Equal(50.0, BumperSettings.FromSpec(Spec("{\"rate_hz\": 50}")).RateHz);

    [Theory]
    [InlineData("{\"rate_hz\": 0}")]
    [InlineData("{\"rate_hz\": -1}")]
    [InlineData("{\"rate_hz\": NaN}")]
    [InlineData("{\"rate_hz\": Infinity}")]
    public void BadRatesAreRejectedNamingTheSensor(string json)
    {
        var e = Assert.Throws<ProfileException>(() => BumperSettings.FromSpec(Spec(json)));
        Assert.StartsWith("sensors.bumper.params.rate_hz:", e.Message);
    }
}

public class ContactLatchTests
{
    const int Wheel = 1, Shell = 2, WallA = 5, WallB = 6;

    [Fact]
    public void PressedWhileTouching()
    {
        var latch = new ContactLatch();
        Assert.False(latch.Sample());
        latch.Begin(Shell, WallA);
        Assert.True(latch.Touching);
        Assert.True(latch.Sample());
        Assert.True(latch.Sample());
        latch.End(Shell, WallA);
        Assert.False(latch.Touching);
        Assert.False(latch.Sample());
    }

    [Fact]
    public void ABriefHitBetweenSamplesStillCountsOnce()
    {
        var latch = new ContactLatch();
        latch.Begin(Shell, WallA);
        latch.End(Shell, WallA);
        Assert.False(latch.Touching);
        Assert.True(latch.Sample());
        Assert.False(latch.Sample());
    }

    [Fact]
    public void StaysPressedUntilTheLastContactEnds()
    {
        var latch = new ContactLatch();
        latch.Begin(Shell, WallA);
        latch.Begin(Shell, WallB);
        Assert.True(latch.Sample());      // clears the hit flag, so later samples read only the contacts
        latch.End(Shell, WallA);
        Assert.True(latch.Touching);
        Assert.True(latch.Sample());
        latch.End(Shell, WallB);
        Assert.False(latch.Sample());
    }

    [Fact]
    public void TwoBodiesOnOneWallAreTwoContacts()
    {
        // The wheel leaving the wall mustn't release the bumper while the shell
        // still touches it (PR 69 review, F1).
        var latch = new ContactLatch();
        latch.Begin(Wheel, WallA);
        latch.Begin(Shell, WallA);
        Assert.True(latch.Sample());
        latch.End(Wheel, WallA);
        Assert.True(latch.Touching);
        Assert.True(latch.Sample());
        latch.End(Shell, WallA);
        Assert.False(latch.Touching);
        Assert.False(latch.Sample());
    }

    [Fact]
    public void EndingAContactThatNeverBeganIsHarmless()
    {
        var latch = new ContactLatch();
        latch.Begin(Shell, WallA);
        latch.Sample();
        latch.End(Wheel, WallA);
        latch.End(Shell, WallB);
        Assert.True(latch.Sample());
    }
}
