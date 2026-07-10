from app.main import parse_status


def page(main_period: str) -> bytes:
    html = f'<html><body><div id="w1"></div><div id="w2">{main_period}</div></body></html>'
    return html.encode("windows-1251")


def test_released_in_main_period() -> None:
    html = page(
        '<div class="row">'
        '<div class="text-right">Физика</div>'
        '<div class="text-left"><span>Результаты размещены </span>23 июня 2026</div>'
        "</div>"
    )
    assert parse_status(html) == (True, "23 июня 2026")


def test_ignores_subject_in_early_period() -> None:
    html = (
        '<div id="w1"><div class="row">'
        '<div>Физика</div><div>Результаты размещены 1 апреля 2026</div>'
        '</div></div><div id="w2"><div class="row"><div>Математика</div><div>18 июня</div></div></div>'
    ).encode("windows-1251")
    assert parse_status(html) == (False, None)


def test_subject_without_publication_marker_is_not_released() -> None:
    html = page(
        '<div class="row"><div>Физика</div><div>ожидается</div></div>'
    )
    assert parse_status(html) == (False, None)


def test_released_when_later_subject_occurrence_is_published() -> None:
    html = page(
        '<div class="row"><div>Физика</div><div>ожидается</div></div>'
        '<div class="row"><div>Физика</div>'
        '<div>Результаты размещены 1 июля 2026</div></div>'
    )
    assert parse_status(html) == (True, "1 июля 2026")
