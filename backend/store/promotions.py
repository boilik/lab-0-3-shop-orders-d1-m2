from decimal import Decimal, ROUND_HALF_UP
from django.utils import timezone
from .models import Promo


class OrderError(Exception):
    """Проверка покупки завершилась отказом."""


def promotion(code, total, lock=False):
    if not code:
        return None, Decimal("0")
    offers = Promo.objects.select_for_update() if lock else Promo.objects.all()
    promo = offers.filter(code=code).first()
    now = timezone.now()
    if not promo:
        raise OrderError("Промокод не найден.")
    if not promo.active:
        raise OrderError("Промокод отключён.")
    if now < promo.starts:
        raise OrderError("Промокод ещё не действует.")
    if now >= promo.ends:
        raise OrderError("Срок действия промокода истёк.")
    if promo.used >= promo.limit:
        raise OrderError("Лимит использований промокода исчерпан.")
    if total < promo.minimum:
        raise OrderError(f"Минимальная сумма по этому коду — {promo.minimum} ₽.")
    value = promo.amount if promo.kind == "fixed" else total * promo.amount / 100
    return promo, min(total, value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
