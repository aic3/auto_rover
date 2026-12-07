// Builds a seeded test course in the scene and puts the rover on its start
// pose. The course frame sits at Unity's origin, so the ground truth is the
// rover's Unity pose converted with UnityFrames. One per scene.
//
// By default it reads <courseFolder>/<courseName>.json, with courseFolder
// relative to the Unity project folder (unity/TwinRoverSim), so the sim
// always uses the courses committed in ros2_ws. Set courseAsset to use a
// TextAsset instead. CourseOverride picks another course for every
// WorldBuilder, so CI's gate run can drive each course in the one scene.
using System.IO;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.World;
using TwinRover.Sim.Robot;
using UnityEngine;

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

        public Course Course { get; private set; }

        /// <summary>When set, every WorldBuilder reads this course from courseFolder instead of its own course. Set it before the scene loads, and set it back to null after.</summary>
        public static string CourseOverride;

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
            BuildFloor(root);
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
            Place(rover, Course.Start);
            rover.gameObject.AddComponent<GroundTruthTwin>();
        }

        string CoursePath()
        {
            var project = Path.GetDirectoryName(Application.dataPath);
            return Path.GetFullPath(Path.Combine(project, courseFolder, courseName + ".json"));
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

        static void Place(RoverRig rig, Pose2d start)
        {
            var position = new Vector3d(start.X, start.Y, 0.01).ToUnity();   // 1 cm up, so the wheels settle onto the floor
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
