import json

from langchain_community.tools import BraveSearch
from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from modules.logger import get_logger
from schemas.chat import Role

# クエリ生成に使用するモデル（modules.response_generator.gemini_api の model_list と統一）
DEFAULT_QUERY_MODEL = "gemini-3.5-flash-lite"
# DEFAULT_QUERY_MODEL = "gemma-4-31b-it"

# 検索クエリ生成時にプロンプトへ含める会話履歴の上限（直近4件＝おおむね直前2往復）
DEFAULT_HISTORY_LIMIT = 4

# ユーザー入力から Brave Search 向けの検索クエリを生成するためのプロンプト
SEARCH_QUERY_PROMPT = """あなたは検索クエリ生成の専門家です。
直前の会話履歴を参照し、ユーザー入力文中の代名詞や省略された主語・対象を補って、
Web検索エンジンで検索する際の簡潔な検索クエリを1行で作成してください。

出力のルール:
- 検索クエリのみを1行で出力する
- 余計な説明や前置き、引用符は含めない

会話履歴:
{history}

ユーザー入力:
{user_input}
"""

# 検索結果の整形フォーマット
SEARCH_RESULT = """
タイトル: {0}
コンテンツ: {1}
"""


class WebSearcherFromBrave:
    """Brave Search を用いた Web 検索クラス

    ユーザー入力文を LLM で検索クエリに変換してから Brave Search で検索し、
    検索結果を整形して返す。
    """

    def __init__(self, num_results: int = 5, query_model: str = DEFAULT_QUERY_MODEL) -> None:
        """初期化

        Args:
            num_results (int): 検索結果の件数
            query_model (str): 検索クエリ生成に使用する Gemini モデル
        """
        self.logger = get_logger(__name__)
        self.query_model = query_model

        # Web検索を行うためのBraveSearchツールを初期化
        self.search_tool = BraveSearch.from_search_kwargs(
            search_kwargs={
                "count": num_results,
                "country": "JP",
                "search_lang": "jp",
                "extra_snippets": True,
            }
        )

        # 検索クエリ生成用のLLMを初期化
        self.query_llm = ChatGoogleGenerativeAI(model=query_model, temperature=0.0)

    def _format_history(
        self, chat_history: list[dict[str, str]] | None, max_messages: int = DEFAULT_HISTORY_LIMIT
    ) -> str:
        """会話履歴を検索クエリ生成用プロンプト向けの文字列に整形する

        system メッセージは除外し、user / assistant メッセージのみを
        末尾 max_messages 件について "ユーザー: ..." / "アシスタント: ..." 形式で改行結合する。
        Role は StrEnum のため、文字列値の比較でも一致する。

        Args:
            chat_history (list[dict[str, str]] | None): 辞書型のチャット履歴
            max_messages (int): 採用する最大メッセージ数

        Returns:
            str: 整形された会話履歴（履歴がない場合は空文字）
        """
        if not chat_history:
            return ""

        # system を除外した上で、直近 max_messages 件のみ対象とする
        messages = [
            msg
            for msg in chat_history
            if msg.get("role") in (Role.USER.value, Role.ASSISTANT.value)
        ][-max_messages:]

        formatted_lines = []
        for msg in messages:
            if msg["role"] == Role.USER.value:
                formatted_lines.append(f"ユーザー: {msg['content']}")
            else:
                formatted_lines.append(f"アシスタント: {msg['content']}")

        return "\n".join(formatted_lines)

    def _generate_search_query(
        self, user_input: str, chat_history: list[dict[str, str]] | None = None
    ) -> str:
        """ユーザー入力文と会話履歴から検索クエリを生成する

        直前の会話履歴を参照し、代名詞や省略された主語・対象を補った
        検索クエリを生成する。LLM が利用できない場合や空のクエリが返された場合は、
        元のユーザー入力をそのまま検索クエリとして使用する。

        Args:
            user_input (str): ユーザーの入力文
            chat_history (list[dict[str, str]] | None): 辞書型のチャット履歴

        Returns:
            str: 生成された検索クエリ（フォールバック時は元のユーザー入力）
        """
        # 履歴がない場合は LLM に「参照する履歴がない」旨を明示する
        formatted_history = self._format_history(chat_history) or "（なし）"

        try:
            response = self.query_llm.invoke(
                [
                    HumanMessage(
                        content=SEARCH_QUERY_PROMPT.format(
                            history=formatted_history, user_input=user_input
                        )
                    )
                ]
            )
            raw_text = str(response.text)

            # 空行を除いた先頭行を採用する（LLMが余計な出力を付けた場合にも対応）
            lines = [line for line in raw_text.splitlines() if line.strip()]
            if not lines:
                raise ValueError("LLMが空の検索クエリを返しました")

            query = lines[0].strip().strip("'\"")

            if not query:
                raise ValueError("LLMが空の検索クエリを返しました")

            self.logger.info("検索クエリを生成しました: %s (元入力: %s)", query, user_input)
            return query
        except Exception as e:
            # クエリ生成に失敗した場合は元の入力をそのまま使用する
            self.logger.warning(
                "検索クエリの生成に失敗したため、元の入力をそのまま使用します: %s", e
            )
            return user_input

    def invoke(self, query: str, chat_history: list[dict[str, str]] | None = None) -> str:
        """Web検索を実行し、検索結果を整形して返す

        会話履歴が指定された場合、直前の発話を補完した検索クエリを生成する。

        Args:
            query (str): 検索クエリ（ユーザー入力文）
            chat_history (list[dict[str, str]] | None): 辞書型のチャット履歴

        Returns:
            str: 整形された検索結果の文字列
        """
        # LLMで検索クエリを生成してから検索を実行する
        search_query = self._generate_search_query(query, chat_history=chat_history)
        self.logger.debug("検索を実行します: %s", search_query)
        results = self.search_tool.invoke({"query": search_query})

        # JSON形式の文字列をPythonの辞書に変換
        parsed_results = json.loads(results)

        # タイトルとコンテンツのみを抽出し、文字列に変換
        search_result_context = "\n---------------\n".join(
            [
                SEARCH_RESULT.format(
                    result.get("title", "タイトルなし"),
                    result.get("snippet", "コンテンツなし"),
                )
                for result in parsed_results
            ]
        )

        return search_result_context


if __name__ == "__main__":
    # 単体テスト
    # python -m modules.web_searcher.searcher

    from pprint import pprint

    import dotenv

    dotenv.load_dotenv(dotenv_path=".env")

    web_searcher = WebSearcherFromBrave(num_results=5)

    result = web_searcher.invoke("エレファントカシマシ おすすめの曲")
    pprint(result)
