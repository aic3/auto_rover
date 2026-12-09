// Adds the extra rovers of a fleet to a scene that has one rover (issue 38).
// Each extra rover is a clone of the first, so it has the same body, and it
// loads its own profile, so it gets its own namespace and twin settings. The
// clones start on the spots FleetLayout picks beside or behind the course
// start. WorldBuilder calls this in its Start, before SensorRig adds the
// sensor twins and before the first rover gets its GroundTruthTwin, so a
// clone copies neither and gets its own.
using System;
using System.Collections.Generic;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.World;
using TwinRover.Sim.Robot;
using UnityEngine;
using Object = UnityEngine.Object;

namespace TwinRover.Sim.World
{
    public static class FleetSpawner
    {
        /// <summary>The room between two rovers' footprints, and between a footprint and a solid, in meters. slalom_s1's 1.8 m corridor fits two rovers side by side with 0.1 m, not 0.2 m.</summary>
        public const double Margin = 0.1;

        /// <summary>
        /// Clones `first` once for each profile name, places the clones on the
        /// course, and returns them. Throws before cloning anything if a profile
        /// is missing, has another body than the first rover, or repeats a
        /// namespace, or if the course has no room.
        /// </summary>
        public static List<RoverRig> Spawn(RoverRig first, IReadOnlyList<string> profiles, Course course)
        {
            if (first == null || first.Profile == null) throw new ArgumentException("the first rover has no profile, so there's nothing to clone");
            var loaded = new List<RobotProfile>();
            var namespaces = new HashSet<string> { first.Profile.Namespace };
            foreach (var name in profiles)
            {
                var json = Resources.Load<TextAsset>("TwinRover/Profiles/" + name);
                if (json == null) throw new ArgumentException($"no profile {name} in Resources/TwinRover/Profiles");
                var profile = RobotProfile.FromJson(json.text);
                // A clone keeps the first rover's body, so its profile must describe that body.
                if (!first.Profile.SameBody(profile))
                    throw new ArgumentException($"{name} has another body than {first.Profile.Name} (geometry, mass or sensor mounts), so it can't be a clone of it");
                if (!namespaces.Add(profile.Namespace))
                    throw new ArgumentException($"{name}: namespace {profile.Namespace} is taken by another rover");
                loaded.Add(profile);
            }
            var starts = FleetLayout.Starts(course, profiles.Count + 1, first.Profile.FootprintRadius, Margin);

            var fleet = new List<RoverRig>();
            for (var i = 0; i < loaded.Count; i++)
            {
                RoverRig clone;
                RoverRig.NextProfile = profiles[i];   // the resource name, which RoverRig loads
                try { clone = Object.Instantiate(first); }
                finally { RoverRig.NextProfile = null; }
                clone.name = profiles[i];
                var start = starts[i + 1];
                WorldBuilder.Place(clone, start, course.GroundHeight(start.X, start.Y));
                clone.gameObject.AddComponent<GroundTruthTwin>();
                fleet.Add(clone);
            }
            return fleet;
        }
    }
}
