"""
Fill exam answers using pyautogui automation.
Handles sidebar navigation, TF/MC radio clicking, and verification.
"""
import pyautogui, time, sys

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0

# Unicode private-use characters for TF
TF_TRUE = ''
TF_FALSE = ''


def click_sidebar_question(qn: int, sidebar_y: int = None):
    """
    Click a question in the sidebar. If sidebar_y not provided,
    need to capture and find the ListItem position.
    """
    if sidebar_y:
        pyautogui.click(50, sidebar_y)
    else:
        # Generic: try clicking at estimated position
        pyautogui.click(50, 200 + qn * 65)
    time.sleep(1.5)


def scroll_content(direction: str, amount: int = 400, times: int = 1):
    """
    Scroll the content area. Mouse must be in content area first.
    direction: 'down' or 'up'
    amount: scroll amount (positive for up, negative for down)
    """
    pyautogui.moveTo(550, 400)
    time.sleep(0.05)
    sign = -1 if direction == 'down' else 1
    for _ in range(times):
        pyautogui.scroll(sign * amount)
        time.sleep(0.03)
    time.sleep(0.5)


def click_radio(x: int, y: int, offset_x: int = 10, offset_y: int = 5):
    """Click a radio button at given position."""
    pyautogui.click(x + offset_x, y + offset_y)
    time.sleep(0.5)


def fill_tf_answer(qn: int, answer: str, sidebar_y: int):
    """Fill a True/False (判断) answer."""
    # Navigate to question
    pyautogui.click(50, sidebar_y)
    time.sleep(1.5)

    # The TF radio buttons are typically at fixed positions
    # TRUE (✓) at lower X, FALSE (✗) at higher X, same Y
    # Positions depend on platform; adjust as needed
    if answer == TF_TRUE:
        pyautogui.click(540, 200)  # Adjust Y per question
    else:
        pyautogui.click(580, 200)

    time.sleep(0.5)


def fill_mc_answer(qn: int, answer_letter: str, sidebar_y: int,
                   option_positions: dict, capture_fn, output_dir: str):
    """
    Fill a Multiple Choice (单选) answer.
    option_positions: {letter: (x, y)} or None to auto-detect.
    """
    from scripts.capture_questions import capture, find_radio_for_option

    # Navigate to question
    pyautogui.click(50, sidebar_y)
    time.sleep(1.5)

    if option_positions and answer_letter in option_positions:
        x, y = option_positions[answer_letter]
        pyautogui.click(x + 10, y + 5)
    else:
        # Auto-detect from UIA capture
        content = capture_fn(output_dir)
        x, y = find_radio_for_option(content, qn, answer_letter)
        if x and y:
            pyautogui.click(x + 10, y + 5)
        else:
            print(f'WARNING: Could not find radio for Q{qn} option {answer_letter}')
            return False

    time.sleep(1)
    return True


def verify_saved(capture_fn, output_dir: str, timeout: float = 1.0) -> bool:
    """Check for '答案保存成功' toast."""
    time.sleep(timeout)
    content = capture_fn(output_dir)
    return '答案保存成功' in content


def navigate_to_top():
    """Navigate to Q1 by clicking first sidebar item."""
    pyautogui.click(50, 240)
    time.sleep(1)
    pyautogui.click(550, 400)
    time.sleep(0.3)
    # Scroll to very top
    for _ in range(15):
        pyautogui.scroll(1000)
        time.sleep(0.03)
    time.sleep(0.5)


def get_sidebar_positions(capture_fn, output_dir: str,
                          total_questions: int = 35) -> dict:
    """
    Scan sidebar to find Y positions for all visible ListItems.
    Returns {qn: y_position}.
    """
    from scripts.capture_questions import capture

    content = capture_fn(output_dir)
    positions = {}

    for line in content.split('\n'):
        import re
        m = re.search(r'\[ListItem\]@\((\d+),(\d+)\)\s+x:\s*(\d+)\s*$', line)
        if m:
            qn = int(m.group(3))
            y = int(m.group(2))
            if 1 <= qn <= total_questions and 50 < y < 1050:
                positions[qn] = y

    return positions
