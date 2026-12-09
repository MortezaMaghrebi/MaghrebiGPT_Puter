"""Generate closed binary STL meshes from bounded millimetre dimensions."""

import math
import re
import struct
from collections import Counter


def read_faces(data: bytes):
    """Read binary or ASCII STL vertices, ignoring untrusted stored normals."""
    if len(data) >= 84 and len(data) == 84 + 50 * struct.unpack_from("<I", data, 80)[0]:
        for row in struct.iter_unpack("<12fH", memoryview(data)[84:]):
            yield row[3:12]
        return

    if not data.lstrip().startswith(b"solid"):
        raise ValueError("Invalid STL header.")
    for facet in re.finditer(rb"\bfacet\b(.*?)\bendfacet\b", data, re.DOTALL):
        vertices = re.findall(rb"\bvertex\s+(\S+)\s+(\S+)\s+(\S+)", facet[1])
        if len(vertices) != 3:
            raise ValueError("Invalid STL facet.")
        yield tuple(float(value) for vertex in vertices for value in vertex)


def inspect(data: bytes) -> str:
    low, high = [math.inf] * 3, [-math.inf] * 3
    count = 0
    for face in read_faces(data):
        count += 1
        for i, value in enumerate(face):
            if not math.isfinite(value):
                raise ValueError("STL coordinates must be finite.")
            axis = i % 3
            low[axis] = min(low[axis], value)
            high[axis] = max(high[axis], value)
    if not count:
        raise ValueError("STL has no triangles.")
    size = ", ".join(f"{end - start:.6g}" for start, end in zip(low, high))
    return f"STL: {count} triangles; XYZ extents: {size}. STL has no stored units."


def build_mesh(mesh: dict) -> bytes:
    vertices, faces = mesh.get("vertices"), mesh.get("faces")
    if not isinstance(vertices, list) or not 4 <= len(vertices) <= 100_000:
        raise ValueError("Provide 4–100000 XYZ vertices.")
    if not isinstance(faces, list) or not 4 <= len(faces) <= 200_000:
        raise ValueError("Provide 4–200000 triangular faces.")
    points = []
    for point in vertices:
        if not isinstance(point, list) or len(point) != 3 or any(
            type(value) not in (int, float) or not -1e20 <= value <= 1e20 for value in point
        ):
            raise ValueError("Each vertex must have three finite coordinates within ±1e20.")
        points.append(struct.unpack("<3f", struct.pack("<3f", *point)))
    edges = Counter()
    triangles = bytearray()
    for face in faces:
        if not isinstance(face, list) or len(face) != 3 or any(
            type(index) is not int or not 0 <= index < len(points) for index in face
        ):
            raise ValueError("Each face must have three zero-based vertex indices.")
        a, b, c = (points[index] for index in face)
        triangles.extend(pack_triangle(a, b, c))
        edges.update(((a, b), (b, c), (c, a)))
    if any(count != 1 or edges[b, a] != 1 for (a, b), count in edges.items()):
        raise ValueError("Mesh edges must be closed with consistent face winding.")
    return header(triangles) + triangles


def pack_triangle(a, b, c):
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    normal = (u[1]*v[2] - u[2]*v[1], u[2]*v[0] - u[0]*v[2], u[0]*v[1] - u[1]*v[0])
    length = math.hypot(*normal)
    if not length:
        raise ValueError("Mesh contains a degenerate triangle.")
    return struct.pack("<12fH", *(n / length for n in normal), *a, *b, *c, 0)


def header(triangles):
    return struct.pack("<80sI", b"Generated STL", len(triangles) // 50)


def build(args: dict) -> bytes:
    if "profiles" in args:
        return build_loft(args["profiles"], args.get("segments", 96))
    if "mesh" in args:
        if not isinstance(args["mesh"], dict):
            raise ValueError("mesh must contain vertices and faces.")
        return build_mesh(args["mesh"])
    def dimension(name):
        value = args.get(name)
        if type(value) not in (int, float) or not 0.001 <= value <= 100_000:
            raise ValueError(f"{name} must be 0.001–100000 mm.")
        return value

    shape = args.get("shape")
    height = dimension("height")
    inner = None
    if shape == "box":
        x, y = dimension("width") / 2, dimension("depth") / 2
        outer = [(-x, -y), (x, -y), (x, y), (-x, y)]
    elif shape in ("cylinder", "tube"):
        radius = dimension("diameter") / 2
        segments = args.get("segments", 64)
        if type(segments) is not int or not 12 <= segments <= 256:
            raise ValueError("segments must be an integer from 12 to 256.")
        circle = [(math.cos(i * math.tau / segments), math.sin(i * math.tau / segments))
                  for i in range(segments)]
        outer = [(x * radius, y * radius) for x, y in circle]
        if shape == "tube":
            bore = dimension("innerDiameter") / 2
            if radius - bore < 0.001:
                raise ValueError("Tube wall thickness must be at least 0.001 mm.")
            inner = [(x * bore, y * bore) for x, y in circle]
    else:
        raise ValueError("Supported shapes: box, cylinder, tube.")

    triangles = bytearray()

    def triangle(a, b, c):
        triangles.extend(pack_triangle(a, b, c))

    def quad(a, b, c, d):
        triangle(a, b, c)
        triangle(a, c, d)

    for i, p in enumerate(outer):
        j = (i + 1) % len(outer)
        q = outer[j]
        a, b, c, d = (*p, 0), (*q, 0), (*q, height), (*p, height)
        quad(a, b, c, d)
        if inner is None:
            triangle(b, a, (0, 0, 0))
            triangle(d, c, (0, 0, height))
        else:
            p, q = inner[i], inner[j]
            e, f, g, h = (*p, 0), (*q, 0), (*q, height), (*p, height)
            quad(f, e, h, g)
            quad(b, a, e, f)
            quad(d, c, g, h)

    return header(triangles) + triangles


def build_loft(profiles, segments):
    """Join elliptical sections, allowing tapered, offset and twisted solids."""
    if not isinstance(profiles, list) or not 2 <= len(profiles) <= 128:
        raise ValueError("Provide 2–128 loft profiles.")
    if type(segments) is not int or not 12 <= segments <= 256:
        raise ValueError("segments must be an integer from 12 to 256.")
    vertices, faces = [], []
    previous_z = -math.inf
    for profile in profiles:
        if not isinstance(profile, list) or len(profile) != 6 or any(
            type(value) not in (int, float) or not -100_000 <= value <= 100_000 for value in profile
        ):
            raise ValueError("Each profile is [z, x, y, radiusX, radiusY, rotationDegrees].")
        z, x, y, rx, ry, angle = profile
        if z <= previous_z or min(rx, ry) < 0.001:
            raise ValueError("Profile heights must increase and radii must be positive.")
        previous_z = z
        cosine, sine = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        for i in range(segments):
            step = math.tau * i / segments
            u, v = rx * math.cos(step), ry * math.sin(step)
            vertices.append([x + u * cosine - v * sine, y + u * sine + v * cosine, z])
    for base in range(0, len(vertices) - segments, segments):
        for i in range(segments):
            a, b = base + i, base + (i + 1) % segments
            faces.extend([[a, b, b + segments], [a, b + segments, a + segments]])
    top = len(vertices) - segments
    for i in range(1, segments - 1):
        faces.extend([[0, i + 1, i], [top, top + i, top + i + 1]])
    return build_mesh({"vertices": vertices, "faces": faces})
