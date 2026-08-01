from dataclasses import dataclass


@dataclass(frozen=True)
class CatalogCard:
    article: str
    sizes: tuple[tuple[str, int], ...]
    values: dict[str, object]

    @classmethod
    def from_mapping(cls, card: dict[str, object]) -> "CatalogCard":
        raw_sizes = card.get("Размеры")
        if not isinstance(raw_sizes, str):
            raise ValueError("Размеры не заполнены")

        sizes: list[tuple[str, int]] = []
        for chunk in raw_sizes.split(","):
            part = chunk.strip()
            if not part:
                continue
            if ":" not in part:
                raise ValueError(f"Неверный формат: {part}")
            size, quantity = (value.strip() for value in part.split(":", 1))
            if not size or not quantity.isdigit():
                raise ValueError(f"Неверный формат: {part}")
            sizes.append((size, int(quantity)))
        if not sizes:
            raise ValueError("Размеры не заполнены")

        article = card.get("Артикул", "")
        return cls(article=str(article), sizes=tuple(sizes), values=dict(card))
