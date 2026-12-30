"""글자 수 계산과 PDF 텍스트 추출."""

import re

import pymupdf

MAX_PDF_PAGES = 30


class PdfError(Exception):
    """사용자에게 그대로 보여 줄 수 있는 PDF 처리 오류."""


def count_chars(text: str) -> tuple[int, int]:
    """(공백 포함, 공백 제외) 글자 수. 줄바꿈은 공백 한 글자로 센다."""
    text = text.replace("\r\n", "\n")
    return len(text), len(re.sub(r"\s", "", text))


def extract_pdf_text(data: bytes) -> str:
    try:
        document = pymupdf.open(stream=data, filetype="pdf")
    except (RuntimeError, ValueError) as e:
        raise PdfError("PDF 파일을 열 수 없습니다. 파일이 손상되지 않았는지 확인해 주세요.") from e

    with document:
        if document.needs_pass:
            raise PdfError("암호가 걸린 PDF입니다. 암호를 해제한 뒤 다시 올려 주세요.")
        if document.page_count > MAX_PDF_PAGES:
            raise PdfError(f"PDF는 {MAX_PDF_PAGES}쪽까지만 읽을 수 있습니다.")
        text = "\n".join(page.get_text() for page in document).strip()

    if not text:
        raise PdfError(
            "PDF에서 텍스트를 찾지 못했습니다. 스캔한 이미지라면 내용을 직접 입력해 주세요."
        )
    return text
