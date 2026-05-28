# Exam Platform Notes

## Platform Characteristics

- **Browser**: Edge (Chromium), fullscreen or maximized
- **Screen**: 1920x1080 typical, 125%-150% DPI scaling common
- **Layout**: Sidebar (left ~50px) + Content area (right)
- **Question types**: 判断题 (True/False) + 单选题 (Multiple Choice)

## UIA Text Format

Windows UI Automation outputs text in format:
```
[Type]@(X,Y) WxH: text content
```

Common types:
- `[Text]` — Static text (question text, option labels)
- `[RadioButton]` — Radio button with selection state
- `[ListItem]` — Sidebar navigation items, option lists
- `[Image]` — Image placeholders (circuit diagrams)
- `[Button]` — Buttons (submit, next)

## TF Radio Button Quirks

- ✓ (TRUE) = Unicode `` (private use area)
- ✗ (FALSE) = Unicode `` (private use area)
- These characters may not render in console
- Use `sys.stdout.reconfigure(encoding='utf-8')` in Python
- When checked, radio text shows ONLY the checkmark character
- When unchecked, may show nothing or the opposite character

## MC Radio Button Quirks

- Options labeled A-H
- Radio text format: `A value` (letter + space + value)
- When checked, some platforms show the checkmark, others keep letter
- **Best verification**: "答案保存成功" toast after clicking
- Option positions are within question boundary (from header Y to next header Y)

## Sidebar Navigation

- Questions 1-13 visible initially (Y: 223-1003, spacing ~65px)
- Questions 22-35 in a separate section (Y: 65-910 when scrolled)
- Sidebar scrolls independently of content area
- **Content scrolling approach** (more reliable):
  1. Click first visible question in sidebar
  2. Click content area (X≈550, Y≈400) to focus
  3. Use pyautogui.scroll(-400) to scroll content down
  4. UIA capture each screen to find target questions

## Toast Confirmation

- "答案保存成功" appears after each successful answer
- Fades quickly (~2-3 seconds), ~80% detection rate
- Not reliable as sole verification; use multi-pass checking
- Sometimes appears at Y≈870, X≈1310

## Scroll Directions

- `pyautogui.scroll(-400)` = scroll DOWN (content moves up)
- `pyautogui.scroll(400)` = scroll UP (content moves down)
- Mouse must be in content area (not sidebar) for content scroll

## Known Issues

1. **DPI scaling**: UIA coordinates may not match pyautogui click coordinates on some displays
2. **Question number gaps**: Some platforms skip numbers (e.g., sidebar shows 1-13 then 22-35)
3. **Timeout toasts**: Save confirmation may not appear if answer already matches
4. **Radio detection**: A checked MC radio may still show letter text in UIA (not checkmark)
5. **Sidebar Y drift**: Sidebar positions shift as questions are answered (visual indicators)
