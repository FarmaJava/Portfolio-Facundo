"""Canonical text comparisons independent of SQLite/MariaDB default collations."""
import unicodedata


def canonical_text(value):
    decomposed = unicodedata.normalize('NFKD', value or '')
    without_marks = ''.join(character for character in decomposed
                            if not unicodedata.combining(character))
    return without_marks.casefold().strip()
