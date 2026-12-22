# feature_extractor.py
from urllib.parse import urlparse
import numpy as np


def extract_url_features(url: str, feature_cols: list[str]) -> dict[str, float]:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    path = parsed.path or ""
    query = parsed.query or ""

    # Start with NaN so any schema column not yet wired stays missing rather than 0
    feats = {col: np.nan for col in feature_cols}

    lexical_defaults = {
        "length_url": float(len(url)),
        "length_hostname": float(len(host)),
        "nb_dots": float(url.count(".")),
        "nb_hyphens": float(url.count("-")),
        "nb_at": float(url.count("@")),
        "nb_qm": float(url.count("?")),
        "nb_and": float(url.count("&")),
        "nb_eq": float(url.count("=")),
        "nb_slash": float(url.count("/")),
        "nb_www": float(host.startswith("www.")),
        "https_token": float("https" in host),
        "ratio_digits_url": float(sum(c.isdigit() for c in url)) / max(len(url), 1),
        "ratio_digits_host": float(sum(c.isdigit() for c in host)) / max(len(host), 1),
        "tld_in_path": float(any(part in path.lower() for part in (".com", ".net", ".org", ".ru", ".tk"))),
        "suspecious_tld": float(host.endswith((".tk", ".ml", ".ga", ".cf", ".gq", ".xyz", ".top"))),
        "query_length": float(len(query)),
    }

    for key, val in lexical_defaults.items():
        if key in feats:
            feats[key] = val

    return feats