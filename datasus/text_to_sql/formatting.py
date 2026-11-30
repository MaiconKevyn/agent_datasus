from decimal import Decimal, ROUND_HALF_UP, localcontext

from .query import QueryResult


PT_BR = str.maketrans(",.", ".,")


def display_value(value, places):
    if places is None or isinstance(value, bool) or not isinstance(value, (Decimal, int, float)):
        return value
    number = Decimal(str(value))
    if not number.is_finite():
        return value
    with localcontext() as ctx:
        ctx.rounding = ROUND_HALF_UP
        return format(number, f"z,.{places}f").translate(PT_BR)


def scalar_answer(plan: dict, res: QueryResult, attempts: int, places=None) -> str | None:
    spec = plan.get("escalar")
    if (not spec or attempts != 1 or res.truncated
            or res.columns != [spec["coluna"]] or len(res.rows) != 1):
        return None
    value = res.rows[0][0]
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        return None
    number = Decimal(str(value))
    label = spec["rotulo"].strip().rstrip(":")
    if not label or not number.is_finite():
        return None
    unit = spec["unidade"]
    if unit == "contagem" and number != number.to_integral_value():
        return None
    if places is not None:
        formatted = display_value(number, places)
    else:
        formatted = format(number, ",.2f" if unit == "reais" else ",f")
        if "." in formatted and unit != "reais":
            formatted = formatted.rstrip("0").rstrip(".")
        formatted = formatted.translate(PT_BR)
    if unit == "reais":
        formatted = f"R$ {formatted} (valor nominal)"
    else:
        formatted += {"percentual_0_100": "%", "pontos_percentuais": " p.p.",
                      "dias": " dias", "anos": " anos"}.get(unit, "")
    return " ".join([f"{label}: {formatted}.", *plan.get("assumptions", [])]).strip()
