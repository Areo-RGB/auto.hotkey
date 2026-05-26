import sys
import re
import os

def clean_code(text):
    # 1. UTF BOM at start
    text = text.lstrip('\ufeff')

    # 2. Convert CRLF, CR, mixed endings to standard LF
    text = re.sub(r'\r\n|\r', '\n', text)

    # 3. Code block fences (Remove markdown blocks if user pasted from MD)
    text = re.sub(r'^\s*```(?:powershell|pwsh|sh|bash|shell|py|python|cmd|bat)?\s*\n', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\n\s*```\s*$', '\n', text)
    text = text.strip('\n')

    # 4. Zero-width characters & invisible weirdness
    zero_width_chars = [
        '\u200b', # zero width space
        '\u200c', # zero width non-joiner
        '\u200d', # zero width joiner
        '\ufeff', # zero width no-break space (BOM)
        '\u200e', # left-to-right mark
        '\u200f', # right-to-left mark
    ]
    for char in zero_width_chars:
        text = text.replace(char, '')

    # 5. Non-breaking spaces -> standard space
    nbsp_chars = ['\u00a0', '\u2007', '\u202f']
    for char in nbsp_chars:
        text = text.replace(char, ' ')

    # 6. Smart quotes -> standard quotes
    smart_double = ['“', '”', '„', '‟', '«', '»']
    for char in smart_double:
        text = text.replace(char, '"')
    smart_single = ['‘', '’', '‚', '‛', '‹', '›']
    for char in smart_single:
        text = text.replace(char, "'")

    # 7. Smart dashes -> standard dashes
    smart_dashes = ['—', '–', '‒', '―']
    for char in smart_dashes:
        text = text.replace(char, '-')

    # Split into lines for line-by-line processing
    lines = text.split('\n')
    cleaned_lines = []

    for line in lines:
        # 8. Remove prompt characters when obvious (e.g., PS C:\>, C:\>, $, or >)
        prompt_pattern = r'^(?:\s*PS\s+[A-Z]:\\[^>]*>\s*|\s*PS\s*>\s*|\s*[A-Z]:\\[^>]*>\s*|\s*>\s+|\s*\$\s+)'
        line = re.sub(prompt_pattern, '', line, flags=re.IGNORECASE)

        # 9. Trailing whitespace (also resolves PowerShell backtick trailing space)
        line = line.rstrip()

        # 10. Paths with accidental surrounding spaces inside quotes
        line = re.sub(r'"\s+([^"\s]+(?:\s+[^"\s]+)*)\s+"', r'"\1"', line)
        line = re.sub(r"'\s+([^'\s]+(?:\s+[^'\s]+)*)\s+'", r"'\1'", line)

        # 11. Multiple spaces between command arguments (outside of quotes)
        line = collapse_spaces_outside_quotes(line)

        cleaned_lines.append(line)

    # 12. Repeated empty lines (reduce excessive blank lines to max 1 consecutive empty line)
    final_lines = []
    prev_was_empty = False
    for line in cleaned_lines:
        if line.strip() == '':
            if not prev_was_empty:
                final_lines.append('')
                prev_was_empty = True
        else:
            final_lines.append(line)
            prev_was_empty = False

    # Join back
    text = '\n'.join(final_lines)

    # 13. Wrong quote around here-string markers (e.g. @" and "@ on their own lines)
    text = re.sub(r'(?m)^\s*@(["\'])\s*$', r'@\1', text)
    text = re.sub(r'(?m)^\s*(["\'])\s*@\s*$', r'\1@', text)

    # 14. Missing final newline
    text = text.strip() + '\n'

    return text

def collapse_spaces_outside_quotes(line):
    # Splits the line by quotes to avoid modifying spaces inside strings
    pattern = r'("[^"]*"|\'[^\']*\')'
    parts = re.split(pattern, line)
    for i in range(len(parts)):
        if i % 2 == 0:
            if i == 0:
                # Keep leading indentation of the command line, collapse spaces inside command arguments
                m = re.match(r'^(\s*)', parts[i])
                leading_space = m.group(1) if m else ''
                inner_part = parts[i][len(leading_space):]
                inner_part = re.sub(r'[ \t]{2,}', ' ', inner_part)
                parts[i] = leading_space + inner_part
            else:
                # Collapse all multiple spaces/tabs into a single space
                parts[i] = re.sub(r'[ \t]{2,}', ' ', parts[i])
    return ''.join(parts)

if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(1)
    file_path = sys.argv[1]
    if not os.path.exists(file_path):
        sys.exit(1)
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        cleaned = clean_code(content)
        
        # Write clean CRLF file for native Windows command compatibility
        with open(file_path, 'w', encoding='utf-8', newline='\r\n') as f:
            f.write(cleaned)
    except Exception as e:
        sys.exit(1)