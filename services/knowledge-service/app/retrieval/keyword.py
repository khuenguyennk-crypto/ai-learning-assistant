"""Tìm kiếm theo TỪ KHÓA (BM25) - tự cài đặt, không cần thư viện ngoài."""

import math
import re
import unicodedata
from collections import Counter, defaultdict


def fold(text):
    """Chữ thường + bỏ dấu tiếng Việt ("Ngày" -> "ngay") để khớp cả khi gõ thiếu dấu."""
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def tokenize(text):
    """Từ đơn + cặp 2 từ liền nhau. "22-7-1954" -> 22, 7, 1954, "22 7", "7 1954"."""
    words = re.findall(r"\w+", fold(text))
    return words + [f"{a} {b}" for a, b in zip(words, words[1:])]


class BM25Index:
    def __init__(self, texts, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.postings = defaultdict(list)  # từ -> [(vị trí đoạn, số lần xuất hiện)]
        self.lengths = []
        for i, text in enumerate(texts):
            tokens = tokenize(text)
            self.lengths.append(len(tokens))
            for term, tf in Counter(tokens).items():
                self.postings[term].append((i, tf))
        self.avg_length = (sum(self.lengths) / len(self.lengths)) if self.lengths else 0

    def search(self, query, k):
        """Trả về [(vị trí đoạn, điểm BM25)] giảm dần, chỉ các đoạn có chứa từ khóa."""
        n = len(self.lengths)
        scores = defaultdict(float)
        for term in set(tokenize(query)):
            postings = self.postings.get(term)
            if not postings:
                continue
            idf = math.log(1 + (n - len(postings) + 0.5) / (len(postings) + 0.5))
            for i, tf in postings:
                norm = 1 - self.b + self.b * self.lengths[i] / self.avg_length
                scores[i] += idf * tf * (self.k1 + 1) / (tf + self.k1 * norm)
        return sorted(scores.items(), key=lambda item: item[1], reverse=True)[:k]
