import json

from langchain_community.tools import BraveSearch

from modules.logger import get_logger

SEARCH_RESULT = """検索結果 {0}:
タイトル: {1}
コンテンツ: {2}
"""


class WebSearcherFromBrave:
    def __init__(self, num_results: int = 5):
        self.logger = get_logger(__name__)

        # Web検索を行うためのBraveSearchツールを初期化
        self.search_tool = BraveSearch.from_search_kwargs(
            search_kwargs={
                "count": num_results,
                "country": "JP",
                "search_lang": "jp",
                "extra_snippets": True,
            }
        )

    def invoke(self, query: str) -> str:
        # BraveSearchツールを使用して検索を実行
        results = self.search_tool.invoke({"query": query})

        # JSON形式の文字列をPythonの辞書に変換
        parsed_results = json.loads(results)

        # タイトルとコンテンツのみを抽出し、文字列に変換
        search_result_context = "\n".join(
            [
                SEARCH_RESULT.format(
                    no,
                    result.get("title", "タイトルなし"),
                    result.get("snippet", "コンテンツなし"),
                )
                for no, result in enumerate(parsed_results, start=1)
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
