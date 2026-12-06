// Where base_footprint is, worked out from base_link. The URDF Importer gives
// base_footprint no ArticulationBody, so its GameObject stays a static parent
// while base_link, the articulation's root, moves (phase C, issue #60). The
// URDF joins them with a fixed joint that puts base_link the wheel radius above
// base_footprint with no rotation (chassis.xacro), so base_footprint is that
// far below base_link, along base_link's own z axis. ROS axes throughout.
namespace TwinRover.Sim.Core.World
{
    public static class GroundTruth
    {
        /// <summary>base_footprint's position for base_link at position with orientation, both in the world frame.</summary>
        public static Vector3d FootprintPosition(Vector3d baseLinkPosition, Quaterniond baseLinkOrientation, double wheelRadius)
        {
            var down = QuaternionMath.Rotate(baseLinkOrientation, new Vector3d(0, 0, -wheelRadius));
            return new Vector3d(baseLinkPosition.X + down.X, baseLinkPosition.Y + down.Y, baseLinkPosition.Z + down.Z);
        }
    }
}
