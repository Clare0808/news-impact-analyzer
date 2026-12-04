import os
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from wordcloud import WordCloud


PALETTE = ("#123B58", "#285F79", "#638996", "#A74F35", "#C66A43", "#967347")


def palette_color(word, *_args, **_kwargs) -> str:
    index = sha256(word.encode("utf-8")).digest()[0] % len(PALETTE)
    return PALETTE[index]


def render_word_cloud(frequencies: dict[str, int]) -> bytes:
    font_setting = os.getenv("WORD_CLOUD_FONT", "").strip()
    font = Path(font_setting) if font_setting else None
    if font is None and any(not term.isascii() for term in frequencies):
        fonts = (
            Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "msjh.ttc",
            Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        )
        font = next((candidate for candidate in fonts if candidate.is_file()), None)
        if font is None:
            raise ValueError("找不到中文字型，請設定後端 WORD_CLOUD_FONT。")
    try:
        cloud = WordCloud(
            font_path=str(font) if font else None,
            width=800,
            height=420,
            background_color="#FBF4E8",
            color_func=palette_color,
            random_state=30,
            prefer_horizontal=1,
        ).generate_from_frequencies(frequencies)
        output = BytesIO()
        cloud.to_image().save(output, format="PNG")
        return output.getvalue()
    except OSError:
        raise ValueError("無法讀取文字雲字型，請檢查後端 WORD_CLOUD_FONT。") from None
