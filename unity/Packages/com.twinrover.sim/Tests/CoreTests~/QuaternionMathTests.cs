using System;
using TwinRover.Sim.Core;
using Xunit;
using static TwinRover.Sim.Core.QuaternionMath;

public class QuaternionMathTests
{
    static void Near(Vector3d e, Vector3d a, double tol = 1e-12)
    {
        Assert.True(Math.Abs(e.X - a.X) <= tol && Math.Abs(e.Y - a.Y) <= tol && Math.Abs(e.Z - a.Z) <= tol,
            $"expected ({e.X}, {e.Y}, {e.Z}), got ({a.X}, {a.Y}, {a.Z})");
    }

    static Quaterniond About(Vector3d axis, double angle) => Exp(new Vector3d(axis.X * angle, axis.Y * angle, axis.Z * angle));

    static readonly Vector3d X = new Vector3d(1, 0, 0), Y = new Vector3d(0, 1, 0), Z = new Vector3d(0, 0, 1);

    [Fact]
    public void RotateTurnsCounterclockwiseAboutTheAxis()
    {
        Near(Y, Rotate(About(Z, Math.PI / 2), X));
        Near(new Vector3d(0, 0, -1), Rotate(About(Y, Math.PI / 2), X));   // positive pitch tips x down
    }

    [Fact]
    public void MultiplyAppliesTheRightHandRotationFirst()
    {
        // Yaw then pitch in the yawed frame: x goes to +y, then tips down.
        var q = Multiply(About(Z, Math.PI / 2), About(Y, Math.PI / 2));
        Near(new Vector3d(0, 0, -1), Rotate(q, X));
        Near(Y, Rotate(Multiply(About(Y, Math.PI / 2), About(Z, Math.PI / 2)), X));
    }

    [Fact]
    public void ConjugateUndoes()
    {
        var q = About(Normalized(1, 2, 3), 0.7);
        Near(new Vector3d(0.3, -1, 2), Rotate(Conjugate(q), Rotate(q, new Vector3d(0.3, -1, 2))));
    }

    [Theory]
    [InlineData(1e-15)]
    [InlineData(0.01)]
    [InlineData(3.0)]
    public void LogUndoesExp(double angle)
    {
        var r = new Vector3d(0.6 * angle, -0.8 * angle, 0);
        Near(r, Log(Exp(r)), 1e-12);
    }

    [Fact]
    public void LogTakesTheShorterWayForEitherSign()
    {
        var q = About(Z, 0.01);
        Near(new Vector3d(0, 0, 0.01), Log(q));
        Near(new Vector3d(0, 0, 0.01), Log(new Quaterniond(-q.X, -q.Y, -q.Z, -q.W)));
    }

    [Fact]
    public void NormalizeRejectsZero() =>
        Assert.Throws<ArgumentException>(() => Normalize(new Quaterniond(0, 0, 0, 0)));

    static Vector3d Normalized(double x, double y, double z)
    {
        var n = Math.Sqrt(x * x + y * y + z * z);
        return new Vector3d(x / n, y / n, z / n);
    }
}
