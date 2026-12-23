"""Проверка двух ролей на запущенных Django и Vite после seed_demo."""
import os
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect

URL = os.getenv("STORE_URL", "http://127.0.0.1:5173")
OUT = os.getenv("REPORT_DIR")


def capture(page, name):
    if OUT:
        page.evaluate("window.scrollTo(0,0)")
        page.wait_for_timeout(350)
        page.screenshot(path=Path(OUT) / (name + ".png"), full_page=True)


def click(page, title):
    page.get_by_role("button", name=title, exact=True).click()


def fill(page, **values):
    for name, value in values.items():
        page.locator(f'input[name="{name}"]').fill(value)


def customer(page):
    page.goto(URL + "/register")
    fill(page, username="book_" + uuid4().hex[:10], password="Demo-Cloud-210!",
         birth_date="2000-01-01")
    click(page, "Создать аккаунт")
    page.get_by_placeholder("Название или автор").fill("гЕРой нашего")
    page.wait_for_url("**/?q=*")
    expect(page.locator("article")).to_have_count(1)
    page.get_by_label("Возраст").select_option("12")
    expect(page.locator("article")).to_have_count(1)
    copy = page.context.new_page()
    copy.goto(page.url)
    expect(copy.get_by_text("Герой нашего времени", exact=True)).to_be_visible()
    copy.close()
    capture(page, "filter")
    click(page, "В корзину")
    page.get_by_text("Корзина · 1", exact=True).click()
    page.get_by_label("Промокод").fill("LIST10")
    click(page, "Применить")
    expect(page.get_by_text("Итого · 441 ₽")).to_be_visible()
    page.reload()
    expect(page.get_by_text("Итого · 441 ₽")).to_be_visible()
    capture(page, "cart")
    click(page, "К оформлению")
    fill(page, recipient="Анна", phone="+79000000000", address="Книжная, 7")
    capture(page, "shipping")
    click(page, "Оформить заказ")
    page.wait_for_url("**/orders/*")
    order_id = page.url.rsplit("/", 1)[1]
    expect(page.get_by_text("Новый", exact=True)).to_be_visible()
    capture(page, "receipt")
    page.get_by_text("Личный кабинет", exact=True).click()
    expect(page.get_by_text("Заказ №" + order_id + " ·", exact=False)).to_be_visible()
    capture(page, "history")
    print("Покупатель оформил заказ №" + order_id)
    return order_id


def manager(page, order_id):
    page.goto(URL + "/staff/orders")
    fill(page, username="manager", password="Staff-demo-2026!")
    click(page, "Войти")
    page.get_by_label("Статус").select_option("new")
    page.locator(f'a[href="/staff/orders/{order_id}"]').click()
    capture(page, "staffOrder")
    page.once("dialog", lambda dialog: dialog.accept())
    click(page, "Подтвердить")
    expect(page.get_by_text("Подтверждён", exact=True)).to_be_visible()
    capture(page, "confirmed")
    print("Сотрудник подтвердил заказ №" + order_id)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL") or None)
        buyer, staff = browser.new_context().new_page(), browser.new_context().new_page()
        buyer.set_default_timeout(10000)
        staff.set_default_timeout(10000)
        number = customer(buyer)
        manager(staff, number)
        buyer.reload()
        expect(buyer.get_by_text("Подтверждён", exact=True)).to_be_visible()
        print("Новый статус виден покупателю. Оба сценария пройдены.")
        browser.close()
