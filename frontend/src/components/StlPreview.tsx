import { useEffect, useRef, useState } from 'react';

type Point = [number, number, number];

export function StlPreview({ url }: { url: string }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [status, setStatus] = useState('در حال بارگیری…');

  useEffect(() => {
    const request = new AbortController();
    async function draw() {
      const response = await fetch(url, { signal: request.signal });
      if (!response.ok) throw new Error();
      const buffer = await response.arrayBuffer();
      const data = new DataView(buffer);
      const binaryCount = buffer.byteLength >= 84 ? data.getUint32(80, true) : 0;
      const binary = buffer.byteLength === 84 + 50 * binaryCount;
      const ascii = binary ? [] : [...new TextDecoder().decode(buffer).matchAll(
        /\bvertex\s+(\S+)\s+(\S+)\s+(\S+)/g,
      )];
      const count = binary ? binaryCount : ascii.length / 3;
      if (!Number.isInteger(count) || count < 1) throw new Error();
      const stride = Math.ceil(count / 24000);
      const faces = Array.from({ length: Math.ceil(count / stride) }, (_, index) => {
        const face = index * stride;
        const start = 84 + face * 50;
        const vertices = Array.from({ length: 3 }, (_, vertex): Point => {
          if (!binary) {
            const [, x, y, z] = ascii[face * 3 + vertex];
            return [Number(x), Number(y), Number(z)];
          }
          const offset = start + 12 + vertex * 12;
          return [data.getFloat32(offset, true), data.getFloat32(offset + 4, true),
            data.getFloat32(offset + 8, true)];
        });
        const points = vertices.map(([x, y, z]): Point => {
          return [0.866 * x - 0.5 * y, 0.25 * x + 0.433 * y - 0.866 * z,
            0.433 * x + 0.75 * y + 0.5 * z];
        });
        const [a, b, c] = vertices;
        const u = b.map((value, i) => value - a[i]);
        const v = c.map((value, i) => value - a[i]);
        const nx = u[1] * v[2] - u[2] * v[1];
        const ny = u[2] * v[0] - u[0] * v[2];
        const nz = u[0] * v[1] - u[1] * v[0];
        const light = (0.35 * nx + 0.45 * ny + 0.7 * nz) / (Math.hypot(nx, ny, nz) || 1);
        return { points, light, depth: points.reduce((sum, point) => sum + point[2], 0) };
      });
      const points = faces.flatMap((face) => face.points);
      const xs = points.map(([x]) => x);
      const ys = points.map(([, y]) => y);
      const left = Math.min(...xs), right = Math.max(...xs);
      const top = Math.min(...ys), bottom = Math.max(...ys);
      if (![left, right, top, bottom].every(Number.isFinite)) throw new Error();
      const context = canvas.current?.getContext('2d');
      if (request.signal.aborted || !context) return;
      const { width, height } = context.canvas;
      const scale = Math.min((width - 48) / (right - left), (height - 48) / (bottom - top));
      for (const { points, light } of faces.sort((a, b) => a.depth - b.depth)) {
        context.beginPath();
        points.forEach(([x, y], i) => {
          const px = width / 2 + (x - (left + right) / 2) * scale;
          const py = height / 2 + (y - (top + bottom) / 2) * scale;
          if (i === 0) context.moveTo(px, py);
          else context.lineTo(px, py);
        });
        context.closePath();
        context.fillStyle = `hsl(220 62% ${45 + 23 * light}%)`;
        context.strokeStyle = context.fillStyle;
        context.stroke();
        context.fill();
      }
      setStatus('');
    }
    void draw().catch(() => {
      if (!request.signal.aborted) setStatus('پیش‌نمایش بارگیری نشد.');
    });
    return () => request.abort();
  }, [url]);

  return (
    <div className="bg-slate-100 dark:bg-slate-950">
      {status && <p role="status" className="p-3 text-xs">{status}</p>}
      <canvas ref={canvas} width={480} height={260} hidden={!!status}
        aria-label="نمای سه‌بعدی مدل STL" className="h-auto w-full" />
    </div>
  );
}
