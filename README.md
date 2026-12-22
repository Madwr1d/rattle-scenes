# rattle-scenes

Small test scenes rendered with the ray tracer example of [Rattle](https://github.com/anthropics/rattle) (research preview, Apache-2.0), on a free GitHub Actions runner.

- `scenes/`: scene descriptions
- `tools/`: plain Python that packs a scene for the ray tracer and converts its output to PNG
- `.github/workflows/render.yml`: builds the ray tracer at a fixed upstream commit with an unofficial community-built compiler (fixed SHA-256, not built or signed by the Rattle project) and renders the scenes. The job has read-only access and no secrets

Rattle computes the pixels. The scene files and the PNG conversion are ordinary JSON and Python. An independent test, not affiliated with the Rattle project.
