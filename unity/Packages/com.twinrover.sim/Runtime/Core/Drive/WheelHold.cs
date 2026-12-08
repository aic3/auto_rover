// The wheel hold at a target of 0 (issue #112, item 3, moved here from
// DriveTwin for issue #121). With only damping, a wheel told 0 let the chassis
// creep forward at about 0.3 mm/s. The real TB6612 driver brakes the motor at 0.
// So once a wheel's target is 0 and it has nearly stopped, the drive holds it at
// its angle with a stiff spring. Until it has stopped, the hold angle follows the
// wheel, so a stop doesn't spring it back to where the stop began.
//
// This is the engine-free rule. DriveTwin applies the result to each wheel's
// ArticulationDrive, whose stiffness is N·m per rad and whose target is degrees.

namespace TwinRover.Sim.Core.Drive
{
    /// <summary>The parts of a wheel's drive that the hold sets.</summary>
    public readonly struct WheelHoldDrive
    {
        public readonly double Stiffness;     // N·m per rad, 0 while the wheel turns
        public readonly double TargetDegrees; // the angle a stiff drive holds

        public WheelHoldDrive(double stiffness, double targetDegrees)
        {
            Stiffness = stiffness;
            TargetDegrees = targetDegrees;
        }

        public bool Holding => Stiffness != 0;
    }

    public static class WheelHold
    {
        // Both numbers are proposed until iteration 1 measures how the real
        // TB6612 brake holds the gearmotor.

        /// <summary>The hold's spring, N·m per rad, capped by DriveTwin.ForceLimit.</summary>
        public const double Stiffness = 10.0;

        /// <summary>A wheel told 0 is held once it turns slower than this, in rad/s.</summary>
        public const double BelowRadiansPerSecond = 0.05;

        const double RadiansToDegrees = 180.0 / System.Math.PI;

        /// <summary>
        /// The drive's next stiffness and hold angle, from its current ones, the
        /// commanded rate (rad/s) and the wheel's angle (rad) and speed (rad/s).
        /// </summary>
        public static WheelHoldDrive Next(WheelHoldDrive current, double targetRadiansPerSecond,
                                          double angleRadians, double radiansPerSecond)
        {
            // A turning command lets the wheel go. The old hold angle stays, as
            // nothing reads it until the next stop sets a new one.
            if (targetRadiansPerSecond != 0) return new WheelHoldDrive(0, current.TargetDegrees);
            // Once held, the wheel stays at the angle it stopped at.
            if (current.Holding) return current;
            var stopped = System.Math.Abs(radiansPerSecond) < BelowRadiansPerSecond;
            return new WheelHoldDrive(stopped ? Stiffness : 0, angleRadians * RadiansToDegrees);
        }
    }
}
