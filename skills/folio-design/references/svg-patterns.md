# Editorial Paper SVG Patterns & Anti-Patterns

Copy-ready SVG primitives for building crisp, dual-theme technical diagrams that pass `scripts/validate_svg.py` and render cleanly in both Light and Dark themes.

## 0. Golden Reference Matrix (Start From the Closest Master)

Prefer adapting the closest verified master in `examples/` instead of computing coordinates from a blank canvas:

| Diagram Type | Master File | Key Primitives |
| :--- | :--- | :--- |
| Multi-stage pipeline & fan-out | [../examples/sample-pipeline.svg](../examples/sample-pipeline.svg) | 3 dashed swimlanes, code well, `1→3` orthogonal fan-out |
| Layered architecture | [../examples/layered-architecture.svg](../examples/layered-architecture.svg) | 4 horizontal layers, single Sage core layer |
| Two-phase sequence | [../examples/two-phase-sequence.svg](../examples/two-phase-sequence.svg) | Lifelines, phase bands, request/callback edges |
| State machine | [../examples/state-machine.svg](../examples/state-machine.svg) | State transitions + bottom guard-fail channel |
| Twin-column comparison | [../examples/twin-column-comparison.svg](../examples/twin-column-comparison.svg) | Aligned side-by-side comparison columns |
| Latency breakdown | [../examples/latency-breakdown.svg](../examples/latency-breakdown.svg) | Horizontal waterfall spans + bottleneck highlight |

---

## 1. Required `<defs>`: Dot Grid & Open-Chevron Markers

Always define the `16×16` dot grid and open-chevron markers (`fill="none"`). Never use chunky filled triangles (`<polygon points="0,0 10,5 0,10" />`).

```xml
<defs>
  <pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">
    <circle cx="2" cy="2" r="1" fill="var(--diag-dot)" />
  </pattern>

  <!-- Standard connector arrow -->
  <marker id="arr" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
    <path d="M 1.2 1.8 L 8.4 5 L 1.2 8.2" fill="none" stroke="var(--diag-edge)" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" />
  </marker>

  <!-- Strong / primary path arrow -->
  <marker id="arr-strong" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
    <path d="M 1.2 1.8 L 8.4 5 L 1.2 8.2" fill="none" stroke="var(--diag-edge-strong)" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
  </marker>

  <!-- Optional muted / secondary path arrow -->
  <marker id="arr-muted" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
    <path d="M 1.2 1.8 L 8.4 5 L 1.2 8.2" fill="none" stroke="var(--diag-edge-muted)" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
  </marker>
</defs>
```

---

## 2. Strict Z-Order (Paint Layering)

SVG paints elements in document order. Always keep these 5 layers separated so background bands never occlude cross-column nodes or arrows:

1. **Backdrop**: `<rect x="0" y="0" width="W" height="H" rx="10" fill="url(#dots)" />`
2. **Swimlanes / Stage Bands**: Dashed rounded rectangles (`--diag-band`, `--diag-band-border`) + stage headers (`--diag-muted`).
3. **Connectors & Dot Origins**: `<path>` / `<line>` arrows with `marker-end="url(#arr)"` and `<circle r="3"` or `3.5` origin dots.
4. **Cards**: All `<g class="diag-card">` blocks (Hero dark anchors, standard cards, focused cards, sub cards, semantic pills).
5. **Pill-Masked Edge Labels**: Rounded mask `<rect>` + `<text>` placed last so edge labels sit cleanly on top of lines.

---

## 3. Core Building Blocks

### 3.1 Dashed Swimlane / Stage Band (Layer 2)
```xml
<g>
  <rect x="24" y="24" width="260" height="232" rx="12"
        fill="var(--diag-band)" stroke="var(--diag-band-border)"
        stroke-width="1.2" stroke-dasharray="5 4" />
  <text x="40" y="48" class="diag-mono" font-size="12" font-weight="600" fill="var(--diag-muted)">
    01 · INGEST STAGE
  </text>
</g>
```

### 3.2 Neutral Card with Recessed Warm-Linen Code Well (Layer 4)
Avoid solid black blocks in Light-mode flowcharts—they hijack focal gravity and break polarity in Dark mode. Render code/struct fields inside a **recessed tonal linen well** (`var(--diag-code-bg, var(--diag-sub-bg))`) so both Light and Dark themes share the exact same recessed-well metaphor:
```xml
<g class="diag-card">
  <rect x="44" y="70" width="204" height="148" rx="12"
        fill="var(--diag-node-bg)" stroke="var(--diag-node-stroke)" stroke-width="1.25" />
  <text x="60" y="97" class="diag-sans" font-size="13.5" font-weight="600" fill="var(--diag-node-fg)">
    Event Payload
  </text>
  <text x="232" y="97" text-anchor="end" class="diag-mono" font-size="12" fill="var(--diag-muted)">
    json
  </text>
  <rect x="58" y="112" width="176" height="92" rx="8"
        fill="var(--diag-code-bg, var(--diag-sub-bg))"
        stroke="var(--diag-code-stroke, var(--diag-sub-stroke))" stroke-width="1" />
  <text x="70" y="137" class="diag-mono" font-size="12" fill="var(--diag-code-fg, var(--diag-sub-fg))">
    id: "evt_0942"
  </text>
  <text x="70" y="162" class="diag-mono" font-size="12" fill="var(--diag-code-fg, var(--diag-sub-fg))">
    tenant: "core"
  </text>
  <text x="70" y="187" class="diag-mono" font-size="12" fill="var(--diag-code-fg, var(--diag-sub-fg))">
    key: sha256(...)
  </text>
</g>
```

### 3.3 Botanical Sage Focal Card, Standard Card, and Sub Card (Layer 4)
Use **one** Botanical Sage focal card per diagram (`--diag-focus-bg` + `--diag-focus-stroke`) so the reader's eye lands directly on the core mechanism in both Light and Dark modes:
```xml
<!-- Single Primary Focal Card (Botanical Sage wash + border + badge) -->
<g class="diag-card">
  <rect x="376" y="70" width="204" height="112" rx="12"
        fill="var(--diag-focus-bg, var(--diag-green-bg))"
        stroke="var(--diag-focus-stroke)" stroke-width="1.8" />
  <rect x="392" y="86" width="106" height="22" rx="6"
        fill="var(--diag-green-bg)" stroke="var(--diag-green-stroke)" stroke-width="1" />
  <text x="445" y="101" text-anchor="middle" class="diag-mono" font-size="12" font-weight="600" fill="var(--diag-green-fg)">
    CORE ENGINE
  </text>
  <text x="392" y="132" class="diag-sans" font-size="14" font-weight="600" fill="var(--diag-node-fg)">
    Evaluate Policy
  </text>
  <text x="392" y="154" class="diag-mono" font-size="12" fill="var(--diag-muted)">
    dedup &amp; auth check
  </text>
</g>

<!-- Secondary / auxiliary sub card -->
<g>
  <rect x="386" y="212" width="184" height="42" rx="9"
        fill="var(--diag-sub-bg)" stroke="var(--diag-sub-stroke)" stroke-width="1.15" />
  <text x="478" y="238" text-anchor="middle" class="diag-mono" font-size="12" fill="var(--diag-sub-fg)">
    quota &amp; retryState
  </text>
</g>
```

### 3.4 Calm Neutral Outcome Cards + Compact Semantic Status Pills (Layer 4)
Keep outcome card bodies neutral (`--diag-node-bg`) and carry semantic color (`blue`/`green`/`red`/`purple`/`amber`) on compact right-aligned status pills so multi-branch diagrams stay calm and archival:
- **Blue** (`--diag-blue-*`): Reuse / Cache Hit / Match / Read
- **Green / Sage** (`--diag-green-*`): Focal Tag / Create / Commit / Enqueue / Success
- **Red** (`--diag-red-*`, pair with dashed card border): Delete / Reject / Error / Removal
- **Purple** (`--diag-purple-*`): Move / Route / Transform / Rewrite
- **Amber** (`--diag-amber-*`): Retry / Pending / Review / Auxiliary accent

```xml
<!-- Neutral card + Sage ENQUEUE pill -->
<g class="diag-card">
  <rect x="732" y="130" width="204" height="48" rx="10"
        fill="var(--diag-node-bg)" stroke="var(--diag-node-stroke)" stroke-width="1.25" />
  <text x="748" y="159" class="diag-sans" font-size="13" font-weight="600" fill="var(--diag-node-fg)">
    Enqueue Job
  </text>
  <rect x="850" y="142" width="74" height="24" rx="6"
        fill="var(--diag-green-bg)" stroke="var(--diag-green-stroke)" stroke-width="1" />
  <text x="887" y="158" text-anchor="middle" class="diag-mono" font-size="12" font-weight="600" fill="var(--diag-green-fg)">
    COMMIT
  </text>
</g>

<!-- Dashed neutral card + Terracotta REJECT pill -->
<g class="diag-card">
  <rect x="732" y="192" width="204" height="48" rx="10"
        fill="var(--diag-node-bg)" stroke="var(--diag-node-stroke)"
        stroke-width="1.25" stroke-dasharray="4 3" />
  <text x="748" y="221" class="diag-sans" font-size="13" font-weight="600" fill="var(--diag-node-fg)">
    Drop Request
  </text>
  <rect x="850" y="204" width="74" height="24" rx="6"
        fill="var(--diag-red-bg)" stroke="var(--diag-red-stroke)" stroke-width="1" />
  <text x="887" y="220" text-anchor="middle" class="diag-mono" font-size="12" font-weight="600" fill="var(--diag-red-fg)">
    REJECT
  </text>
</g>
```

### 3.5 Dot-Origin Connector + Pill-Masked Edge Label (Layers 3 & 5)
```xml
<!-- Layer 3: Connector with dot origin -->
<g>
  <circle cx="264" cy="112" r="3.2" fill="var(--diag-edge-strong)" />
  <path d="M 264 112 L 338 112" fill="none"
        stroke="var(--diag-edge-strong)" stroke-width="1.6" marker-end="url(#arr-strong)" />
</g>

<!-- Layer 5: Pill-masked edge label sitting cleanly on top of the line -->
<g>
  <rect x="278" y="100" width="46" height="22" rx="4" fill="var(--diag-label-bg)" />
  <text x="301" y="115" text-anchor="middle" class="diag-mono" font-size="12" fill="var(--diag-label-fg)">
    next
  </text>
</g>
```
> **Inside a swimlane**: use `fill="var(--diag-band)"` for the label mask `<rect>` so it blends seamlessly with the stage band background.

---

## 4. Layout & Geometry Guidelines

- **Outer padding**: Keep at least `16–24px` margin between the outermost element and `viewBox` edges (`0..W`, `0..H`).
- **Text width safety**: Estimate ~`7.5px` per ASCII monospace char (`font-size="12"`), ~`7px` per ASCII sans char, and ~`13–14px` per CJK char. Leave at least `14px` horizontal padding inside every card so text never clips or touches card borders across macOS/Linux/Windows font metrics.
- **Line routing & fan-out**: Never draw diagonal arrows across orthogonal branch trunks. For `1 → N` fan-outs, exit horizontally along a single trunk, place the pill-masked edge label in the open corridor **before** the branch junction, and fork orthogonally with smooth `6–8px` rounded elbows (`Q`).
- **Corridor clearance**: Keep inter-column corridors `>= 92px` when carrying edge labels (`>= 116px` when carrying both a label and a fan-out junction). Pill masks must sit **strictly inside the open corridor**—never straddling a dashed swimlane border or colliding with a fork dot.
- **Zero black slabs · Single Botanical Sage focal point**: Never drop a heavy black fill block into a Light-mode paper flowchart—it steals focal gravity and reverses polarity in Dark mode. Keep ~85% of surfaces calm warm linen (`--diag-node-bg` / `--diag-sub-bg`), render code/struct blocks in **recessed tonal linen wells** (`--diag-code-bg`), put Botanical Sage (`--diag-focus-bg` + `--diag-focus-stroke`) on the **single core stage**, and express outcome states via compact Morandi status pills.
- **Typography floor**: Never drop below `12px` for body/code labels (`11.5px` absolute hard floor for tiny dense dual-column annotations).

---

## 5. Common Anti-Patterns to Avoid

| Anti-Pattern | Why It Breaks | Fix |
| :--- | :--- | :--- |
| Fixed `width="920" height="280"` on `<svg>` | Breaks responsive Lightbox scaling & 50%–400% zoom | Declare `viewBox="0 0 920 280"` only; omit `width`/`height` |
| Hardcoded `fill="#ffffff"` or `stroke="#000"` | Turns glaring white or invisible black in Dark mode | Replace with `var(--diag-node-bg)` / `var(--diag-fg)` |
| `<!-- step 1 -- step 2 -->` | Illegal `--` inside XML comment causes parser failure | Write `<!-- step 1 to step 2 -->` |
| Unescaped `<` or `&` in `<text>` (e.g., `A & B`, `T<U>`) | Invalid XML breaks sanitizer and DOM parser | Escape as `&amp;`, `&lt;`, `&gt;` |
| Inline `<style>` block inside SVG | Stripped by SVG sanitizer | Use `var(--diag-*)` presentation attrs and `.diag-*` classes |
| Swimlane `<rect>` drawn after cards | Band background washes over or hides bridging cards | Put all swimlanes in Layer 2 before connectors and cards |
| Text directly on top of arrow line without mask | Line strikes through letters and hurts legibility | Draw a rounded `<rect rx="4" fill="var(--diag-label-bg)" />` behind the `<text>` |
| Diagonal arrow crossing a vertical fork stem / label straddling a swimlane border | Visual tangle where arrows, dashed borders, and text compete | Use clean orthogonal `1 → N` trunks with rounded `Q` elbows, widen the gutter (`>= 116px`), and keep label pills strictly between swimlane borders |
| Heavy dark hero block in a Light-mode flowchart + competing focus border + full-fill rainbow outcome boxes | Hijacks focal gravity in Light mode, reverses polarity in Dark mode, and fractures the calm Editorial Paper feel | Use calm warm-linen cards (`--diag-node-bg`), recessed tonal linen wells (`--diag-code-bg`) for code/struct fields, Botanical Sage (`--diag-focus-bg` + `--diag-focus-stroke`) on ONE core step, and compact Morandi status pills for outcomes |
