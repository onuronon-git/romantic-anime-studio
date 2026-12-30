"""The text of a card without its marks (*accent*, !big!, lines)."""
import re
def plain(t): return re.sub(r'\s+', ' ', re.sub(r'(?<!\w)[!*~]|[*~](?!\w)', ' ', ' '.join(map(str, t)) if isinstance(t, (list, tuple)) else str(t or '')).replace('\n', ' ')).strip()
