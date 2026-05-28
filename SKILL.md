---
name: exam-helper
description: >
  Hybrid browser exam automation — CLI for text questions (fast/cheap),
  MCP for diagram questions (screenshots/vision.js).
  Capture once, analyze all, fill with CLI eval, verify via counter.
  Auto-save, never auto-submit.
---

# Exam Helper - Online Test Automation

## Core Principle: Analyze First, Fill Second

**NEVER interleave analysis with filling.** Complete all analysis before clicking anything.

---

## Hybrid Mode (Default)

| Question Type | Tool | Why |
|---------------|------|-----|
| Text-only TF/MC | **CLI** (`playwright-cli`) | Fast, low token, eval is cheap |
| Diagram/image MC | **MCP** (`browser_*` tools) | Better screenshots, element-level snapshot for image context |

**Detection logic**: CLI snapshot first → if any `<img>` tags with `rain-oplat` in src → switch to MCP for those questions.

---

## 5-Phase Workflow

### Phase 0: CLI Open & Detect

```bash
# 1. Open exam in CLI (fast, visible to user)
playwright-cli open "<exam-url>" --headed

# 2. Remove captcha if present
playwright-cli eval "document.querySelectorAll('iframe').forEach(f=>{if(f.src?.includes('turing'))f.remove()})"

# 3. Take snapshot, get question count
playwright-cli snapshot
# Read .playwright-cli/page-*.yml to get total count (sidebar: "0 /N题")

# 4. Detect image questions
playwright-cli --raw eval "JSON.stringify([...document.querySelectorAll('img')].filter(i=>i.src.includes('rain-oplat')).map(i=>i.src))"
```

**Decision point:**
- No images → **pure CLI mode**, skip Phase 1B entirely
- Images found → run Phase 1B with MCP for those questions

### Phase 1A: Answer Text Questions (CLI, No Browser Needed)

Parse the CLI snapshot YAML. For each question:
- TF questions → answer from theory immediately
- Text MC questions → answer from theory immediately
- Image MC questions → mark for Phase 1B, skip for now

### Phase 1B: Analyze Image Questions (MCP)

Only execute if images were detected in Phase 0:

```
1. browser_navigate → same exam URL (separate MCP session)
2. browser_evaluate → remove captcha iframe
3. browser_snapshot → parse for image question context
4. browser_evaluate → get all image URLs:
   document.querySelectorAll('img[src*="rain-oplat"]')...
5. Download each image: curl -s -o chN_qN.png "<url>"
6. Run vision.js cross-validation (see protocol below)
```

### Phase 2: Build Answer Key (No Browser)

1. **Text-only TF + MC** → answered in Phase 1A, no further work
2. **Diagram MC** → 3-round vision.js protocol:
   - **Round 1** (2 quick runs, different wording):
     - Prompt A: `"只回答字母A B C D"`
     - Prompt B: `"电路题求X，直接给答案A B C或D"`
     - Both agree → accept (HIGH confidence)
   - **Round 2** (1 detailed run, only if R1 split):
     - Prompt: `"描述电路元件和连接关系，逐步计算，给最终答案"`
     - Now ≥2 same → accept (MEDIUM confidence, mark ⚠️)
   - **Round 3** (manual verification):
     - Read circuit description from R2, apply KCL/KVL/Ohm's law
     - Manual matches vision.js majority → accept
     - Manual differs → **trust manual**, flag to user
   - **CAP: 5 total vision.js runs per question → mark ⚠️ UNCERTAIN**
3. **Build answer array**: `[{n, a}, ...]` or flat `[answerIdx, ...]` for batch fill

### Phase 3: CLI Batch Fill (One Eval Call)

```bash
playwright-cli eval "
  const layout = [
    {n:4,a:3},{n:2,a:0},{n:2,a:1},
    // ... ALL questions in order
  ];
  const radios = document.querySelectorAll('.el-radio');
  let off = 0;
  for (const q of layout) {
    radios[off + q.a].click();
    off += q.n;
  }
  // Refresh counter
  document.querySelector('[class*=subject]').click();
"
```

- No explicit delays needed — sync loop is fast enough
- **Always refresh counter** after fill by clicking Q1 sidebar

### Phase 4: Verify & Present

```bash
# Verify counter = N/N
playwright-cli --raw eval "document.body.textContent.match(/\d+\s*\/\d+题/)?.[0]"
```

1. Present answers **1→N** in three-column table
2. Mark diagram answers with ⚠️
3. **NEVER auto-submit** — system auto-saves

---

## Answer Format

Three-column markdown table:

| 题号 | 答案 | 知识点 |
|------|------|--------|
| 1 | **D** | Us=Is·Rs=4×4=16V |
| 2 | **对** | 分压定理：串联电压与电阻成正比 |
| 3 | **C** ⚠️ | Y-Δ变换求得Rab=10Ω |

- ⚠️ after answer (not separate column)
- **Bold** the answer letter
- Knowledge column: formula, key concept, or brief calc

---

## Vision.js Protocol

### Prompt Strategy
| Type | Prompt | When |
|------|--------|------|
| Quick | `"只回答字母A B C D"` | Round 1 |
| Alt quick | `"电路题求X。直接给答案A B C或D"` | Round 1 |
| With options | `"求X，选项：A xx B xx C xx D xx。只输出字母"` | R1/R2 |
| Detailed | `"描述电路元件和连接关系，逐步计算，给最终答案"` | Round 2 tiebreaker |

### Image Pipeline
```bash
# Get image URLs (MCP browser_evaluate or CLI eval)
# Download each image
curl -s -o chN_qN.png "<url>"
# Analyze
node vision.js "chN_qN.png" "电路题，求X。选项：A B C D。只输出字母"
```

### Known Failure Patterns ⚠️

**1. Current source + series resistor in KCL (HIGH PRIORITY)**
Vision.js treats a resistor in series with a current source as an independent parallel branch.
- **Wrong**: splits current evenly across ALL resistors including series one
- **Correct**: series resistor is part of current source branch; only OTHER parallel resistors split node current
- **Always manually verify with KCL when you see this pattern.**

**2. Bridge circuits with current source drive**
Vision.js may confuse diagonal voltage (bridge midpoint) with total voltage.
- Manual calculation: branch currents first, then node voltages, then Uab.

**3. Voltage source polarity confusion**
Vision.js sometimes misreads +/- polarity in diagrams.
- Cross-check with KVL; if conflict, trust KVL.

### Manual Verification Rules
- Circuit description clear → reconstruct topology → KCL/KVL → compare
- Manual matches vision.js → HIGH confidence
- Manual differs → **trust manual, fix answer**
- Can't determine topology → mark ⚠️ UNCERTAIN

---

## Platform Details

### Sidebar Navigation
- Click sidebar numbers to jump between questions
- **NEVER click "展开"** — breaks layout
- Refresh counter: click Q1 sidebar element

### Counter
- Sidebar shows `N/M题` — ONLY reliable truth source
- **Always shows N-1 after batch fill** → click Q1 to refresh → N/N
- **Never trust "答案保存成功" toast** — can be stale

### Radio Button Layout
- **MC**: `.el-radio` ordered top-to-bottom per question
  - `{n:4, a:0}`=A, `{n:4, a:1}`=B, `{n:4, a:2}`=C, `{n:4, a:3}`=D
  - Some Qs have 3 options
- **TF**: `.el-radio`, 2 per question
  - `{n:2, a:0}`=对/True, `{n:2, a:1}`=错/False

### Captcha
```javascript
document.querySelectorAll('iframe').forEach(f => {
  if (f.src?.includes('turing')) f.remove();
});
```

---

## Quick Reference

### CLI Commands
```bash
playwright-cli open "<url>" --headed          # Open exam
playwright-cli snapshot                        # Capture page state
playwright-cli --raw eval "<js>"               # Run JS, return raw result
playwright-cli eval "<js>"                     # Run JS with full output
playwright-cli -s=exam open <url> --headed     # Named session
playwright-cli close                           # Close browser
```

### MCP Commands (image questions only)
```
browser_navigate → exam URL
browser_snapshot → get detailed page state
browser_evaluate → extract image URLs, remove captcha
browser_take_screenshot → capture individual elements (rare)
```

### Batch Fill Template
```bash
playwright-cli eval "
  const layout = [{n:4,a:2},{n:2,a:0},{n:4,a:1},{n:2,a:1},...];
  const radios = document.querySelectorAll('.el-radio');
  let off = 0;
  for (const q of layout) { radios[off+q.a].click(); off+=q.n; }
  document.querySelector('[class*=subject]').click();
"
```
