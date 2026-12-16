// A robot profile as the Python loader resolves it (ADR 0003). The JSON files
// in Resources/TwinRover/Profiles are generated from the YAML profiles with
//   python3 -m twinrover_description.profile profiles --unity <dir>
// and a test in twinrover_description checks that they're current, so twins
// never read a YAML profile or resolve a variant themselves.
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using Newtonsoft.Json.Serialization;

namespace TwinRover.Sim.Core
{
    public sealed class RobotProfile
    {
        public const int SupportedSchema = 1;

        public int SchemaVersion;
        public string Name;
        public string Namespace;
        public string Environment;
        public int Iteration;
        public GeometrySpec Geometry;
        public MassSpec Mass;
        public DriveSpec Drive;
        public Dictionary<string, SensorSpec> Sensors = new Dictionary<string, SensorSpec>();
        /// <summary>The names the Python loader lists as enabled, in its order.</summary>
        [JsonProperty("enabled_sensors")] public List<string> EnabledSensorNames = new List<string>();

        /// <summary>The sensors with enabled: true, as the Python loader lists them.</summary>
        [JsonIgnore]
        public IEnumerable<KeyValuePair<string, SensorSpec>> EnabledSensors =>
            EnabledSensorNames.Select(name => new KeyValuePair<string, SensorSpec>(name, Sensor(name)));

        public SensorSpec Sensor(string name) =>
            Sensors.TryGetValue(name, out var spec) ? spec : throw new ProfileException($"{Name}: no sensor {name}");

        /// <summary>
        /// The radius of the circle around base_link that holds the whole
        /// footprint, in meters, as footprint() in profile.py: the tub or the
        /// tires, whichever reaches further, each way.
        /// </summary>
        [JsonIgnore]
        public double FootprintRadius
        {
            get
            {
                var g = Geometry ?? throw new ProfileException($"{Name}: no geometry");
                var length = System.Math.Max(g.Tub?.Length ?? 0, g.Wheelbase + 2 * g.WheelRadius);
                var width = System.Math.Max(g.Tub?.Width ?? 0, g.Track + g.WheelWidth);
                return System.Math.Sqrt(length * length / 4 + width * width / 4);
            }
        }

        // What the URDF is built from: the geometry, the masses, and where each
        // enabled sensor sits. Kept as JSON from the file, so SameBody compares
        // every key, including ones this class doesn't read.
        [JsonIgnore] JObject body;

        /// <summary>
        /// True if the other profile builds the same URDF body, so a scene's
        /// imported rover can run it. A fleet clones one body for every rover
        /// (issue 38), so only rovers with the same body can share a scene.
        /// </summary>
        public bool SameBody(RobotProfile other) => JToken.DeepEquals(body, other.body);

        /// <summary>The topic a sensor publishes on, resolved under this rover's namespace.</summary>
        public string TopicFor(string sensor) => RosNames.Resolve(Namespace, Sensor(sensor).Topic);

        static readonly JsonSerializerSettings Settings = new JsonSerializerSettings
        {
            ContractResolver = new DefaultContractResolver { NamingStrategy = new SnakeCaseNamingStrategy() },
            MissingMemberHandling = MissingMemberHandling.Ignore,
        };

        public static RobotProfile FromJson(string json)
        {
            // Check the version before the typed read, so a newer layout gets a clear error.
            JObject raw;
            try { raw = JObject.Parse(json); }
            catch (JsonReaderException e) { throw new ProfileException("not a JSON profile: " + e.Message); }
            var label = raw["name"]?.Type == JTokenType.String ? (string)raw["name"] : "profile";
            // Only a whole number counts: 1.0, "1" and 0.6 are not schema 1.
            var version = raw["schema_version"];
            // An integer too big for a long is a BigInteger here, so compare without casting.
            if (version == null || version.Type != JTokenType.Integer || !(((JValue)version).Value is long v) || v != SupportedSchema)
                throw new ProfileException($"{label}: schema_version {version?.ToString(Formatting.None) ?? "missing"}, expected {SupportedSchema}");

            RobotProfile profile;
            try { profile = raw.ToObject<RobotProfile>(JsonSerializer.Create(Settings)); }
            catch (System.Exception e) when (e is JsonException || e is System.ArgumentException || e is System.FormatException)
            {
                throw new ProfileException($"{label}: {e.Message}");
            }
            profile.Sensors ??= new Dictionary<string, SensorSpec>();
            profile.EnabledSensorNames ??= new List<string>();
            foreach (var entry in profile.Sensors)
            {
                if (entry.Value == null) throw new ProfileException($"{label}: sensor {entry.Key} is null");
                entry.Value.Name = entry.Key;
            }

            // The loader's list gives the order. It must name exactly the enabled sensors.
            var enabled = profile.Sensors.Where(s => s.Value.Enabled).Select(s => s.Key);
            var listed = new HashSet<string>(profile.EnabledSensorNames);
            if (listed.Count != profile.EnabledSensorNames.Count || !listed.SetEquals(enabled))
                throw new ProfileException($"{label}: enabled_sensors [{string.Join(", ", profile.EnabledSensorNames)}] " +
                                           $"doesn't match the sensors with enabled: true [{string.Join(", ", enabled.OrderBy(n => n, System.StringComparer.Ordinal))}]");
            // Checked above: every listed sensor is an object in "sensors".
            var mounts = new JObject();
            foreach (var name in profile.EnabledSensorNames)
            {
                var sensor = (JObject)raw["sensors"][name];
                mounts[name] = new JObject { ["type"] = sensor["type"], ["parent"] = sensor["parent"],
                                             ["xyz"] = sensor["xyz"], ["rpy"] = sensor["rpy"] };
            }
            profile.body = new JObject { ["geometry"] = raw["geometry"]?.DeepClone(), ["mass"] = raw["mass"]?.DeepClone(), ["sensors"] = mounts };
            return profile;
        }
    }

    public sealed class GeometrySpec
    {
        public double WheelRadius, WheelWidth, Wheelbase, Track, GroundClearance;
        public TubSpec Tub;
    }

    public sealed class TubSpec
    {
        public double Length, Width, Height;
    }

    public sealed class MassSpec
    {
        public double Body, Wheel;
    }

    public sealed class DriveSpec
    {
        public string Type;
        public double MaxSpeed, MaxYawRate, MaxWheelSpeed;
        /// <summary>Seconds without a usable wheel command before the wheels stop, like the ESP32 watchdog.</summary>
        public double CmdTimeoutS;
        /// <summary>Encoder counts per wheel turn, or null until iteration 1 picks the gearmotor.</summary>
        public double? EncoderCountsPerWheelRev;
    }

    public sealed class SensorSpec
    {
        /// <summary>The sensor's key in the profile, such as lidar. Set by FromJson.</summary>
        [JsonIgnore] public string Name;
        public string Type;
        public string Model;
        /// <summary>Like the Python loader, a sensor without an enabled key is enabled.</summary>
        public bool Enabled = true;
        public string Parent;
        public double[] Xyz = { 0, 0, 0 };
        public double[] Rpy = { 0, 0, 0 };
        public string Topic;
        /// <summary>The sensor's params as the profile gives them. Each twin reads its own keys.</summary>
        public JObject Params = new JObject();

        /// <summary>
        /// params.key as T, or fallback when the profile leaves it out or sets it to null.
        /// A scalar T is checked: a fraction for an integer type, a number outside an
        /// enum, or a value that doesn't fit is a ProfileException naming the key.
        /// Elements of an array or list T aren't checked for fractions.
        /// </summary>
        public T Param<T>(string key, T fallback)
        {
            var token = Params[key];
            if (token == null || token.Type == JTokenType.Null) return fallback;
            var type = System.Nullable.GetUnderlyingType(typeof(T)) ?? typeof(T);
            // ToObject would round 12.7 to 13 for an int without a word.
            if (token.Type == JTokenType.Float && IsInteger(type) && (double)token % 1 != 0)
                throw new ProfileException($"sensors.{Name}.params.{key}: {token} isn't a whole number");
            T value;
            try { value = token.ToObject<T>(); }
            catch (System.Exception e) when (!(e is ProfileException))
            {
                throw new ProfileException($"sensors.{Name}.params.{key}: can't read {token} as {type.Name}");
            }
            if (type.IsEnum && value != null && !System.Enum.IsDefined(type, value))
                throw new ProfileException($"sensors.{Name}.params.{key}: {token} isn't a {type.Name}");
            return value;
        }

        static bool IsInteger(System.Type t) =>
            t == typeof(int) || t == typeof(long) || t == typeof(short) || t == typeof(sbyte) ||
            t == typeof(uint) || t == typeof(ulong) || t == typeof(ushort) || t == typeof(byte);
    }

    public sealed class ProfileException : System.Exception
    {
        public ProfileException(string message) : base(message) { }
    }
}
