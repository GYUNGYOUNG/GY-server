import pymupdf
import pytest

from app.text import MAX_PDF_PAGES, PdfError, count_chars, extract_pdf_text


def make_pdf(*pages: str, **save_options) -> bytes:
    with pymupdf.open() as document:
        for text in pages:
            page = document.new_page()
            if text:
                page.insert_text((72, 72), text, fontname="korea")
        return document.tobytes(**save_options)


def test_count_chars():
    assert count_chars("가 나\r\n다") == (5, 3)
    assert count_chars("") == (0, 0)


def test_extracts_every_page_in_order():
    text = extract_pdf_text(make_pdf("첫 번째 경험", "두 번째 경험"))
    assert text.index("첫 번째 경험") < text.index("두 번째 경험")


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"", "열 수 없습니다"),
        (b"not a pdf", "열 수 없습니다"),
        (make_pdf(""), "텍스트를 찾지"),
        (make_pdf(*["a"] * (MAX_PDF_PAGES + 1)), "쪽까지만"),
        (
            make_pdf("비밀", encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="a", owner_pw="b"),
            "암호",
        ),
    ],
)
def test_unreadable_pdf(data, message):
    with pytest.raises(PdfError, match=message):
        extract_pdf_text(data)
