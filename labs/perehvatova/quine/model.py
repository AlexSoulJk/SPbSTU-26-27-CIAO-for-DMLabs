"""Операции из отчёта: склеивание, покрытие, стоимость и выбор подмножества."""


def parse_input(n_text: str, terms_text: str) -> tuple[int, tuple[str, ...]]:
    n_text = n_text.strip()
    if not n_text:
        raise ValueError("Введите число переменных")
    try:
        n = int(n_text)
    except ValueError as error:
        raise ValueError("Число переменных должно быть целым") from error
    if n < 1:
        raise ValueError("Число переменных должно быть положительным")
    terms = terms_text.replace(",", " ").split()
    if any(len(t) != n or set(t) - {"0", "1"} for t in terms):
        raise ValueError(f"Каждый набор должен состоять ровно из {n} символов 0/1")
    return n, tuple(dict.fromkeys(terms))


def can_glue(a: str, b: str) -> bool:
    differences = 0
    for x, y in zip(a, b):
        if x != y:
            if "*" in (x, y):
                return False
            differences += 1
    return differences == 1


def glue(a: str, b: str) -> str:
    return "".join(x if x == y else "*" for x, y in zip(a, b))


def covers(terms: tuple[str, ...], minterms: tuple[str, ...]) -> bool:
    return all(any(all(a == "*" or a == bit for a, bit in zip(term, x))
                   for term in terms) for x in minterms)


def cost(terms: tuple[str, ...]) -> int:
    return sum(c != "*" for term in terms for c in term)


def subset(primes: tuple[str, ...], mask: int) -> tuple[str, ...]:
    return tuple(term for k, term in enumerate(primes) if mask & (1 << k))


def expression(terms: tuple[str, ...]) -> str:
    if not terms:
        return "0"
    pieces = []
    for term in terms:
        factors = [f"¬x{k+1}" if c == "0" else f"x{k+1}"
                   for k, c in enumerate(term) if c != "*"]
        pieces.append(" ∧ ".join(factors) if factors else "1")
    return " ∨ ".join(f"({p})" for p in pieces)
