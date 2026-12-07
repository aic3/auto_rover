// Scratch diagnostic for PR 119, not for main: sweeps the wheel force limit.
using System.Collections;
using System.Linq;
using NUnit.Framework;
using TwinRover.Sim.Core;
using TwinRover.Sim.Robot;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace TwinRover.Sim.SmokeTests
{
    public sealed class ForceSweep
    {
        static readonly float[] Limits = { 0.4f, 0.3f, 0.25f, 0.2f, 0.15f, 0.1f };

        [UnityTest]
        public IEnumerator Sweep()
        {
            var report = new System.Text.StringBuilder("\n");
            var first = true;
            foreach (var limit in Limits)
            {
                yield return SceneManager.LoadSceneAsync("Course", LoadSceneMode.Single);
                yield return new WaitForFixedUpdate();
                var rig = Object.FindAnyObjectByType<RoverRig>();
                var drive = rig.GetComponent<DriveTwin>();
                var bodies = rig.GetComponentsInChildren<ArticulationBody>();
                var root = bodies.First(b => b.isRoot);
                foreach (var b in bodies)
                    if (b.name.EndsWith("_wheel")) { var d = b.xDrive; d.forceLimit = limit; b.xDrive = d; }
                yield return new WaitForSeconds(3f);
                if (first)
                {
                    first = false;
                    foreach (var b in bodies)
                        report.AppendLine($"body {b.name} mass {b.mass:F3} com local {b.centerOfMass} world y {b.worldCenterOfMass.y:F3} autoCoM {b.automaticCenterOfMass} jointFriction {b.jointFriction:F3}");
                    report.AppendLine($"root y {root.transform.position.y:F3}");
                }

                // Straight 0.5 m/s, time the last 1 s of 3 s.
                Vector3 from = default;
                for (var t = 0f; t < 3f; t += Time.fixedDeltaTime)
                {
                    if (t < 2f) from = root.transform.position;
                    drive.Command(0.5, 0);
                    yield return new WaitForFixedUpdate();
                }
                var step = root.transform.position - from; step.y = 0;
                var speed = step.magnitude;
                drive.Command(0, 0);
                yield return new WaitForSeconds(1f);

                // Turn 1.0 rad/s, time the last 2 s of 3 s.
                var yaw = 0f; var heading = Flat(root.transform.forward);
                for (var t = 0f; t < 3f; t += Time.fixedDeltaTime)
                {
                    drive.Command(0, 1.0);
                    yield return new WaitForFixedUpdate();
                    var now = Flat(root.transform.forward);
                    if (t >= 1f) yaw += Mathf.Abs(Vector3.SignedAngle(heading, now, Vector3.up)) * Mathf.Deg2Rad;
                    heading = now;
                }
                drive.Command(0, 0);
                yield return new WaitForSeconds(1f);

                // Wall 0.30 m ahead, push 0.3 m/s for 4 s.
                var baseLink = rig.FindLink("base_link");
                var forward = Flat(baseLink.TransformDirection(new Vector3d(1, 0, 0).ToUnity())).normalized;
                var start = root.transform.position;
                var wall = GameObject.CreatePrimitive(PrimitiveType.Cube);
                wall.transform.localScale = new Vector3(0.8f, 0.3f, 0.1f);
                wall.transform.SetPositionAndRotation(new Vector3(start.x, 0.15f, start.z) + forward * 0.35f, Quaternion.LookRotation(forward, Vector3.up));
                var minUp = 1f; var firstLow = -1f;
                for (var t = 0f; t < 4f; t += Time.fixedDeltaTime)
                {
                    drive.Command(0.3, 0);
                    yield return new WaitForFixedUpdate();
                    var up = Vector3.Dot(root.transform.up, Vector3.up);
                    if (up < 0.95f && firstLow < 0) firstLow = t;
                    minUp = Mathf.Min(minUp, up);
                }
                var travel = Vector3.Dot(root.transform.position - start, forward);
                report.AppendLine($"limit {limit:F2} N·m: straight {speed:F3} m/s, turn {yaw / 2f:F2} rad/s, wall travel {travel:F3} m, min up {minUp:F2}, first below 0.95 at {firstLow:F2} s");
            }
            Assert.Fail(report.ToString());
        }

        static Vector3 Flat(Vector3 v) { v.y = 0; return v; }
    }
}
