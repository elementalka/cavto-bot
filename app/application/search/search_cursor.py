#app/application/search/search_cursor.py
from dataclasses import dataclass, field

@dataclass
class SearchCursor:
    seen_urls: set[str] = field(default_factory=set)
    page: int = 1
    exhausted: bool = False