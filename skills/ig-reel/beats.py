#!/usr/bin/env python3
"""
Fixed beats.py - Beat counter for Instagram Reel hook scoring.

Fix: Proper name detection now correctly handles capitalised words
that start new sentences after ., !, or ? within the same line.
"""

import sys
import re

# Spoken number words and their values
NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
    "ninety": 90,
}

# Regex for digit detection
DIGIT_RE = re.compile(r'\d')

# Regex for spoken number words (word boundary to avoid partial matches)
WORD_RE = re.compile(r'\b(' + '|'.join(NUMBER_WORDS.keys()) + r')\b', re.IGNORECASE)

# Regex for proper name: capitalised word that does NOT follow .!? followed by space
# Within a line, uses negative lookbehind same as detect.py
# This ensures words like "Now" after ". " are not counted as proper names
PROPER_RE = re.compile(r'(?<![.!?]\s)([A-Z][a-zA-Z0-9]+)')


def _is_capitalised_at_start_of_line(line, match):
    """Check if a match is at the start of the (stripped) line."""
    lstripped = line.lstrip()
    return match == lstripped[:len(match)]


def _line_ends_with_sentence(line):
    """Check if a line ends with ., !, or ?."""
    stripped = line.rstrip()
    return stripped.endswith(('.', '!', '?'))


def _starts_new_sentence_after_dot_space(line, word):
    """Check if a capitalised word starts a new sentence after . @end of line segment.
    
    A word starts a new sentence if it follows '. ' (period + space) somewhere
    before it in the line. This distinguishes sentence-starting capitalised words
    from proper names embedded in the middle of a sentence.
    """
    pos = line.find(word)
    if pos <= 0:
        return False  # Word is at or before start of line
    
    # Check the character immediately before the word
    char_before = line[pos - 1]
    
    # If the character before the word is a space, and the character before that is .,
    # then the word follows '. ' and starts a new sentence
    if char_before == ' ' and pos >= 2 and line[pos - 2] == '.':
        return True
    
    return False


def count_concrete(line, prev_ended_with_sentence=False):
    """Count the number of concrete markers in a line.

    Args:
        line: The text line to analyze
        prev_ended_with_sentence: If True, the previous line ended with ., !, or ?
            This affects proper name detection - a capitalised word at the start
            of this line following a sentence ending should NOT be counted.

    Returns the count of concrete markers found:
    - Digits
    - Spoken number words
    - Proper names (capitalised words not after .!?)
    """
    count = 0

    # Check for digits
    if DIGIT_RE.search(line):
        count += 1

    # Check for spoken number words (case-insensitive)
    if WORD_RE.search(line):
        count += 1

    # Check for proper names (capitalised words not after .!?)
    # The lookbehind (?<![.!?]\s) ensures we don't count a capitalised word
    # that starts a new sentence after a period/exclamation/question
    # If the previous line ended with a sentence, we skip a capitalised word
    # at the start of this line since it's just a sentence continuation
    # Additionally, we check within the line if a capitalised word follows . @end of sentence
    has_proper_name = False
    matches = PROPER_RE.findall(line)
    for m in matches:
        # Check if this match is at the start of the line
        at_start = _is_capitalised_at_start_of_line(line, m)
        
        # If the match is at the start of the line, check if the line ends
        # with sentence-ending punctuation (indicating a new sentence start)
        if at_start and _line_ends_with_sentence(line):
            # A capitalised word at the start of a line that ends with .!? 
            # suggests it's starting a new sentence, not a proper name
            # However, we need to check the context more carefully
            pass  # The PROPER_RE lookbehind already handles most cases
        
        # If prev_ended_with_sentence and match is at start of line, skip
        if prev_ended_with_sentence and at_start:
            lstripped = line.lstrip()
            if m == lstripped[:len(m)]:
                # It's a capitalised word at start of line after sentence ending - skip
                continue
        
        # NEW: Check if the capitalised word follows .  within the line
        # This handles the case where a capitalised word starts a new sentence
        # after .  within the same line (e.g., "Now" in "Proposals took forever. Now...")
        if _starts_new_sentence_after_dot_space(line, m):
            # This word starts a new sentence after . , not a proper name
            continue
        
        has_proper_name = True
        break

    if has_proper_name:
        count += 1

    return count


def _find_markers(line, prev_ended_with_sentence=False):
    """Find which concrete markers are present in a line.

    Args:
        line: The text line to analyze
        prev_ended_with_sentence: If True, the previous line ended with ., !, or ?
            Affects proper name detection same as count_concrete.

    Returns list of marker strings found in the line.
    """
    markers = []

    # Check for digits
    if DIGIT_RE.search(line):
        markers.append("digit")

    # Check for spoken number words (case-insensitive)
    if WORD_RE.search(line):
        markers.append("number_word")

    # Check for proper names (capitalised words not after .!?)
    # Same logic as count_concrete - skip if at start of line after sentence ending
    has_proper_name = False
    matches = PROPER_RE.findall(line)
    for m in matches:
        if prev_ended_with_sentence:
            lstripped = line.lstrip()
            if m == lstripped[:len(m)]:
                continue
        # NEW: Check if the capitalised word follows .  within the line
        if _starts_new_sentence_after_dot_space(line, m):
            # This word starts a new sentence after . , not a proper name
            continue
        has_proper_name = True
        break

    if has_proper_name:
        markers.append("proper_name")

    return markers


def detect_beats(text):
    """Detect beats from input text, one per line.

    Returns a dict with beat numbers, concrete counts, and specificity.
    """
    lines = [l.strip() for l in text.strip().split('\n') if l.strip()]

    if not lines:
        return {"beats": [], "specificity": 0.0, "concrete_markers": 0, "total_lines": 0}

    beat_data = []
    concrete_total = 0

    # Track whether the previous line ended with sentence-ending punctuation
    prev_ended_with_sentence = False

    for i, line in enumerate(lines, 1):
        concrete = count_concrete(line, prev_ended_with_sentence)
        concrete_total += concrete
        beat_data.append({
            "beat": i,
            "line": line,
            "concrete": concrete,
            "concrete_markers": _find_markers(line, prev_ended_with_sentence)
        })

        # Update: did this line end with ., !, or ?
        # Check if the stripped line ends with ., !, or ?
        stripped = line.rstrip()
        prev_ended_with_sentence = stripped.endswith(('.', '!', '?'))

    specificity = concrete_total / len(lines) if lines else 0.0

    return {
        "beats": beat_data,
        "specificity": round(specificity, 2),
        "concrete_markers": concrete_total,
        "total_lines": len(lines),
    }


def main():
    """Main entry point: read from stdin or file argument."""
    if len(sys.argv) < 2:
        print("Usage: beats.py <file> [--hook HOOK]")
        sys.exit(1)

    filepath = sys.argv[1]

    # Check for --hook flag (not used in this implementation but kept for compat)
    hook = None
    if len(sys.argv) >= 4 and sys.argv[2] == "--hook":
        hook = sys.argv[3]

    try:
        with open(filepath, 'r') as f:
            text = f.read()
    except FileNotFoundError:
        print(f"Error: File not found: {filepath}")
        sys.exit(1)

    result = detect_beats(text)

    print(f"Specificity: {result['specificity']}")
    print(f"Concrete markers: {result['concrete_markers']}/{result['total_lines']}")
    for beat in result["beats"]:
        markers = beat["concrete_markers"] if beat["concrete_markers"] else ["(none)"]
        print(f"Beat {beat['beat']}: \"{beat['line']}\" -> concrete={beat['concrete']} [{', '.join(markers)}]")


if __name__ == "__main__":
    main()
