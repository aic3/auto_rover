// The ground of a course with hills, as a grid of triangles that the world
// builder turns into a Unity mesh and mesh collider (issue 43). Engine-free,
// so it's tested with dotnet. A flat course keeps its box floor instead.
//
// The grid covers the course bounds plus `margin` on every side, with a vertex
// every `step` meters or less, at Course.GroundHeight. Vertices are in the
// course frame (ROS: x forward, y left, z up). Each triangle winds
// counterclockwise seen from above, so its normal points up in ROS. Converting
// to Unity's left-handed axes flips that, so the world builder takes
// UnityTriangles, with each triangle's order reversed, to keep the faces up.
using System;
using System.Collections.Generic;

namespace TwinRover.Sim.Core.World
{
    public sealed class TerrainMesh
    {
        /// <summary>The most vertices along each side, so a 100 m course stays near 250 x 250.</summary>
        public const int MaxVerticesPerSide = 251;

        public readonly Vector3d[] Vertices;
        /// <summary>Three vertex indices per triangle.</summary>
        public readonly int[] Triangles;
        public readonly int Columns, Rows;

        TerrainMesh(Vector3d[] vertices, int[] triangles, int columns, int rows)
        {
            Vertices = vertices; Triangles = triangles; Columns = columns; Rows = rows;
        }

        public static TerrainMesh Build(Course course, double margin, double step)
        {
            if (!(margin >= 0) || double.IsInfinity(margin)) throw new ArgumentOutOfRangeException(nameof(margin));
            if (!(step > 0) || double.IsInfinity(step)) throw new ArgumentOutOfRangeException(nameof(step));
            double x0 = course.MinX - margin, y0 = course.MinY - margin;
            double width = course.MaxX - course.MinX + 2 * margin, depth = course.MaxY - course.MinY + 2 * margin;
            var columns = Math.Min(MaxVerticesPerSide, (int)Math.Ceiling(width / step) + 1);
            var rows = Math.Min(MaxVerticesPerSide, (int)Math.Ceiling(depth / step) + 1);
            var vertices = new Vector3d[columns * rows];
            for (var r = 0; r < rows; r++)
            for (var c = 0; c < columns; c++)
            {
                var x = x0 + width * c / (columns - 1);
                var y = y0 + depth * r / (rows - 1);
                vertices[r * columns + c] = new Vector3d(x, y, course.GroundHeight(x, y));
            }
            var triangles = new List<int>(6 * (columns - 1) * (rows - 1));
            for (var r = 0; r < rows - 1; r++)
            for (var c = 0; c < columns - 1; c++)
            {
                int a = r * columns + c, b = a + 1, d = a + columns, e = d + 1;
                // a-b is along +x and a-d along +y, so a, b, e and a, e, d are counterclockwise from above.
                triangles.AddRange(new[] { a, b, e, a, e, d });
            }
            return new TerrainMesh(vertices, triangles.ToArray(), columns, rows);
        }

        /// <summary>Triangles for the vertices converted to Unity's axes: each one's last two indices swapped, so it still faces up.</summary>
        public int[] UnityTriangles()
        {
            var reversed = new int[Triangles.Length];
            for (var t = 0; t < reversed.Length; t += 3)
            {
                reversed[t] = Triangles[t];
                reversed[t + 1] = Triangles[t + 2];
                reversed[t + 2] = Triangles[t + 1];
            }
            return reversed;
        }
    }
}
