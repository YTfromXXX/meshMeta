import type { MeshMetaLeaf } from "../types/meshmeta.js";

export interface PlyVertex {
  x: number;
  y: number;
  z: number;
  properties: Record<string, number>;
}

/** Parses the vertex element of an ASCII PLY file; binary PLY is not supported. */
export function parseAsciiPlyVertices(contents: string): PlyVertex[] {
  const lines = contents.replace(/^\uFEFF/, "").split(/\r?\n/);
  if (lines[0]?.trim() !== "ply") throw new Error("Input is not a PLY file");
  let format = "";
  let inVertex = false;
  let vertexCount = 0;
  const properties: string[] = [];
  let headerEnd = -1;

  for (let i = 1; i < lines.length; i += 1) {
    const line = lines[i]!.trim();
    if (line === "end_header") { headerEnd = i; break; }
    const tokens = line.split(/\s+/);
    if (tokens[0] === "format") format = tokens[1] ?? "";
    else if (tokens[0] === "element") {
      inVertex = tokens[1] === "vertex";
      if (inVertex) vertexCount = Number(tokens[2]);
    } else if (inVertex && tokens[0] === "property" && tokens[1] !== "list") {
      properties.push(tokens[2]!);
    }
  }
  if (format !== "ascii 1.0") throw new Error("Only ASCII PLY format 1.0 is supported");
  if (headerEnd < 0 || !Number.isSafeInteger(vertexCount) || vertexCount < 0) throw new Error("Invalid PLY vertex header");
  const xIndex = properties.indexOf("x");
  const yIndex = properties.indexOf("y");
  const zIndex = properties.indexOf("z");
  if (xIndex < 0 || yIndex < 0 || zIndex < 0) throw new Error("PLY vertex properties must include x, y, and z");

  const vertices: PlyVertex[] = [];
  for (let i = 0; i < vertexCount; i += 1) {
    const values = (lines[headerEnd + 1 + i] ?? "").trim().split(/\s+/).map(Number);
    if (values.length < properties.length || values.some((value) => !Number.isFinite(value))) {
      throw new Error(`Invalid PLY vertex row ${i + 1}`);
    }
    const propertyValues = Object.fromEntries(properties.map((name, column) => [name, values[column]!]));
    vertices.push({ x: values[xIndex]!, y: values[yIndex]!, z: values[zIndex]!, properties: propertyValues });
  }
  return vertices;
}

export function plyVerticesToLeaves(vertices: PlyVertex[], perspective = "asset-import"): MeshMetaLeaf<PlyVertex>[] {
  return vertices.map((vertex, index) => ({
    id: `vertex-${index}`,
    kind: "ply-vertex",
    payload: vertex,
    perspective
  }));
}
