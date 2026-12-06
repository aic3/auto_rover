using System;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.World;
using Xunit;

public class GroundTruthTests
{
    const double R = 0.05;

    static void Near(Vector3d e, Vector3d a, double tol = 1e-12)
    {
        Assert.True(Math.Abs(e.X - a.X) <= tol && Math.Abs(e.Y - a.Y) <= tol && Math.Abs(e.Z - a.Z) <= tol,
            $"expected ({e.X}, {e.Y}, {e.Z}), got ({a.X}, {a.Y}, {a.Z})");
    }

    [Fact]
    public void FootprintIsOneWheelRadiusBelowBaseLinkWhenLevel()
    {
        // The clutter_s1 start pose from phase C, with base_link on the axle plane.
        var yawed = QuaternionMath.Exp(new Vector3d(0, 0, 0.8));
        Near(new Vector3d(0.606, 2.640, 0), GroundTruth.FootprintPosition(new Vector3d(0.606, 2.640, R), yawed, R));
    }

    [Fact]
    public void FootprintStepsDownAlongBaseLinksOwnZ()
    {
        // Pitched nose down by 90 degrees, base_link's z points forward along world x.
        var pitched = QuaternionMath.Exp(new Vector3d(0, Math.PI / 2, 0));
        Near(new Vector3d(1 - R, 2, 0.3), GroundTruth.FootprintPosition(new Vector3d(1, 2, 0.3), pitched, R));
    }
}
