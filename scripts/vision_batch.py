"""
Batch vision.js analysis for circuit/image questions with cross-validation.
"""
import subprocess, os, json, time


def analyze_question(image_path: str, prompt: str,
                     vision_js: str = None, timeout: int = 60) -> str:
    """
    Run vision.js on a single image.
    Returns the model's answer text (may be truncated).
    """
    if vision_js is None:
        vision_js = os.path.join(os.getcwd(), 'vision.js')

    result = subprocess.run(
        ['node', vision_js, image_path, prompt],
        capture_output=True, timeout=timeout, text=True
    )
    return result.stdout.strip()


def cross_validate(image_path: str, question_num: int,
                   prompts: list = None, vision_js: str = None,
                   runs: int = 2) -> dict:
    """
    Run vision.js multiple times with different prompts for cross-validation.
    Returns:
        {
            'question': question_num,
            'results': [list of answers],
            'consensus': answer if all runs agree else None,
            'confidence': 'high' if all agree, 'low' if mixed
        }
    """
    if prompts is None:
        prompts = [
            f"电路分析单选题。仔细看图，只回答选项字母 A B C D，不要解释。",
            f"电路题。看电路图选答案，只输出A/B/C/D其中一个字母。",
        ]

    results = []
    for i, prompt in enumerate(prompts[:runs]):
        answer = analyze_question(image_path, prompt, vision_js)
        # Extract single letter answer
        import re
        m = re.search(r'\b([A-D])\b', answer)
        if m:
            results.append(m.group(1))
        else:
            results.append(answer[:1] if answer else '?')
        time.sleep(1)  # Rate limiting

    # Find consensus
    from collections import Counter
    counts = Counter(results)
    most_common = counts.most_common(1)[0]

    consensus = None
    confidence = 'none'

    if most_common[1] >= runs:  # All runs agree
        consensus = most_common[0]
        confidence = 'high'
    elif most_common[1] >= runs - 1 and runs >= 3:  # Most agree
        consensus = most_common[0]
        confidence = 'medium'
    elif most_common[1] >= 2:  # Plurality
        consensus = most_common[0]
        confidence = 'low'

    return {
        'question': question_num,
        'results': results,
        'consensus': consensus,
        'confidence': confidence,
        'counts': dict(counts)
    }


def batch_analyze(image_dir: str, question_nums: list,
                  vision_js: str = None, runs: int = 2) -> list:
    """
    Analyze multiple circuit questions with cross-validation.
    image_dir: directory containing fresh_q{N}.png files
    Returns list of result dicts.
    """
    results = []
    for qn in question_nums:
        image_path = os.path.join(image_dir, f'fresh_q{qn}.png')
        if not os.path.exists(image_path):
            print(f'Missing image for Q{qn}')
            results.append({
                'question': qn,
                'consensus': None,
                'confidence': 'none',
                'error': 'no image'
            })
            continue

        result = cross_validate(image_path, qn, runs=runs, vision_js=vision_js)
        results.append(result)
        print(f"Q{qn}: {result['results']} -> {result['consensus']} ({result['confidence']})")

    return results
