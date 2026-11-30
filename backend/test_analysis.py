import unittest
from unittest.mock import AsyncMock

from .analysis import analyze_news, split_article
from .models import AgentResult, NewsInput, Translation


class AnalysisTests(unittest.IsolatedAsyncioTestCase):
    def test_long_article_chunks_preserve_unicode_offsets(self):
        text = ("股價變動。" * 1000 + "\n") * 3
        chunks = split_article(text)

        self.assertLessEqual(len(chunks), 5)
        self.assertEqual("".join(chunk for _, chunk in chunks), text)
        for offset, chunk in chunks:
            self.assertEqual(text[offset:offset + len(chunk)], chunk)

    async def test_market_observations_must_have_a_real_target_and_sentence(self):
        text = "🚩 Acme shares fell. Demand for chips weakened. Chip orders slowed."
        quote = "Acme shares fell."
        offset = text.index(quote)
        sentiment_docs = [{
            "sentiment": "negative",
            "confidenceScores": {"positive": 0.02, "neutral": 0.03, "negative": 0.95},
            "sentences": [{"text": quote, "offset": offset, "sentiment": "negative"}],
        }]
        valid = {
            "target": "Acme", "direction": "down", "status": "reported", "sentence_id": 1,
            "explanation": "報導中提到股價下跌。", "watch_for": "觀察下一季的訂單量。",
        }
        services = AsyncMock()
        services.language.side_effect = [sentiment_docs, [{"entities": []}], [{"keyPhrases": ["chip"]}]]
        services.translate.return_value = Translation(title="", text="Acme 股價下跌。")
        services.integrate.return_value = AgentResult.model_validate({
            "summary": "Acme 股價下跌。",
            "observations": [valid, {**valid, "target": "Unrelated"}, {**valid, "sentence_id": 99}],
            "entities": [],
        })

        result = await analyze_news(services, NewsInput(text=text, source_language="en"))

        self.assertEqual(result.sentences[0].offset, offset)
        self.assertEqual([observation.quote for observation in result.observations], [quote])
        self.assertEqual(result.frequencies, {"chip": 2})
        self.assertEqual(result.translation.text, "Acme 股價下跌。")
