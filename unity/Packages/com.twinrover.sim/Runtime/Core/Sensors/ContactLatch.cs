// The bumper twin's state, engine-free. Unity reports contacts as they start
// and end. The twin samples this at its publish rate, and a contact that
// started and ended between two samples still reads as pressed once, so the
// gate runner never misses a brief hit.
using System.Collections.Generic;

namespace TwinRover.Sim.Core.Sensors
{
    public sealed class ContactLatch
    {
        readonly HashSet<int> touching = new HashSet<int>();
        bool hitSinceSample;

        /// <summary>A contact with the collider whose id is given has started.</summary>
        public void Begin(int id)
        {
            touching.Add(id);
            hitSinceSample = true;
        }

        public void End(int id) => touching.Remove(id);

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
