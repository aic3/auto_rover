// Just enough of UnityEngine for the compile check: the members the
// package's Unity code uses, with their signatures from the Unity 6 scripting
// reference. The bodies do nothing, since this only checks that the code
// compiles. When the package uses a new member, add it here with its exact
// signature. RuntimeInitializeOnLoadMethod is here for the connector's messages.
#pragma warning disable CS0067, CS0649, CS1591
using System;
using System.Collections;
using System.Collections.Generic;

namespace UnityEngine
{
    public class Object
    {
        public string name { get; set; }
        public HideFlags hideFlags { get; set; }
        public int GetInstanceID() => 0;
        public static void Destroy(Object obj) { }
        public static void DestroyImmediate(Object obj) { }
        public static T FindAnyObjectByType<T>() where T : Object => null;
        public static T Instantiate<T>(T original) where T : Object => original;
        public static implicit operator bool(Object exists) => !ReferenceEquals(exists, null);
    }

    public class Component : Object
    {
        public GameObject gameObject => null;
        public Transform transform => null;
        public T GetComponent<T>() => default;
        public T[] GetComponentsInChildren<T>() => Array.Empty<T>();
        public T GetComponentInParent<T>() => default;
    }

    // Unity's spelling, which the code must match.  prose-ok
    public class Behaviour : Component { public bool enabled { get; set; } }  // prose-ok
    public class MonoBehaviour : Behaviour { }  // prose-ok

    public sealed class GameObject : Object
    {
        public GameObject(string name) { }
        public Transform transform => null;
        public bool isStatic { get; set; }
        public int layer { get; set; }
        public T AddComponent<T>() where T : Component => null;
        public T GetComponent<T>() => default;
        public static GameObject CreatePrimitive(PrimitiveType type) => null;
    }

    public class Transform : Component, IEnumerable
    {
        protected Transform() { }   // as in Unity, so `new Transform()` fails here too
        public Vector3 position { get; set; }
        public Quaternion rotation { get; set; }
        public Vector3 localScale { get; set; }
        public void SetParent(Transform parent, bool worldPositionStays) { }
        public void SetPositionAndRotation(Vector3 position, Quaternion rotation) { }
        public Transform Find(string n) => null;
        public Vector3 TransformDirection(Vector3 direction) => direction;
        public bool IsChildOf(Transform parent) => false;
        public Transform root => null;
        public IEnumerator GetEnumerator() => ((IEnumerable)Array.Empty<Transform>()).GetEnumerator();
    }

    public struct Vector3
    {
        public float x, y, z;
        public Vector3(float x, float y, float z) { this.x = x; this.y = y; this.z = z; }
    }

    public struct Quaternion
    {
        public float x, y, z, w;
        public Quaternion(float x, float y, float z, float w) { this.x = x; this.y = y; this.z = z; this.w = w; }
    }

    public static class Mathf
    {
        public const float Rad2Deg = 57.29578f;
        public static float Abs(float f) => Math.Abs(f);
    }

    public static class Time
    {
        public static float time => 0;
        public static double timeAsDouble => 0;
        public static float fixedDeltaTime { get; set; } = 0.02f;
    }

    public static class Debug
    {
        public static void Log(object message) { }
        public static void LogWarning(object message) { }
        public static void LogError(object message) { }
    }

    public static class Application { public static string dataPath => ""; }

    public static class Resources { public static T Load<T>(string path) where T : Object => null; }

    public class TextAsset : Object { public string text => ""; public byte[] bytes => new byte[0]; }

    public enum PrimitiveType { Sphere, Capsule, Cylinder, Cube, Plane, Quad }

    [Flags] public enum HideFlags { None = 0, HideInHierarchy = 1, HideInInspector = 2, DontSaveInEditor = 4, NotEditable = 8 }

    public enum ArticulationDriveType { Force, Acceleration, Target, Velocity }

    public struct ArticulationDrive
    {
        public float stiffness, damping, forceLimit, target, targetVelocity;
        public ArticulationDriveType driveType;
    }

    public enum ArticulationJointType { FixedJoint, PrismaticJoint, RevoluteJoint, SphericalJoint }

    public struct ArticulationReducedSpace
    {
        public int dofCount;
        public float this[int index] { get => 0; set { } }
    }

    public class ArticulationBody : Behaviour  // prose-ok
    {
        public ArticulationDrive xDrive { get; set; }
        public ArticulationReducedSpace jointPosition { get; set; }
        public ArticulationReducedSpace jointVelocity { get; set; }
        public ArticulationReducedSpace driveForce { get; set; }
        public float sleepThreshold { get; set; }
        public int solverIterations { get; set; }
        public int solverVelocityIterations { get; set; }
        public ArticulationJointType jointType { get; set; }
        public bool isRoot => false;
        public void TeleportRoot(Vector3 position, Quaternion rotation) { }
    }

    public class Collider : Component { public bool enabled { get; set; } }
    public class SphereCollider : Collider { public float radius { get; set; } }
    public class CapsuleCollider : Collider { }
    public class MeshCollider : Collider
    {
        public bool convex { get; set; }
        public Mesh sharedMesh { get; set; }
    }

    public sealed class Mesh : Object
    {
        public Rendering.IndexFormat indexFormat { get; set; }
        public Vector3[] vertices { get; set; }
        public int[] triangles { get; set; }
        public void RecalculateNormals() { }
        public void RecalculateBounds() { }
    }

    public sealed class MeshFilter : Component { public Mesh sharedMesh { get; set; } }
    public class Material : Object { }
    public class Renderer : Component { public Material sharedMaterial { get; set; } }
    public sealed class MeshRenderer : Renderer { }

    public struct ContactPoint { public Vector3 normal => default; }

    public class Collision
    {
        public Collider collider => null;
        public int contactCount => 0;
        public ContactPoint GetContact(int index) => default;
    }

    public struct RaycastHit
    {
        public float distance { get; set; }
        public Collider collider => null;
    }

    public struct LayerMask
    {
        public static implicit operator int(LayerMask mask) => 0;
        public static implicit operator LayerMask(int intVal) => default;
    }

    public static class Physics
    {
        public const int DefaultRaycastLayers = -5;
        public const int IgnoreRaycastLayer = 4;
        public static Vector3 gravity { get; set; } = new Vector3(0, -9.81f, 0);
        public static bool Raycast(Vector3 origin, Vector3 direction, out RaycastHit hitInfo, float maxDistance, int layerMask)
        {
            hitInfo = default;
            return false;
        }
        public static int RaycastNonAlloc(Vector3 origin, Vector3 direction, RaycastHit[] results, float maxDistance, int layerMask) => 0;
    }

    public class MissingComponentException : Exception { public MissingComponentException(string message) : base(message) { } }

    [AttributeUsage(AttributeTargets.Field)] public sealed class TooltipAttribute : Attribute { public TooltipAttribute(string tooltip) { } }
    [AttributeUsage(AttributeTargets.Class, AllowMultiple = true)] public sealed class RequireComponent : Attribute { public RequireComponent(Type requiredComponent) { } }
    [AttributeUsage(AttributeTargets.Class)] public sealed class DefaultExecutionOrder : Attribute { public DefaultExecutionOrder(int order) { } }

    public enum RuntimeInitializeLoadType { AfterSceneLoad, BeforeSceneLoad, AfterAssembliesLoaded, BeforeSplashScreen, SubsystemRegistration }
    [AttributeUsage(AttributeTargets.Method)]
    public sealed class RuntimeInitializeOnLoadMethodAttribute : Attribute
    {
        public RuntimeInitializeOnLoadMethodAttribute() { }
        public RuntimeInitializeOnLoadMethodAttribute(RuntimeInitializeLoadType loadType) { }
    }
}

namespace UnityEngine.Rendering
{
    public enum IndexFormat { UInt16, UInt32 }
}
