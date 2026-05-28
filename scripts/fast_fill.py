"""
Fast unified exam fill script — Phase 1: analyze all, Phase 2: fill all.
Key lessons learned:
  - Never use "展开" (expand) sidebar — positions become unreliable
  - Two-group sidebar: Q1-13 (top), Q14-17 (content scroll), Q18-30 (bottom)
  - TF detection: group radios by Y, find FIRST pair with 2 radios at same Y
  - Counter at (30,172) is the ONLY reliable verification source
  - Toast "答案保存成功" is persistent — don't use it to verify individual saves
"""
import pyautogui, subprocess, os, re, time, sys

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0

# Sidebar scroll constants
SIDEBAR_X = 50
SIDEBAR_SCROLL_Y = 500
SIDEBAR_SCROLL_DOWN = -600
SIDEBAR_SCROLL_UP = 600

# Content scroll constants
CONTENT_X = 550
CONTENT_SCROLL_Y = 700
CONTENT_SCROLL_DOWN = -400
CONTENT_SCROLL_UP = 400

# Radio button click offset
RADIO_CLICK_OFFSET_X = 10
RADIO_CLICK_OFFSET_Y = 5


class ExamFiller:
    def __init__(self, output_dir: str, ps1_path: str = None):
        self.output_dir = output_dir
        self.ps1 = ps1_path or os.path.join(output_dir, '_capture.ps1')
        self.txt = os.path.join(output_dir, '_capture.txt')

    def capture(self) -> str:
        """Run UIA capture, return text content."""
        subprocess.run(
            ['powershell', '-ExecutionPolicy', 'Bypass', '-File', self.ps1],
            capture_output=True, timeout=10
        )
        if os.path.exists(self.txt):
            with open(self.txt, 'r', encoding='utf-8') as f:
                return f.read()
        return ''

    def read_counter(self, content: str = None) -> int:
        """Read the filled-questions counter at screen top. Returns None if not found."""
        if content is None:
            content = self.capture()
        for line in content.split('\n'):
            m = re.search(r'\[Text\]@\(30,172\)\s+x:\s*(\d+)', line)
            if m:
                return int(m.group(1))
        return None

    # ================================================================
    # Sidebar Navigation (TWO-GROUP approach, NEVER expand)
    # ================================================================

    def get_sidebar_positions(self, content: str = None) -> dict:
        """Extract sidebar question positions from capture text.
        Returns {qnum: y_position}. Only Y between 100-1050 (visible area)."""
        if content is None:
            content = self.capture()
        positions = {}
        for line in content.split('\n'):
            m = re.search(r'\[ListItem\]@\((\d+),(\d+)\)\s+x:\s*(\d+)\s*$', line)
            if m:
                qn = int(m.group(3))
                y = int(m.group(2))
                if 100 < y < 1050 and 1 <= qn <= 50:
                    positions[qn] = y
        return positions

    def scroll_sidebar_to_top(self):
        """Scroll sidebar to show Q1-13 group."""
        pyautogui.click(SIDEBAR_X, 240)
        time.sleep(0.3)
        for _ in range(10):
            pyautogui.scroll(1000)
            time.sleep(0.02)
        time.sleep(0.3)

    def scroll_sidebar_to_bottom(self):
        """Scroll sidebar to show Q18-30 group."""
        pyautogui.moveTo(SIDEBAR_X, SIDEBAR_SCROLL_Y)
        for _ in range(10):
            pyautogui.scroll(SIDEBAR_SCROLL_DOWN)
            time.sleep(0.05)
        time.sleep(0.3)

    def navigate_via_sidebar(self, qn: int) -> bool:
        """Navigate to a question by clicking its sidebar item.
        Automatically scrolls to the right sidebar group first.
        Returns True if navigation succeeded."""
        # Determine which group the question is in
        if qn <= 13:
            self.scroll_sidebar_to_top()
        elif qn >= 18:
            self.scroll_sidebar_to_bottom()
        else:
            # Q14-17: need content scroll from Q13
            return self._navigate_to_gap_question(qn)

        positions = self.get_sidebar_positions()
        if qn in positions:
            pyautogui.click(SIDEBAR_X, positions[qn])
            time.sleep(0.5)
            return True

        # If not found in expected group, try scrolling further
        if qn <= 13:
            # Should be in top group, might need slight scroll
            for _ in range(5):
                pyautogui.moveTo(SIDEBAR_X, SIDEBAR_SCROLL_Y)
                pyautogui.scroll(SIDEBAR_SCROLL_DOWN)
                time.sleep(0.05)
            time.sleep(0.2)
        else:
            for _ in range(5):
                pyautogui.moveTo(SIDEBAR_X, SIDEBAR_SCROLL_Y)
                pyautogui.scroll(SIDEBAR_SCROLL_UP)
                time.sleep(0.05)
            time.sleep(0.2)

        positions = self.get_sidebar_positions()
        if qn in positions:
            pyautogui.click(SIDEBAR_X, positions[qn])
            time.sleep(0.5)
            return True

        return False

    def _navigate_to_gap_question(self, qn: int) -> bool:
        """Navigate to Q14-17 by going to Q13 then scrolling content area."""
        if not self.navigate_via_sidebar(13):
            return False

        # Scroll content down to find the target question
        scroll_steps = {14: 200, 15: 400, 16: 600, 17: 800}
        amount = scroll_steps.get(qn, 400)

        pyautogui.moveTo(CONTENT_X, CONTENT_SCROLL_Y)
        for _ in range(max(1, amount // 150)):
            pyautogui.scroll(-150)
            time.sleep(0.03)
        time.sleep(0.2)

        # Verify we're at the right question
        content = self.capture()
        for line in content.split('\n'):
            if f'{qn}.' in line and ('判断' in line or '单选' in line):
                return True
        return False

    # ================================================================
    # Radio Button Detection & Clicking
    # ================================================================

    def find_tf_radios(self, content: str) -> list:
        """Find TF radio button pairs. Each pair is (true_radio, false_radio).
        True radio is at X≈526 (left), False at X≈566 (right).
        Returns list of ((x1,y1), (x2,y2)) pairs sorted by Y (top to bottom)."""
        radios = []
        for line in content.split('\n'):
            m = re.search(r'\[RadioButton\]@\((\d+),(\d+)\)', line)
            if m:
                x, y = int(m.group(1)), int(m.group(2))
                if 100 < y < 1050:
                    radios.append((x, y))

        # Deduplicate and sort by Y then X
        radios = sorted(set(radios), key=lambda p: (p[1], p[0]))

        # Group into pairs (two radios at approximately same Y)
        pairs = []
        i = 0
        while i < len(radios):
            # Find radios at the same Y level (±5px)
            group = [radios[i]]
            j = i + 1
            while j < len(radios) and abs(radios[j][1] - radios[i][1]) < 10:
                group.append(radios[j])
                j += 1

            if len(group) == 2:
                # Sort by X: left (smaller X) = TRUE, right (larger X) = FALSE
                group.sort(key=lambda p: p[0])
                pairs.append((group[0], group[1]))
            elif len(group) > 2:
                # MC option group — skip
                pass

            i = j if j > i + 1 else i + 1

        return pairs

    def find_mc_radio(self, content: str, letter: str) -> tuple:
        """Find MC radio button for a specific option letter.
        Returns (x, y) or None."""
        # Try RadioButton first
        for line in content.split('\n'):
            m = re.search(rf'\[RadioButton\]@\((\d+),(\d+)\).*x:\s*{letter}\s', line)
            if m:
                return (int(m.group(1)), int(m.group(2)))
        # Fallback: ListItem
        for line in content.split('\n'):
            m = re.search(rf'\[ListItem\]@\((\d+),(\d+)\).*x:\s*{letter}\s', line)
            if m:
                return (int(m.group(1)), int(m.group(2)))
        return None

    def click_radio(self, pos: tuple):
        """Click a radio button with proper offset."""
        pyautogui.click(pos[0] + RADIO_CLICK_OFFSET_X, pos[1] + RADIO_CLICK_OFFSET_Y)

    # ================================================================
    # Fill Functions
    # ================================================================

    def fill_tf(self, qn: int, answer_true: bool) -> bool:
        """Fill a TF question. Click the first visible TF pair's correct side.
        Returns True if counter changed (question was filled)."""
        before_counter = self.read_counter()

        if not self.navigate_via_sidebar(qn):
            return False

        time.sleep(0.3)
        content = self.capture()
        pairs = self.find_tf_radios(content)

        if not pairs:
            return False

        # Click the first pair (closest to question header = first visible TF pair)
        true_radio, false_radio = pairs[0]
        target = true_radio if answer_true else false_radio
        self.click_radio(target)
        time.sleep(0.3)

        after_counter = self.read_counter()
        return after_counter is not None and (before_counter is None or after_counter >= before_counter)

    def fill_mc(self, qn: int, letter: str) -> bool:
        """Fill an MC question. Click the radio for the target letter.
        Returns True if counter changed."""
        before_counter = self.read_counter()

        if not self.navigate_via_sidebar(qn):
            return False

        time.sleep(0.3)
        content = self.capture()
        pos = self.find_mc_radio(content, letter)

        if pos is None:
            # Try scrolling content a bit
            pyautogui.moveTo(CONTENT_X, 400)
            pyautogui.scroll(-200)
            time.sleep(0.15)
            content = self.capture()
            pos = self.find_mc_radio(content, letter)

        if pos:
            self.click_radio(pos)
            time.sleep(0.3)

        after_counter = self.read_counter()
        return after_counter is not None and (before_counter is None or after_counter >= before_counter)

    # ================================================================
    # Batch Fill
    # ================================================================

    def fill_all(self, answer_key: dict) -> dict:
        """
        Fill all answers in one pass. Uses two-group sidebar approach.
        answer_key format: {qnum: answer}
          - TF: answer is True/False (bool)
          - MC: answer is 'A'/'B'/'C'/'D' (str)
        Returns {qnum: 'saved'/'failed'/'skipped'}
        """
        results = {}
        all_qs = sorted(answer_key.keys())

        # Phase 1: Q1-13 (sidebar group 1)
        self.scroll_sidebar_to_top()
        for qn in all_qs:
            if qn > 13:
                break
            ans = answer_key[qn]
            if isinstance(ans, bool):
                results[qn] = 'saved' if self.fill_tf(qn, ans) else 'failed'
            else:
                results[qn] = 'saved' if self.fill_mc(qn, ans) else 'failed'

        # Phase 2: Q14-17 (content scroll gap)
        for qn in all_qs:
            if 14 <= qn <= 17:
                ans = answer_key[qn]
                if isinstance(ans, bool):
                    results[qn] = 'saved' if self.fill_tf(qn, ans) else 'failed'
                else:
                    results[qn] = 'saved' if self.fill_mc(qn, ans) else 'failed'

        # Phase 3: Q18-30 (sidebar group 2)
        self.scroll_sidebar_to_bottom()
        for qn in all_qs:
            if qn < 18:
                continue
            ans = answer_key[qn]
            if isinstance(ans, bool):
                results[qn] = 'saved' if self.fill_tf(qn, ans) else 'failed'
            else:
                results[qn] = 'saved' if self.fill_mc(qn, ans) else 'failed'

        # Verify with counter
        final_counter = self.read_counter()
        expected = len(answer_key)
        saved = sum(1 for v in results.values() if v == 'saved')
        failed = [q for q, v in results.items() if v == 'failed']

        print(f'Counter: {final_counter}/{expected} | Saved: {saved}/{len(results)} | Failed: {failed}')

        return {
            'results': results,
            'failed': failed,
            'counter': final_counter,
            'expected': expected,
        }


# ================================================================
# Quick exam function
# ================================================================

def quick_exam(output_dir: str, answer_key: dict,
               total_questions: int = 30, ps1_path: str = None) -> dict:
    """
    One-call exam fill.

    Args:
        output_dir: Path to exam_output directory
        answer_key: {qnum: True/False for TF, 'A'/'B'/'C'/'D' for MC}
        total_questions: Expected question count
        ps1_path: Path to _capture.ps1

    Returns:
        dict with 'results', 'failed', 'counter'
    """
    filler = ExamFiller(output_dir, ps1_path)

    print(f'Filling {total_questions} questions...')
    result = filler.fill_all(answer_key)
    return result
