import logging
from unittest.mock import MagicMock

import pytest

from modules.response_generator.base import ResponseGenerator
from schemas.chat import (
    ChatMessage,
    ChatModel,
    ChatModelParameter,
    ChatOptions,
    ResponseMetadata,
    Role,
)


# テスト用のダミーサブクラスを作成
class DummyResponseGenerator(ResponseGenerator):
    def setup(self) -> None:
        return super().setup()

    def cleanup(self) -> None:
        return super().cleanup()

    def get_parameters(self) -> ChatModelParameter | None:
        return super().get_parameters()

    def update_parameters(self, parameters: ChatModelParameter) -> None:
        return super().update_parameters(parameters)

    def __call__(
        self, input_messages: list[dict[str, str]], user_message: ChatMessage, options: ChatOptions
    ) -> tuple[str, ResponseMetadata]:
        return super().__call__(input_messages, user_message, options)


class TestResponseGenerator:
    """ResponseGeneratorクラスのテスト"""

    def test_init(self):
        """__init__メソッドのテスト"""
        # モックのloggerオブジェクトを作成
        mock_logger = MagicMock(spec=logging.Logger)

        # ResponseGeneratorのインスタンスを作成
        response_generator = DummyResponseGenerator(mock_logger, ChatModel.GEMINI, True)

        # 結果を検証
        assert response_generator.logger == mock_logger
        assert response_generator.name == ChatModel.GEMINI
        assert response_generator.is_use == True

    def test_abstract_methods(self):
        """抽象メソッドのテスト"""
        # モックのloggerオブジェクトを作成
        mock_logger = MagicMock(spec=logging.Logger)

        # ResponseGeneratorのインスタンスを作成
        response_generator = DummyResponseGenerator(mock_logger, ChatModel.GEMINI, True)

        # 抽象メソッドを呼び出すとNotImplementedErrorが発生することを確認
        with pytest.raises(NotImplementedError):
            response_generator.setup()

        with pytest.raises(NotImplementedError):
            response_generator.cleanup()

        with pytest.raises(NotImplementedError):
            response_generator.get_parameters()

        with pytest.raises(NotImplementedError):
            response_generator.update_parameters(
                ChatModelParameter(temperature=0.5, thinking="medium")
            )

        with pytest.raises(NotImplementedError):
            response_generator(
                [],
                ChatMessage(role=Role.USER, content="Hello"),
                ChatOptions(is_rag_enabled=False),
            )

    def test_convert_input_messages_all_options_disabled(self):
        """RAG・Web検索がともに無効な場合は入力文字列のみのHumanMessageを返す"""
        mock_logger = MagicMock(spec=logging.Logger)
        mock_vectordb = MagicMock()
        mock_extractor = MagicMock()
        mock_searcher = MagicMock()

        generator = DummyResponseGenerator(
            mock_logger,
            ChatModel.GEMINI,
            True,
            vectordb=mock_vectordb,
            extractor=mock_extractor,
            searcher=mock_searcher,
        )

        messages = generator.convert_input_messages(
            [],
            "こんにちは",
            ChatOptions(is_rag_enabled=False, is_web_search_enabled=False),
        )

        assert len(messages) == 1
        assert messages[0].content == "こんにちは"
        mock_vectordb.get_context.assert_not_called()
        mock_searcher.invoke.assert_not_called()

    def test_convert_input_messages_with_rag_only(self):
        """RAGのみ有効な場合はベクトルDBのコンテキストを1回だけ取得して付与する"""
        mock_logger = MagicMock(spec=logging.Logger)
        mock_vectordb = MagicMock()
        mock_vectordb.get_context.return_value = "RAGコンテキスト"
        mock_extractor = MagicMock()
        mock_extractor.extract_songs.return_value = ["song_1"]
        mock_searcher = MagicMock()

        generator = DummyResponseGenerator(
            mock_logger,
            ChatModel.GEMINI,
            True,
            vectordb=mock_vectordb,
            extractor=mock_extractor,
            searcher=mock_searcher,
        )

        messages = generator.convert_input_messages(
            [],
            "質問",
            ChatOptions(is_rag_enabled=True, is_web_search_enabled=False),
            num_ctx=3,
        )

        assert len(messages) == 1
        assert messages[0].content == [
            {"type": "text", "text": "質問"},
            {"type": "text", "text": "RAGコンテキスト"},
        ]
        mock_extractor.extract_songs.assert_called_once_with("質問")
        mock_vectordb.get_context.assert_called_once_with("質問", ids=["song_1"], k=3)
        mock_searcher.invoke.assert_not_called()

    def test_convert_input_messages_with_web_search_only(self):
        """Web検索のみ有効な場合はWeb検索結果をコンテキストとして付与する"""
        mock_logger = MagicMock(spec=logging.Logger)
        mock_vectordb = MagicMock()
        mock_extractor = MagicMock()
        mock_searcher = MagicMock()
        mock_searcher.invoke.return_value = "Web検索結果"

        generator = DummyResponseGenerator(
            mock_logger,
            ChatModel.GEMINI,
            True,
            vectordb=mock_vectordb,
            extractor=mock_extractor,
            searcher=mock_searcher,
        )

        messages = generator.convert_input_messages(
            [],
            "最新のライブ情報",
            ChatOptions(is_rag_enabled=False, is_web_search_enabled=True),
        )

        assert len(messages) == 1
        assert messages[0].content == [
            {"type": "text", "text": "最新のライブ情報"},
            {"type": "text", "text": "Web検索結果"},
        ]
        mock_vectordb.get_context.assert_not_called()
        mock_searcher.invoke.assert_called_once_with("最新のライブ情報")

    def test_convert_input_messages_with_rag_and_web_search(self):
        """RAG・Web検索の両方が有効な場合は両方のコンテキストを付与する"""
        mock_logger = MagicMock(spec=logging.Logger)
        mock_vectordb = MagicMock()
        mock_vectordb.get_context.return_value = "RAGコンテキスト"
        mock_extractor = MagicMock()
        mock_extractor.extract_songs.return_value = ["song_1"]
        mock_searcher = MagicMock()
        mock_searcher.invoke.return_value = "Web検索結果"

        generator = DummyResponseGenerator(
            mock_logger,
            ChatModel.GEMINI,
            True,
            vectordb=mock_vectordb,
            extractor=mock_extractor,
            searcher=mock_searcher,
        )

        messages = generator.convert_input_messages(
            [],
            "質問",
            ChatOptions(is_rag_enabled=True, is_web_search_enabled=True),
        )

        assert len(messages) == 1
        assert messages[0].content == [
            {"type": "text", "text": "質問"},
            {"type": "text", "text": "RAGコンテキスト"},
            {"type": "text", "text": "Web検索結果"},
        ]
        mock_vectordb.get_context.assert_called_once()
        mock_searcher.invoke.assert_called_once_with("質問")

    def test_convert_input_messages_web_search_enabled_without_searcher(self):
        """Web検索が有効でもsearcherがNoneの場合はエラーにならず入力文のみ保持する"""
        mock_logger = MagicMock(spec=logging.Logger)

        generator = DummyResponseGenerator(
            mock_logger,
            ChatModel.GEMINI,
            True,
            vectordb=None,
            extractor=None,
            searcher=None,
        )

        messages = generator.convert_input_messages(
            [],
            "質問",
            ChatOptions(is_rag_enabled=False, is_web_search_enabled=True),
        )

        assert len(messages) == 1
        assert messages[0].content == [{"type": "text", "text": "質問"}]
