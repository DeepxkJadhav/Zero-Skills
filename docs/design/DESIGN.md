# Zero-Skills Design System (`Precision Systems`)

## Visual Audit Summary (Pre-Redesign Baseline)

Applying the 10-point visual consistency audit and AI-slop filter to the initial `README.md`:

| Dimension | Before | Fix Applied |
|---|---|---|
| Color Consistency | `3/10` | Unified palette (`#0B0F14` canvas, `#121821` surface, `#14B8A6` teal, `#0EA5E9` sky, `#F59E0B` amber gate, `#EF4444` crimson veto); zero purple-to-blue gradients. |
| Typography Hierarchy | `4/10` | Centered SVG architectural masthead, structured section titles, crisp tabular monospace readouts. |
| Information Density | `4/10` | Moved 38-line console dump into compact executive highlights + collapsible `<details>` drawers so the first viewport fits masthead, navigation, live quick-run, and value pillars cleanly. |
| Component Consistency | `5/10` | Standardized `flat-square` badges using token hexes, aligned Markdown tables, and cohesive custom SVG assets. |
| Visual Polish | `4/10` | Custom GitHub-safe SVG hero (`docs/assets/hero.svg`) and 8-layer architectural schematic (`docs/assets/architecture.svg`), plus portable `Zero-Skills/` tree root instead of machine-local `c:\Zero`. |

## Semantic Color Mapping

- **Primary Signal (`#14B8A6`):** Verified deterministic execution, passing tests (`56/56`), and autonomous skill/tool stages.
- **Structural Info (`#0EA5E9`):** Processing layers (`L1`–`L8`), cognitive dimensions (`IQ`–`DQ`), and CLI/Python integration paths.
- **Approval Boundary (`#F59E0B`):** `PermissionGate` pauses (`APPROVAL_REQUIRED`) for external communications, publishing, installs, and outside-workspace I/O.
- **Hard Safety Veto (`#EF4444`):** `ImmutableCoreRules` (`CORE-001`–`CORE-005`) SHA-256 tamper protection, security AST rejections, and moral vetoes (`DENIED`).

## SVG Compatibility Rules for GitHub README

All diagrams in `docs/assets/*.svg` use pure SVG primitives (`rect`, `line`, `path`, `circle`, `text`) with inline system font stacks and explicit Obsidian container frames so they remain high-contrast in both GitHub Light and GitHub Dark themes without `<foreignObject>` or scripts stripped by GitHub's image proxy.
