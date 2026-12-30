# Sanity CMS & Blog Integration Reference

Reference for publishing Editorial Paper covers (`mainImage`) and inline diagrams (`_type: "diagram"`) into a Sanity CMS-powered blog (such as Next.js + Portable Text).

---

## 1. Portable Text `diagram` Block Schema

Store every in-article SVG or Mermaid diagram inside `body[]` as `_type: "diagram"`:

```json
{
  "_type": "diagram",
  "_key": "a1b2c3d4e5f6",
  "engine": "svg",
  "code": "<svg viewBox=\"0 0 920 280\" xmlns=\"http://www.w3.org/2000/svg\" role=\"img\" aria-label=\"Descriptive diagram title\">...</svg>",
  "label": "Short caption displayed beneath the figure",
  "alt": "Accessible English description for screen readers and /md export"
}
```

### Field Guidelines
- `_key`: Unique 12-char alphanumeric key per block (used by the renderer to namespace SVG IDs).
- `engine`: `"svg"` (default for all technical diagrams) or `"mermaid"` (simple low-density linear flows only).
- `code`: Validated raw `<svg ...>...</svg>` markup (pass `scripts/validate_svg.py` first) or clean Mermaid definition without inline hex styles.
- `label`: Concise figure caption shown beneath the diagram.
- `alt`: Accessible description used for screen readers and Markdown (`/md`) export fallback.

---

## 2. Cover Image (`post.mainImage`)

- Upload the verified **16:9 static JPG** (`1344×756` or `1200×675`) as a Sanity image asset and attach it to `post.mainImage`.
- Set `mainImage.alt` to a clear English description of the concrete mechanism depicted in the cover (unless the post is explicitly Chinese and Chinese metadata is requested).
- Keep real software UI / IDE / DevTools screenshots as `body[_type == "image"]` raster assets—never convert them to SVG.

---

## 3. Sanitizer & Renderer Contract

Host diagram renderers (e.g., `sanitizeAndScopeSvg()` + Portable Text diagram component) enforce these constraints automatically:

1. **Mandatory `viewBox`**: Lightbox auto-fit reads `viewBox="0 0 W H"` to fit any viewport and power lossless 50%–400% vector zoom & drag-pan. Omit fixed `width`/`height` on root `<svg>`.
2. **Automatic ID scoping**: Short local IDs (`id="dots"`, `id="arr"`, `url(#dots)`, `href="#..."`) are automatically prefixed per block `_key` (and separately for inline vs Lightbox views), so multiple diagrams on the same page never collide.
3. **Automatic security stripping**: `<script>`, `<foreignObject>`, `<iframe>`, `<object>`, `<embed>`, `<link>`, `<style>`, inline `on*` handlers, and `javascript:` URIs are stripped. Do not emit them in source SVGs.
4. **Markdown Export (`/blog/<slug>/md`)**:
   - `engine: "mermaid"` exports verbatim as a fenced ` ```mermaid ` block.
   - `engine: "svg"` exports cleanly as `> [Diagram: <alt || label>]` (never dumping raw SVG XML into Markdown).

---

## 4. Safe Patching & Asset Hygiene

When creating or updating live Sanity documents (e.g., via `pnpm exec sanity exec ... --with-user-token`):

1. **Backup before patching**: Always dump the current post `body` JSON into a scratch backup file before applying mutations to live documents.
2. **Safe orphan asset cleanup**: When replacing legacy raster diagrams with `_type: "diagram"` blocks, verify zero references remain under raw perspective before deleting the old `sanity.imageAsset`:
   ```groq
   count(*[references($assetId)]) == 0
   ```
   Execute that check with `perspective: "raw"` so draft documents referencing the asset are not missed.
3. **Post-patch build & export checks**:
   - If host app code or CSS tokens were modified: run `pnpm typecheck`, `eslint`, and `pnpm build`.
   - Fetch `/blog/<slug>/md` (or run the Markdown serializer) to confirm clean `> [Diagram: ...]` / ` ```mermaid ` output without raw `<svg>` markup.
