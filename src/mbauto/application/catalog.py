from mbauto.domain.catalog.models import CatalogCard


def build_catalog_rows(cards: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for raw_card in cards:
        card = CatalogCard.from_mapping(raw_card)
        for size, quantity in card.sizes:
            row = {
                key: value
                for key, value in card.values.items()
                if key != "Размеры"
            }
            row["Артикул"] = card.article
            row["Размер"] = size
            row["Количество"] = quantity
            rows.append(row)
    return rows
