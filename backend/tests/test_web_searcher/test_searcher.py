import json
from unittest.mock import MagicMock, patch

import pytest

from modules.web_searcher.searcher import (
    DEFAULT_HISTORY_LIMIT,
    DEFAULT_QUERY_MODEL,
    SEARCH_QUERY_PROMPT,
    WebSearcherFromBrave,
)


class TestWebSearcherFromBraveInit:
    """WebSearcherFromBrave クラスの __init__ のテスト"""

    @patch("modules.web_searcher.searcher.ChatGoogleGenerativeAI")
    @patch("modules.web_searcher.searcher.BraveSearch")
    def test_init_default(self, mock_brave_search, mock_chat_google_generative_ai):
        """デフォルト引数で初期化した場合のテスト"""
        searcher = WebSearcherFromBrave()

        # BraveSearch.from_search_kwargs が期待通りの search_kwargs で呼ばれること
        mock_brave_search.from_search_kwargs.assert_called_once_with(
            search_kwargs={
                "count": 5,
                "country": "JP",
                "search_lang": "jp",
                "extra_snippets": True,
            }
        )

        # ChatGoogleGenerativeAI がデフォルトモデルで呼ばれること
        mock_chat_google_generative_ai.assert_called_once_with(
            model=DEFAULT_QUERY_MODEL,
            temperature=0.0,
        )

        assert searcher.query_model == DEFAULT_QUERY_MODEL
        assert searcher.query_llm is mock_chat_google_generative_ai.return_value

    @patch("modules.web_searcher.searcher.ChatGoogleGenerativeAI")
    @patch("modules.web_searcher.searcher.BraveSearch")
    def test_init_custom_model(self, mock_brave_search, mock_chat_google_generative_ai):
        """query_model を指定した場合のテスト"""
        searcher = WebSearcherFromBrave(num_results=10, query_model="custom-model")

        mock_brave_search.from_search_kwargs.assert_called_once_with(
            search_kwargs={
                "count": 10,
                "country": "JP",
                "search_lang": "jp",
                "extra_snippets": True,
            }
        )
        mock_chat_google_generative_ai.assert_called_once_with(
            model="custom-model",
            temperature=0.0,
        )
        assert searcher.query_model == "custom-model"


class TestWebSearcherFromBraveGenerateSearchQuery:
    """_generate_search_query メソッドのテスト"""

    def setup_method(self, method):
        """テストごとのセットアップ"""
        # 外部 API を呼ばせないため、初期化時に使うクラスをモック化する
        with (
            patch("modules.web_searcher.searcher.BraveSearch"),
            patch("modules.web_searcher.searcher.ChatGoogleGenerativeAI"),
        ):
            self.searcher = WebSearcherFromBrave()
        # LLM の戻り値モックを設定
        self.searcher.query_llm = MagicMock()

    def test_generate_search_query_single_line(self):
        """LLM が1行のクエリを返した場合のテスト"""
        response = MagicMock()
        response.text = "エレファントカシマシ おすすめの曲"
        self.searcher.query_llm.invoke.return_value = response

        result = self.searcher._generate_search_query("おすすめのエレファントカシマシの曲を教えて")

        # SEARCH_QUERY_PROMPT にユーザー入力が埋め込まれて呼ばれること
        # chat_history 未指定時は履歴が「（なし）」として埋め込まれる
        call_args = self.searcher.query_llm.invoke.call_args
        assert call_args is not None
        assert SEARCH_QUERY_PROMPT.format(
            history="（なし）", user_input="おすすめのエレファントカシマシの曲を教えて"
        ) in str(call_args[0][0][0].content)
        assert result == "エレファントカシマシ おすすめの曲"

    def test_generate_search_query_strip_whitespace_and_quotes(self):
        """前後の空白や引用符が除去されること"""
        response = MagicMock()
        response.text = '  "エレファントカシマシ おすすめの曲"  '
        self.searcher.query_llm.invoke.return_value = response

        result = self.searcher._generate_search_query("テスト入力")

        assert result == "エレファントカシマシ おすすめの曲"

    def test_generate_search_query_multi_line_uses_first_non_empty(self):
        """複数行の場合、空行を除いた先頭行を採用すること"""
        response = MagicMock()
        response.text = "\n\nエレファントカシマシ おすすめの曲\n参考: 追加情報"
        self.searcher.query_llm.invoke.return_value = response

        result = self.searcher._generate_search_query("テスト入力")

        assert result == "エレファントカシマシ おすすめの曲"

    def test_generate_search_query_empty_falls_back(self):
        """LLM が空文字を返した場合、元の user_input にフォールバックすること"""
        response = MagicMock()
        response.text = ""
        self.searcher.query_llm.invoke.return_value = response

        result = self.searcher._generate_search_query("テスト入力")

        assert result == "テスト入力"

    def test_generate_search_query_whitespace_only_falls_back(self):
        """LLM が空白のみを返した場合、元の user_input にフォールバックすること"""
        response = MagicMock()
        response.text = "   \n  "
        self.searcher.query_llm.invoke.return_value = response

        result = self.searcher._generate_search_query("テスト入力")

        assert result == "テスト入力"

    def test_generate_search_query_exception_falls_back(self):
        """LLM 呼び出しが例外を送出した場合、元の user_input にフォールバックすること"""
        self.searcher.query_llm.invoke.side_effect = RuntimeError("LLM error")

        result = self.searcher._generate_search_query("テスト入力")

        assert result == "テスト入力"

    def test_generate_search_query_with_chat_history(self):
        """chat_history が渡された場合、整形された履歴がプロンプトに埋め込まれること"""
        response = MagicMock()
        response.text = "テストクエリ"
        self.searcher.query_llm.invoke.return_value = response

        chat_history = [
            {"role": "user", "content": "質問1"},
            {"role": "assistant", "content": "回答1"},
        ]
        result = self.searcher._generate_search_query("テスト入力", chat_history=chat_history)

        # 整形された履歴がプロンプトに含まれること
        call_args = self.searcher.query_llm.invoke.call_args
        assert call_args is not None
        assert "ユーザー: 質問1" in str(call_args[0][0][0].content)
        assert "アシスタント: 回答1" in str(call_args[0][0][0].content)
        assert result == "テストクエリ"

    def test_generate_search_query_without_chat_history_uses_placeholder(self):
        """chat_history が None の場合、履歴プレースホルダー「（なし）」が埋め込まれること"""
        response = MagicMock()
        response.text = "テストクエリ"
        self.searcher.query_llm.invoke.return_value = response

        result = self.searcher._generate_search_query("テスト入力")

        call_args = self.searcher.query_llm.invoke.call_args
        assert call_args is not None
        assert "（なし）" in str(call_args[0][0][0].content)
        assert result == "テストクエリ"


class TestWebSearcherFromBraveFormatHistory:
    """_format_history メソッドのテスト"""

    def setup_method(self, method):
        """テストごとのセットアップ"""
        # 外部 API を呼ばせないため、初期化時に使うクラスをモック化する
        with (
            patch("modules.web_searcher.searcher.BraveSearch"),
            patch("modules.web_searcher.searcher.ChatGoogleGenerativeAI"),
        ):
            self.searcher = WebSearcherFromBrave()

    def test_format_history_none_returns_empty(self):
        """chat_history が None の場合は空文字を返すこと"""
        assert self.searcher._format_history(None) == ""

    def test_format_history_empty_list_returns_empty(self):
        """chat_history が空リストの場合も空文字を返すこと"""
        assert self.searcher._format_history([]) == ""

    def test_format_history_excludes_system(self):
        """system メッセージが除外されること"""
        chat_history = [
            {"role": "system", "content": "システムプロンプト"},
            {"role": "user", "content": "質問1"},
        ]
        result = self.searcher._format_history(chat_history)
        assert result == "ユーザー: 質問1"
        assert "システムプロンプト" not in result

    def test_format_history_formats_user_and_assistant(self):
        """user / assistant メッセージが整形されること"""
        chat_history = [
            {"role": "user", "content": "質問1"},
            {"role": "assistant", "content": "回答1"},
            {"role": "user", "content": "質問2"},
        ]
        result = self.searcher._format_history(chat_history)
        assert result == "ユーザー: 質問1\nアシスタント: 回答1\nユーザー: 質問2"

    def test_format_history_truncates_to_default_limit(self):
        """末尾 DEFAULT_HISTORY_LIMIT 件に切り詰められること"""
        chat_history = [
            {"role": "user", "content": "古い質問"},
            {"role": "assistant", "content": "古い回答"},
            {"role": "user", "content": "質問1"},
            {"role": "assistant", "content": "回答1"},
        ]
        # DEFAULT_HISTORY_LIMIT = 4 のため、全件そのまま整形される
        result = self.searcher._format_history(chat_history)
        assert (
            result
            == "ユーザー: 古い質問\nアシスタント: 古い回答\nユーザー: 質問1\nアシスタント: 回答1"
        )

        # 上限を超える履歴は末尾のみ残ること
        long_history = [
            {"role": "user", "content": f"質問{i}"} for i in range(DEFAULT_HISTORY_LIMIT + 3)
        ]
        result = self.searcher._format_history(long_history)
        assert result.count("\n") == DEFAULT_HISTORY_LIMIT - 1
        assert "質問" + str(DEFAULT_HISTORY_LIMIT + 2) in result
        assert "質問0" not in result

    def test_format_history_custom_max_messages(self):
        """max_messages 引数で切り詰め件数を指定できること"""
        chat_history = [
            {"role": "user", "content": "質問1"},
            {"role": "assistant", "content": "回答1"},
            {"role": "user", "content": "質問2"},
        ]
        result = self.searcher._format_history(chat_history, max_messages=2)
        assert result == "アシスタント: 回答1\nユーザー: 質問2"


class TestWebSearcherFromBraveInvoke:
    """invoke メソッドのテスト"""

    def setup_method(self, method):
        """テストごとのセットアップ"""
        # 外部 API を呼ばせないため、初期化時に使うクラスをモック化する
        with (
            patch("modules.web_searcher.searcher.BraveSearch"),
            patch("modules.web_searcher.searcher.ChatGoogleGenerativeAI"),
        ):
            self.searcher = WebSearcherFromBrave()
        self.searcher.query_llm = MagicMock()
        self.searcher.search_tool = MagicMock()

    def test_invoke_formats_search_result(self):
        """生成された検索クエリで検索し、検索結果を整形して返ること"""
        # LLM の戻り値モックを設定
        response = MagicMock()
        response.text = "エレファントカシマシ おすすめの曲"
        self.searcher.query_llm.invoke.return_value = response

        # 検索結果の JSON を設定
        search_results = json.dumps(
            [
                {"title": "エレファントカシマシ", "snippet": "おすすめ曲のリスト"},
                {"title": "曲一覧", "snippet": "代表的な曲達"},
            ]
        )
        self.searcher.search_tool.invoke.return_value = search_results

        result = self.searcher.invoke("おすすめのエレファントカシマシの曲を教えて")

        # 生成されたクエリが検索ツールに渡されること
        self.searcher.search_tool.invoke.assert_called_once_with(
            {"query": "エレファントカシマシ おすすめの曲"}
        )

        # 整形された検索結果が返されること
        assert "タイトル: エレファントカシマシ" in result
        assert "コンテンツ: おすすめ曲のリスト" in result
        assert "タイトル: 曲一覧" in result
        assert "コンテンツ: 代表的な曲達" in result
        assert "\n---------------\n" in result

    def test_invoke_missing_title_and_snippet_uses_defaults(self):
        """title / snippet が欠損している場合、デフォルト値が使われること"""
        response = MagicMock()
        response.text = "テストクエリ"
        self.searcher.query_llm.invoke.return_value = response

        search_results = json.dumps(
            [
                {"snippet": "本文のみ"},
                {"title": "タイトルのみ"},
                {},
            ]
        )
        self.searcher.search_tool.invoke.return_value = search_results

        result = self.searcher.invoke("テスト入力")

        assert "タイトル: タイトルなし" in result
        assert "コンテンツ: 本文のみ" in result
        assert "タイトル: タイトルのみ" in result
        assert result.count("コンテンツ: コンテンツなし") == 2

    def test_invoke_with_chat_history(self):
        """chat_history が渡された場合、履歴を参照したクエリ生成が行われること"""
        response = MagicMock()
        response.text = "テストクエリ"
        self.searcher.query_llm.invoke.return_value = response
        self.searcher.search_tool.invoke.return_value = json.dumps(
            [{"title": "タイトル", "snippet": "本文"}]
        )

        chat_history = [
            {"role": "user", "content": "過去の質問"},
            {"role": "assistant", "content": "過去の回答"},
        ]
        result = self.searcher.invoke("今日の天気を教えて", chat_history=chat_history)

        # プロンプトに整形された履歴が含まれること
        call_args = self.searcher.query_llm.invoke.call_args
        assert call_args is not None
        assert "ユーザー: 過去の質問" in str(call_args[0][0][0].content)
        assert "アシスタント: 過去の回答" in str(call_args[0][0][0].content)
        assert "今日の天気を教えて" in str(call_args[0][0][0].content)
        # SEARCH_RESULT 定数の前後に改行が含まれるため strip して比較する
        assert result.strip() == "タイトル: タイトル\nコンテンツ: 本文"

    def test_invoke_without_chat_history_is_compatible(self):
        """chat_history 省略時も既存の単体呼び出しと互換に動作すること"""
        response = MagicMock()
        response.text = "テストクエリ"
        self.searcher.query_llm.invoke.return_value = response
        self.searcher.search_tool.invoke.return_value = json.dumps(
            [{"title": "タイトル", "snippet": "本文"}]
        )

        result = self.searcher.invoke("テスト入力")

        call_args = self.searcher.query_llm.invoke.call_args
        assert call_args is not None
        assert "（なし）" in str(call_args[0][0][0].content)
        assert result.strip() == "タイトル: タイトル\nコンテンツ: 本文"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
