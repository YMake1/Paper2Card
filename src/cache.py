import os
import hashlib
import pickle
from dataclasses import dataclass
from typing import Any, Optional, List

# dataclass to hold intermediate analysis results
@dataclass
class DocumentAnalysisCache:
    pages_text: List[str]
    maxKeyterms: int
    blocks_list: Any
    title: str
    authors: Any
    abstract: str
    terms_and_scores: Any
    top_k_terms_scores: Any
    blocks_data: Any
    resized_data: Any
    filtered_imgs: Any
    img_positions: Any
    img_positions_extended: Any
    max_x_doccard: int
    max_y_doccard: int
    free_space_rectangles: Any
    sorted_rectangles: Any

# compute SHA-256 hash of a PDF file
def pdf_hash(pdf_path: str) -> str:
    h = hashlib.sha256()
    with open(pdf_path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()

# cache the doccard using the SHA-256 hash as the key
class DocCardCache:
    CACHE_DIR = "cache"
    @staticmethod
    def _ensure_cache_dir() -> None:
        os.makedirs(DocCardCache.CACHE_DIR, exist_ok=True)
    @staticmethod
    def _cache_path(key: str) -> str:
        return os.path.join(DocCardCache.CACHE_DIR, key)
    @staticmethod
    def save(key: str, data: Any) -> None:
        DocCardCache._ensure_cache_dir()
        path = DocCardCache._cache_path(key)
        with open(path, "wb") as f:
            pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
    @staticmethod
    def load(key: str) -> Optional[Any]:
        path = DocCardCache._cache_path(key)
        if not os.path.exists(path):
            return None
        try:
            with open(path, "rb") as f:
                return pickle.load(f)
        except Exception:
            return None
