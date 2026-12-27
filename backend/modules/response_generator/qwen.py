import gc
import shutil
import time

from langchain_ollama import ChatOllama

from modules.extractor.songs_extractor import SongsExtractor
from modules.logger import get_logger
from modules.vectorstore.get_database_context import SearchVectorDB
from modules.web_searcher.searcher import WebSearcherFromBrave
from schemas.chat import ChatMessage, ChatModel, ChatModelParameter, ChatOptions, ResponseMetadata

from .base import ResponseGenerator


class QwenResponseGenerator(ResponseGenerator):
    """Qwen3.8 27B(Ollama)を使用した返答生成クラス"""

    def __init__(
        self,
        vectordb: SearchVectorDB | None,
        extractor: SongsExtractor | None,
        searcher: WebSearcherFromBrave | None = None,
    ) -> None:
        """初期化

        Args:
            vectordb (SearchVectorDB): ベクトルDB
            extractor (SongsExtractor): 曲名抽出器
            searcher (WebSearcherFromBrave | None): Web検索ツール
        """
        super().__init__(
            logger=get_logger(__name__),
            name=ChatModel.QWEN,
            is_use=bool(shutil.which("ollama")),
            vectordb=vectordb,
            extractor=extractor,
            searcher=searcher,
        )
        self.model_name = "hf.co/unsloth/Qwen3.8-27B-GGUF:UD-IQ3_S"
        self.llm = None
        self.metadata = ResponseMetadata()

        # モデルのパラメータ
        self.temperature = 0.0

    def setup(self) -> None:
        """モデルのセットアップ"""
        self.llm = ChatOllama(model=self.model_name, temperature=self.temperature, reasoning=False)

        self.logger.info("モデルのセットアップが完了しました。")

    def cleanup(self) -> None:
        """モデル切り替え時にメモリを開放する"""
        # モデルオブジェクトを削除して変数を初期化
        del self.llm
        self.llm = None

        # ガベージコレクションを実行
        gc.collect()

        self.logger.info("モデルのクリーンアップが完了しました。")

    def get_parameters(self) -> ChatModelParameter | None:
        """モデルのパラメータを取得する

        Returns:
            ChatModelParameter: モデルのパラメータのChatModelParameterオブジェクト
        """
        # モデルが使用可能な場合のみパラメータを返す
        if self.is_use:
            return ChatModelParameter(temperature=self.temperature, thinking=None)
        else:
            return None

    def update_parameters(self, parameters: ChatModelParameter) -> None:
        """モデルのパラメータを更新する

        Args:
            parameters (ChatModelParameter): 更新するパラメータを含むChatModelParameterオブジェクト
        """
        self.temperature = parameters.temperature

    def __call__(
        self, input_messages: list[dict[str, str]], user_message: ChatMessage, options: ChatOptions
    ) -> tuple[str, ResponseMetadata]:
        """モデルの返答を生成する

        Args:
            input_messages (list[dict[str, str]]): これまでのチャット履歴
            user_message (ChatMessage): ユーザ入力文
            options (ChatOptions): チャットのオプション設定

        Returns:
            tuple[str, ResponseMetadata]: 生成された返答とメタデータ
        """
        # 返答の生成
        start_time = time.perf_counter()

        # 入力データの変換
        input_messages = self.convert_input_messages(
            input_messages, user_message.content, options, num_ctx=3
        )

        # 返答の生成
        response = self.llm.invoke(input_messages)

        generate_time = time.perf_counter() - start_time
        self.logger.debug(f"返答の生成時間: {generate_time:.2f}s")

        # メタデータの取得
        self.metadata = self.create_metadata(response.response_metadata, generate_time)

        # 生成された返答の取得
        raw_response = response.content

        return raw_response, self.metadata
