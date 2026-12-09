// The daylight on the course the scene built, for the sensor twins (issue 43).
// The world builder sets it from the course's sun, and the ToF twin reads it,
// since the two live in assemblies that don't reference each other. 0 means
// indoors, which is also the value with no course in the scene.
namespace TwinRover.Sim.Core.World
{
    public static class Daylight
    {
        /// <summary>The sun on the course, in klux.</summary>
        public static double Klux { get; set; }
    }
}
