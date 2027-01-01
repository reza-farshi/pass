import itertools
import re
from pathlib import Path
from typing import Iterator

SEPARATORS = ["", "_", "-", "@", "#", "."]

# Common abbreviations dictionary for frequent words
COMMON_ABBR = {
    "password": ["pwd", "pswd"],
    "security": ["sec", "scrt"],
    "university": ["uni", "univ"],
    "computer": ["cmp", "comp"],
    "programming": ["prg", "prog"],
    "tehran": ["thr", "thrn"],
    "iran": ["ir"],
    "admin": ["adm"],
    "network": ["net", "nwk"],
    "database": ["db"],
}

# Mapping table for converting letters to Leet Speak characters
LEET_TABLE = str.maketrans({
    "a": "@",
    "e": "3",
    "i": "1",
    "o": "0",
    "s": "$",
})

VOWELS = set("aeiou")
LARGE_OUTPUT_THRESHOLD = 500_000
MAX_ABBR_PER_WORD = 2


def parse_keywords(raw_input: str) -> list[str]:
    """Split input by English/Persian commas and deduplicate case-insensitively."""
    parts = re.split(r"[,،]+", raw_input)
    seen: set[str] = set()
    keywords: list[str] = []

    for part in parts:
        word = part.strip()
        if not word:
            continue
        key = word.lower()
        if key not in seen:
            seen.add(key)
            keywords.append(word)

    return keywords


def get_abbreviations(word: str) -> list[str]:
    """Return up to MAX_ABBR_PER_WORD smart abbreviations for a word."""
    lower = word.lower()
    abbrs: list[str] = []

    if lower in COMMON_ABBR:
        abbrs.extend(COMMON_ABBR[lower])
    elif len(lower) >= 6 and lower.isalpha():
        # Prefix + consonant-only shortening as offline rule-based fallback
        consonants = lower[0] + "".join(ch for ch in lower[1:] if ch not in VOWELS)
        prefix = lower[:3]
        for candidate in (prefix, consonants):
            if candidate != lower and len(candidate) >= 2 and candidate not in abbrs:
                abbrs.append(candidate)

    return abbrs[:MAX_ABBR_PER_WORD]


def build_variants(word: str, use_abbr: bool, use_leet: bool) -> list[str]:
    """Build all unique variants for a single keyword based on enabled rules."""
    base_words: list[str] = [word]
    if use_abbr:
        base_words.extend(get_abbreviations(word))

    seen: set[str] = set()
    variants: list[str] = []

    for item in base_words:
        if item not in seen:
            seen.add(item)
            variants.append(item)

        if use_leet:
            leet_item = item.lower().translate(LEET_TABLE)
            if leet_item not in seen:
                seen.add(leet_item)
                variants.append(leet_item)

    return variants


def estimate_total(
    variant_lists: list[list[str]],
    min_w: int,
    max_w: int,
) -> int:
    """Compute the exact number of passwords that will be generated."""
    total = 0
    num_seps = len(SEPARATORS)

    for length in range(min_w, max_w + 1):
        sep_combos = num_seps ** (length - 1) if length > 1 else 1
        for perm_indices in itertools.permutations(range(len(variant_lists)), length):
            variant_combos = 1
            for idx in perm_indices:
                variant_combos *= len(variant_lists[idx])
            total += variant_combos * sep_combos

    return total


def generate_passwords(
    variant_lists: list[list[str]],
    min_w: int,
    max_w: int,
) -> Iterator[str]:
    """Yield password combinations using permutations, variants, and separators."""
    for length in range(min_w, max_w + 1):
        sep_product = (
            list(itertools.product(SEPARATORS, repeat=length - 1))
            if length > 1
            else [()]
        )
        for perm_indices in itertools.permutations(range(len(variant_lists)), length):
            selected_variants = [variant_lists[i] for i in perm_indices]
            for word_combo in itertools.product(*selected_variants):
                for seps in sep_product:
                    if not seps:
                        yield word_combo[0]
                    else:
                        parts = [word_combo[0]]
                        for sep, word in zip(seps, word_combo[1:]):
                            parts.append(sep)
                            parts.append(word)
                        yield "".join(parts)


def ask_int(prompt: str, min_val: int, max_val: int) -> int:
    """Prompt until the user enters a valid integer within [min_val, max_val]."""
    while True:
        raw = input(prompt).strip()
        try:
            value = int(raw)
        except ValueError:
            print(f"Please enter a valid number between {min_val} and {max_val}.")
            continue
        if min_val <= value <= max_val:
            return value
        print(f"Value must be between {min_val} and {max_val}.")


def ask_yes_no(prompt: str) -> bool:
    """Prompt for a y/n answer."""
    while True:
        answer = input(prompt).strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please enter 'y' or 'n'.")


def main() -> None:
    raw = input("Enter keywords separated by commas (,): ")
    keywords = parse_keywords(raw)

    if not keywords:
        print("No valid keywords entered. Exiting.")
        return

    print(f"Unique keywords count: {len(keywords)}")

    min_w = ask_int(
        f"Minimum number of words per password (1 to {len(keywords)}): ",
        1,
        len(keywords),
    )
    max_w = ask_int(
        f"Maximum number of words per password ({min_w} to {len(keywords)}): ",
        min_w,
        len(keywords),
    )

    use_abbr = ask_yes_no("Enable smart abbreviation for long words? (y/n): ")
    use_leet = ask_yes_no("Enable Leet Speak character substitution? (y/n): ")

    variant_lists = [build_variants(w, use_abbr, use_leet) for w in keywords]
    estimated = estimate_total(variant_lists, min_w, max_w)
    print(f"\nExact number of generated passwords: {estimated:,}")

    if estimated > LARGE_OUTPUT_THRESHOLD:
        confirm = ask_yes_no(
            "That's a very large number and the file might get heavy. Continue? (y/n): "
        )
        if not confirm:
            print("Operation cancelled.")
            return

    # Save next to this script so it works regardless of the terminal working directory
    script_dir = Path(__file__).resolve().parent
    output_file = script_dir / "passwords.txt"

    count = 0
    with open(output_file, "w", encoding="utf-8") as f:
        for pwd in generate_passwords(variant_lists, min_w, max_w):
            f.write(pwd + "\n")
            count += 1

    print(f"Done! Exactly {count:,} passwords saved to '{output_file}'.")


if __name__ == "__main__":
    main()
