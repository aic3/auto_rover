// Casts a sensor's ray past its own rover, so the rovers of a fleet see each
// other (issue 38). The scenes put every rover collider on the Ignore Raycast
// layer, which kept a lone rover's lidar and ToF from seeing its own body.
// With two rovers, that also hid each one from the other. So the twins now
// cast on that layer too, and skip the hits on their own rover.
using UnityEngine;

namespace TwinRover.Sim.Sensors
{
    public sealed class RoverRays
    {
        // A ray can cross several of the rover's own colliders (wheels, tub,
        // mast) before it leaves. Unity drops the hits past the buffer's end
        // in no set order, so leave plenty of room.
        readonly RaycastHit[] hits = new RaycastHit[32];
        readonly Transform own;
        readonly int layers;

        /// <param name="ownRover">The root of the rover the sensor is on.</param>
        /// <param name="layers">The layers the sensor sees. Ignore Raycast is added.</param>
        public RoverRays(Transform ownRover, int layers)
        {
            own = ownRover;
            this.layers = layers | Physics.IgnoreRaycastLayer;
        }

        /// <summary>The distance to the nearest hit that isn't on our own rover, or +Inf.</summary>
        public double Cast(Vector3 origin, Vector3 direction, float maxDistance)
        {
            var n = Physics.RaycastNonAlloc(origin, direction, hits, maxDistance, layers);
            var nearest = double.PositiveInfinity;
            for (var i = 0; i < n; i++)
            {
                var collider = hits[i].collider;
                if (collider != null && own != null && collider.transform.IsChildOf(own)) continue;
                if (hits[i].distance < nearest) nearest = hits[i].distance;
            }
            return nearest;
        }
    }
}
