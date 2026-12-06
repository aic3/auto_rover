// The bumper twin's state, engine-free. Unity reports contacts as they start
// and end. The twin samples this at its publish rate, and a contact that
// started and ended between two samples still reads as pressed once, so the
// gate runner never misses a brief hit.
//
// A contact is a pair: one rover body and the thing it touches. Two bodies on
// the same wall are two contacts, so the bumper stays pressed until both leave.
using System.Collections.Generic;

namespace TwinRover.Sim.Core.Sensors
{
    public sealed class BumperSettings
    {
        /// <summary>Messages per second. A hit between two messages still reads as one press.</summary>
        public double RateHz = 20;

        public static BumperSettings FromSpec(SensorSpec spec)
        {
            var s = new BumperSettings { RateHz = spec.Param("rate_hz", 20.0) };
            // PeriodicSchedule would refuse an infinite rate too, but without naming the sensor.
            if (!(s.RateHz > 0) || double.IsInfinity(s.RateHz))
                throw new ProfileException($"sensors.{spec.Name}.params.rate_hz: must be above 0 and finite, got {s.RateHz}");
            return s;
        }
    }

    public sealed class ContactLatch
    {
        readonly HashSet<(int body, int other)> touching = new HashSet<(int, int)>();
        bool hitSinceSample;

        /// <summary>The rover body <paramref name="body"/> has started touching <paramref name="other"/>.</summary>
        public void Begin(int body, int other)
        {
            touching.Add((body, other));
            hitSinceSample = true;
        }

        public void End(int body, int other) => touching.Remove((body, other));

        public bool Touching => touching.Count > 0;

        /// <summary>Pressed if anything touches now or touched since the last sample.</summary>
        public bool Sample()
        {
            var pressed = hitSinceSample || touching.Count > 0;
            hitSinceSample = false;
            return pressed;
        }
    }
}
