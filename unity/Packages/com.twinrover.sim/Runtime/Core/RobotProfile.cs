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

        /// <summary>The sensors with enabled: true, by name, in name order.</summary>
        public IEnumerable<KeyValuePair<string, SensorSpec>> EnabledSensors =>
            Sensors.Where(s => s.Value.Enabled).OrderBy(s => s.Key, System.StringComparer.Ordinal);

        /// <summary>The topic a sensor publishes on, resolved under this rover's namespace.</summary>
        public string TopicFor(string sensor) => RosNames.Resolve(Namespace, Sensors[sensor].Topic);

        static readonly JsonSerializerSettings Settings = new JsonSerializerSettings
        {
            ContractResolver = new DefaultContractResolver { NamingStrategy = new SnakeCaseNamingStrategy() },
            MissingMemberHandling = MissingMemberHandling.Ignore,
        };

        public static RobotProfile FromJson(string json)
        {
            var profile = JsonConvert.DeserializeObject<RobotProfile>(json, Settings);
            if (profile == null) throw new ProfileException("empty profile");
            if (profile.SchemaVersion != SupportedSchema)
                throw new ProfileException($"{profile.Name}: schema_version {profile.SchemaVersion}, expected {SupportedSchema}");
            return profile;
        }
    }

    public sealed class GeometrySpec
    {
        public double WheelRadius, WheelWidth, Wheelbase, Track, GroundClearance;
    }

    public sealed class MassSpec
    {
        public double Body, Wheel;
    }

    public sealed class DriveSpec
    {
        public string Type;
        public double MaxSpeed, MaxYawRate;
    }

    public sealed class SensorSpec
    {
        public string Type;
        public string Model;
        public bool Enabled;
        public string Parent;
        public double[] Xyz = { 0, 0, 0 };
        public double[] Rpy = { 0, 0, 0 };
        public string Topic;
        /// <summary>The sensor's params as the profile gives them. Each twin reads its own keys.</summary>
        public JObject Params = new JObject();

        /// <summary>params.key as T, or fallback when the profile leaves it out or sets it to null.</summary>
        public T Param<T>(string key, T fallback)
        {
            var token = Params[key];
            return token == null || token.Type == JTokenType.Null ? fallback : token.ToObject<T>();
        }
    }

    public sealed class ProfileException : System.Exception
    {
        public ProfileException(string message) : base(message) { }
    }
}
