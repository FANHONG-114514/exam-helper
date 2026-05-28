"""
Capture questions from online exam via UIA PowerShell script.
Parses the captured text and extracts question data.
"""
import subprocess, os, re

# TF Radio Unicode private-use characters
TF_TRUE = ''   # ✓ checkmark
TF_FALSE = ''  # × cross


def capture(output_dir: str, ps1_path: str = None) -> str:
    """Run UIA PowerShell capture and return text content."""
    if ps1_path is None:
        ps1_path = os.path.join(output_dir, '_capture.ps1')
    txt_path = os.path.join(output_dir, '_capture.txt')

    subprocess.run(
        ['powershell', '-ExecutionPolicy', 'Bypass', '-File', ps1_path],
        capture_output=True, timeout=10
    )
    if os.path.exists(txt_path):
        with open(txt_path, 'r', encoding='utf-8') as f:
            return f.read()
    return ''


def parse_questions(content: str):
    """
    Parse captured text into question data dict.
    Returns: list of dicts with keys:
        number, type (判断/单选), y_position, text,
        options (list of {letter, text, x, y}),
        image (bool)
    """
    questions = []
    lines = content.strip().split('\n')
    i = 0

    while i < len(lines):
        line = lines[i]
        m = re.search(r'@\((\d+),(\d+)\)\s+x:\s*(\d+)\.(判断|单选)题', line)
        if m:
            qn = int(m.group(3))
            qy = int(m.group(2))
            qtype = m.group(4)
            options = []
            has_image = False

            # Collect question text and options until next question
            j = i + 1
            while j < len(lines):
                next_line = lines[j]
                # Stop at next question header
                if re.search(r'@\((\d+),(\d+)\)\s+x:\s*(\d+)\.(判断|单选)题', next_line):
                    break

                # Detect image placeholder
                if '[Image]' in next_line:
                    has_image = True

                # Parse ListItem options (sidebar or option list)
                li = re.search(r'\[(?:ListItem|RadioButton)\]@\((\d+),(\d+)\)\s+x:\s*(.+)', next_line)
                if li:
                    rx, ry = int(li.group(1)), int(li.group(2))
                    text = li.group(3).strip()

                    # Check if it's an option (A-H followed by value)
                    opt_m = re.match(r'([A-H])\s*(.*)', text)
                    if opt_m:
                        letter = opt_m.group(1)
                        value = opt_m.group(2)
                        if ry > qy:  # Only options below question header
                            options.append({
                                'letter': letter,
                                'text': text,
                                'x': rx,
                                'y': ry,
                                'is_radio': 'RadioButton' in next_line
                            })

                j += 1

            questions.append({
                'number': qn,
                'type': qtype,
                'y_position': qy,
                'has_image': has_image,
                'options': options
            })
            i = j
        else:
            i += 1

    return questions


def find_radio_for_option(content: str, qn: int, target_letter: str,
                          tf_true=TF_TRUE, tf_false=TF_FALSE) -> tuple:
    """
    Find radio button position for a specific answer.
    Returns (x, y) tuple or (None, None).
    """
    lines = content.strip().split('\n')
    in_question = False

    for i, line in enumerate(lines):
        if re.search(rf'@\(\d+,\d+\)\s+x:\s*{qn}\.(判断|单选)题', line):
            in_question = True
            continue

        if in_question:
            # Stop at next question
            if re.search(r'@\(\d+,\d+\)\s+x:\s*\d+\.(判断|单选)题', line):
                break

            # Check RadioButton
            m = re.search(r'\[RadioButton\]@\((\d+),(\d+)\)\s+x:\s*(.+)', line)
            if m:
                rx, ry = int(m.group(1)), int(m.group(2))
                text = m.group(3).strip()

                # TF match
                if target_letter == tf_true and tf_true in text:
                    return (rx, ry)
                if target_letter == tf_false and tf_false in text:
                    return (rx, ry)

                # MC match
                opt_m = re.match(r'([A-H])\b', text)
                if opt_m and opt_m.group(1) == target_letter:
                    return (rx, ry)

    return (None, None)
