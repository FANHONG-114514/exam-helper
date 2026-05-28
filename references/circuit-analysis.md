# Circuit Question Analysis Guide

## Common Circuit Question Types

### 1. Mesh/Loop Current Method (回路电流法)
- Mark mesh currents i1, i2, i3 clockwise
- Special handling for current sources (supermesh)
- Set up KVL equations for each mesh

### 2. Node Voltage Method (节点电压法)
- Choose reference node (ground)
- Set up KCL at each non-reference node
- Handle voltage sources with supernode

### 3. Superposition Theorem (叠加定理)
- Activate one independent source at a time
- Replace others: V→short, I→open
- Keep dependent sources in each sub-circuit
- Sum individual responses

### 4. Thevenin/Norton Equivalents (戴维宁/诺顿等效)
- Find Voc (open circuit voltage)
- Find Isc (short circuit current)
- Rth = Voc/Isc
- Handle dependent sources: use test source method

### 5. Maximum Power Transfer (最大功率传输)
- Condition: RL = Rth
- Pmax = Voc²/(4*Rth)
- Must find Thevenin equivalent first

## vision.js Cross-Validation Strategy

### Why Cross-Validate
- Vision models can misread circuit diagrams
- Different prompt phrasings produce different answers
- Consistent results across 2+ runs suggest reliability

### Protocol
1. Run vision.js **2 times minimum** with different prompts
2. If both runs agree → accept answer (HIGH confidence)
3. If 2/3 agree → accept with ⚠️ MEDIUM confidence
4. If all disagree → mark ⚠️ UNCERTAIN, don't keep retrying

### Effective Prompts
- "只回答字母 A B C D" — concise, gets clean output
- "仔细看图分析电路" — more detailed but may truncate
- Avoid: "请计算", "请分析" — produces too much text

### Manual Verification
When circuit description from vision.js is clear:
1. Reconstruct circuit topology from description
2. Apply relevant theorem (KVL, KCL, superposition, etc.)
3. Solve manually
4. Compare with vision.js result
5. If they match → HIGH confidence; if not → trust manual calculation

## vision.js Known Failure Patterns

### 1. Current Source + Series Resistor in KCL Circuits
**Symptom**: vision.js gives an answer that assumes equal current division across N resistors when one of them is in series with a current source.
**Root cause**: vision.js treats the series resistor as an independent parallel branch.
**Correct approach**: The resistor in series with the current source carries the full source current. Only the OTHER parallel branches participate in KCL current division at the node.

**Example (Ch2 Q36)**: 3A current source with 1Ω in series (left branch), two 1Ω resistors as separate parallel branches (middle, right). Voltage u measured across right resistor (+ at bottom).

Vision.js error path: 3A ÷ 3 resistors = 1A each → u = -1V → picks D.
Correct: KCL at top node: 3A (in) = (V1-V2)/1 + (V1-V2)/1 = 2(V1-V2) → V1-V2 = 1.5V → u = V2-V1 = -1.5V → B.

**Detection**: When vision.js answers are split and the circuit has a current source with a series resistor, always manually verify with KCL.

### 2. Bridge Circuits with Current Source Drive
Vision.js may confuse diagonal voltage (U) with total voltage (Uab). Manually calculate branch currents and node voltages.

### 3. Voltage Source Polarity
Vision.js sometimes misreads +/- polarity. Cross-check with KVL.

## Option Analysis

When manual calculation is inconclusive:
- Check if any option can be ruled out by physical reasoning
- For current direction: sign matters (negative means opposite direction)
- For power: must be positive
- For Thevenin resistance: must be positive
- For voltage: can be positive or negative depending on reference polarity
