// Builds a seeded test course in the scene and puts the rover on its start
// pose. The course frame sits at Unity's origin, so the ground truth is the
// rover's Unity pose converted with UnityFrames. One per scene.
//
// By default it reads <courseFolder>/<courseName>.json, with courseFolder
// relative to the Unity project folder (unity/TwinRoverSim), so the sim
// always uses the courses committed in ros2_ws. Set courseAsset to use a
// TextAsset instead. CourseOverride picks another course for every
// WorldBuilder, so CI's gate run can drive each course in the one scene. A
// course that isn't in courseFolder is looked up in the folders beside it,
// one per gate, so the iteration-7 yards load from the same scene.
//
// An outdoor course with hills gets a mesh ground from Core's TerrainMesh in
// place of the box floor, and its sun goes to Daylight for the ToF twin
// (issue 43). Walls and obstacles still stand on z = 0, which the generator
// keeps off the hills.
//
// Profile names in `fleet` add more rovers, cloned from the first one and
// started beside or behind it (FleetSpawner, issue 38). FleetOverride sets
// them for every WorldBuilder, as CourseOverride does for the course.
using System.Collections.Generic;
using System.IO;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.World;
using TwinRover.Sim.Robot;
using UnityEngine;
using UnityEngine.Rendering;

namespace TwinRover.Sim.World
{
    /// <summary>Marks a solid the world builder made, as opposed to the floor. The bumper twin tells the floor by contact normal instead, so it works without a course.</summary>
    public sealed class CourseSolid : MonoBehaviour { }

    [DefaultExecutionOrder(-100)]   // place the rover in Start before other scripts' Start runs
    public sealed class WorldBuilder : MonoBehaviour
    {
        public string courseName = "clutter_s1";
        [Tooltip("Relative to the Unity project folder")]
        public string courseFolder = "../../ros2_ws/src/twinrover_eval/courses/iteration0";
        [Tooltip("If set, used instead of courseFolder/courseName")]
        public TextAsset courseAsset;
        [Tooltip("The rover to place at the start. Found in the scene if left empty")]
        public RoverRig rover;
        [Tooltip("How far the floor runs past the course bounds, in m")]
        public float floorMargin = 1f;
        [Tooltip("The most room between the terrain mesh's vertices, in m")]
        public float terrainStep = 0.1f;
        [Tooltip("Profile names for more rovers, cloned from the first one. Each needs the first rover's body and its own namespace, such as scout beside twinrover_v1")]
        public string[] fleet = new string[0];

        public Course Course { get; private set; }

        /// <summary>The rovers this builder placed: the first one, then the clones. Empty until Start has run.</summary>
        public IReadOnlyList<RoverRig> Fleet => placed;
        readonly List<RoverRig> placed = new List<RoverRig>();

        /// <summary>When set, every WorldBuilder reads this course from courseFolder instead of its own course. Set it before the scene loads, and set it back to null after.</summary>
        public static string CourseOverride;

        /// <summary>When set, every WorldBuilder adds these rovers instead of its own fleet. Set it before the scene loads, and set it back to null after.</summary>
        public static string[] FleetOverride;

        void Awake()
        {
            if (!string.IsNullOrEmpty(CourseOverride))
            {
                courseName = CourseOverride;
                courseAsset = null;
            }
            // Bytes, not text, so Course decodes them as strictly as the gate runner's course.load.
            // File.ReadAllText would turn bad UTF-8 into U+FFFD and also read UTF-16.
            var bytes = courseAsset != null ? courseAsset.bytes : File.ReadAllBytes(CoursePath());
            Course = Course.FromUtf8(bytes);
            var root = new GameObject("Course " + Course.Name).transform;
            if (Course.Hills.Count > 0) BuildTerrain(root);
            else BuildFloor(root);
            Daylight.Klux = Course.SunKlux;
            foreach (var block in Course.Blocks)
                Build(block, root);
        }

        void Start()
        {
            if (Course == null) return;   // Awake threw, and Unity logged the reason
            if (rover == null) rover = FindAnyObjectByType<RoverRig>();
            if (rover == null)
            {
                Debug.LogWarning($"{Course.Name}: no RoverRig in the scene to put at the start");
                return;
            }
            Place(rover, Course.Start, Course.GroundHeight(Course.Start.X, Course.Start.Y));
            placed.Add(rover);
            // Clone before the first rover gets its GroundTruthTwin, so the clones don't copy it.
            // If the spawn throws, the first rover still gets its ground truth (PR 141 review, F3).
            var names = FleetOverride ?? fleet;
            try
            {
                if (names != null && names.Length > 0)
                    placed.AddRange(FleetSpawner.Spawn(rover, names, Course));
            }
            finally { rover.gameObject.AddComponent<GroundTruthTwin>(); }
        }

        void OnDestroy() => Daylight.Klux = 0;

        string CoursePath()
        {
            var project = Path.GetDirectoryName(Application.dataPath);
            var folder = Path.GetFullPath(Path.Combine(project, courseFolder));
            var path = Path.Combine(folder, courseName + ".json");
            if (File.Exists(path)) return path;
            // Another gate's folder, such as courses/iteration7. Course names are
            // unique across gates (test_generate.py checks).
            var gates = Directory.GetParent(folder);
            if (gates != null)
                foreach (var other in Directory.GetDirectories(gates.FullName))
                {
                    var candidate = Path.Combine(other, courseName + ".json");
                    if (File.Exists(candidate)) return candidate;
                }
            return path;   // missing, so ReadAllBytes names the expected file
        }

        void BuildTerrain(Transform root)
        {
            var terrain = TerrainMesh.Build(Course, floorMargin, terrainStep);
            var vertices = new Vector3[terrain.Vertices.Length];
            for (var i = 0; i < vertices.Length; i++) vertices[i] = terrain.Vertices[i].ToUnity();
            // Reversed for Unity's left-handed axes, so the ground faces up (TerrainMesh).
            var triangles = terrain.UnityTriangles();
            var mesh = new Mesh { name = "Terrain " + Course.Name, indexFormat = IndexFormat.UInt32 };
            mesh.vertices = vertices;
            mesh.triangles = triangles;
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();

            var go = new GameObject("Terrain");
            go.transform.SetParent(root, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            // The primitives' default material, so the ground looks like the box floor.
            var probe = GameObject.CreatePrimitive(PrimitiveType.Quad);
            go.AddComponent<MeshRenderer>().sharedMaterial = probe.GetComponent<MeshRenderer>().sharedMaterial;
            DestroyImmediate(probe);   // now, so its collider never meets the rover
            go.AddComponent<MeshCollider>().sharedMesh = mesh;
            go.isStatic = true;
        }

        void BuildFloor(Transform root)
        {
            const double thickness = 0.1;
            var floor = new Block(BlockShape.Box,
                new Vector3d((Course.MinX + Course.MaxX) / 2, (Course.MinY + Course.MaxY) / 2, -thickness / 2),
                new Vector3d(Course.MaxX - Course.MinX + 2 * floorMargin, Course.MaxY - Course.MinY + 2 * floorMargin, thickness), 0);
            Build(floor, root, "Floor", solid: false);
        }

        static GameObject Build(Block block, Transform parent, string name = null, bool solid = true)
        {
            var cylinder = block.Shape == BlockShape.Cylinder;
            var go = GameObject.CreatePrimitive(cylinder ? PrimitiveType.Cylinder : PrimitiveType.Cube);
            go.name = name ?? block.Shape.ToString();
            go.transform.SetParent(parent, false);
            go.transform.SetPositionAndRotation(block.Center.ToUnity(), RosFrames.FromYaw(block.Yaw).ToUnity());
            var scale = block.Size.SizeToUnity();
            if (cylinder) scale.y /= 2;   // Unity's cylinder primitive is 2 m tall
            go.transform.localScale = scale;
            if (cylinder)
            {
                // The primitive's capsule collider rounds off the top, where a lidar could see it.
                Destroy(go.GetComponent<CapsuleCollider>());
                go.AddComponent<MeshCollider>().convex = true;
            }
            go.isStatic = true;
            if (solid) go.AddComponent<CourseSolid>();
            return go;
        }

        internal static void Place(RoverRig rig, Pose2d start, double ground)
        {
            var position = new Vector3d(start.X, start.Y, ground + 0.01).ToUnity();   // 1 cm up, so the wheels settle onto the ground
            var rotation = RosFrames.FromYaw(start.Yaw).ToUnity();
            foreach (var body in rig.GetComponentsInChildren<ArticulationBody>())
                if (body.isRoot)
                {
                    body.TeleportRoot(position, rotation);
                    return;
                }
            rig.transform.SetPositionAndRotation(position, rotation);
        }
    }
}
