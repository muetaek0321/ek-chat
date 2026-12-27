import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from modules.extractor.songs_extractor import SongsExtractor
from modules.vectorstore.get_database_context import SearchVectorDB
from modules.web_searcher.searcher import WebSearcherFromBrave
from schemas.chat import (
    ChatMessage,
    ChatModel,
    ChatModelParameter,
    ChatOptions,
    ResponseMetadata,
    Role,
)


class ResponseGenerator(ABC):
    """返答生成クラスの継承元クラス"""

    def __init__(
        self,
        logger: logging.Logger,
        name: ChatModel,
        is_use: bool,
        vectordb: SearchVectorDB | None = None,
        extractor: SongsExtractor | None = None,
        searcher: WebSearcherFromBrave | None = None,
    ) -> None:
        """初期化

        Args:
            logger (logging.Logger): loggerオブジェクト
            name (ChatModel): モデルの名前
            is_use (bool): モデルを使用するかどうか
            vectordb (SearchVectorDB | None): ベクトルDBのインスタンス
            searcher (WebSearcherFromBrave | None): Web検索ツール
        """
        self.logger = logger
        self.name = name
        self.is_use = is_use
        self.model_name = ""
        self.metadata = ResponseMetadata()

        # 曲名抽出器の準備
        self.extractor = extractor

        # ベクトルDBの準備
        self.vectordb = vectordb

        # Web検索ツールの準備
        self.searcher = searcher

    @abstractmethod
    def setup(self) -> None:
        """モデルのセットアップ"""
        raise NotImplementedError("setupメソッドは継承先で実装されていません")

    @abstractmethod
    def cleanup(self) -> None:
        """モデルのクリーンアップ"""
        raise NotImplementedError("cleanupメソッドは継承先で実装されていません")

    @abstractmethod
    def get_parameters(self) -> ChatModelParameter | None:
        """
        モデルのパラメータを取得する

        Returns:
            ChatModelParameter | None: モデルのパラメータのChatModelParameterオブジェクトまたはNone
        """
        raise NotImplementedError("get_parametersメソッドは継承先で実装されていません")

    @abstractmethod
    def update_parameters(self, parameters: ChatModelParameter) -> None:
        """
        モデルのパラメータを更新する

        Args:
            parameters (ChatModelParameter): 更新するパラメータを含むChatModelParameterオブジェクト
        """
        raise NotImplementedError("update_parametersメソッドは継承先で実装されていません")

    @abstractmethod
    def __call__(
        self, input_messages: list[dict[str, str]], user_message: ChatMessage, options: ChatOptions
    ) -> tuple[str, ResponseMetadata]:
        """
        返答を生成する

        Args:
            input_messages (list[dict[str, str]]): 辞書型のメッセージデータ
            user_message (ChatMessage): ユーザーからの入力メッセージ
            options (ChatOptions): チャットのオプション設定

        Returns:
            tuple[str, ResponseMetadata]: 生成された返答とメタデータ
        """
        raise NotImplementedError("__call__メソッドは継承先で実装されていません")

    def convert_input_messages(
        self,
        input_messages: list[dict[str, str]],
        user_input: str,
        options: ChatOptions,
        num_ctx: int = 5,
    ) -> list[SystemMessage, HumanMessage, AIMessage]:
        """LLMに入力するメッセージのデータを変換

        Args:
            input_message (list[dict[str, str]]): 辞書型のメッセージデータ
            user_input (str): ユーザの入力文
            options (ChatOptions): チャットのオプション設定
            num_ctx (int): 検索で取得するコンテキスト数

        Returns:
            list[SystemMessage, HumanMessage, AIMessage]: LangChainのMessage形式に変換したデータ
        """
        converted_messages = []

        # チャット履歴のメッセージデータを変換
        for msg in input_messages:
            if msg["role"] == Role.SYSTEM:
                converted_messages.append(SystemMessage(content=msg["content"]))
            elif msg["role"] == Role.USER:
                converted_messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == Role.ASSISTANT:
                converted_messages.append(AIMessage(content=msg["content"]))

        # 各種機能の確認
        if options.is_rag_enabled or options.is_web_search_enabled:
            content = [
                {
                    "type": "text",
                    "text": user_input,
                }
            ]

            # ベクトルDBからのコンテキスト検索
            if options.is_rag_enabled and self.vectordb is not None:
                self.logger.info("ベクトルDBからコンテキストを取得します。")
                # 楽曲IDの抽出
                song_ids = self.extractor.extract_songs(user_input)

                # 入力されたユーザの質問にベクトルDBの検索結果を与えてRAGで回答させる
                context = self.vectordb.get_context(user_input, ids=song_ids, k=num_ctx)
                content.append({"type": "text", "text": context})

            # Web検索からのコンテキスト取得
            if options.is_web_search_enabled and self.searcher is not None:
                self.logger.info("Web検索からコンテキストを取得します。")
                search_context = self.searcher.invoke(user_input, chat_history=input_messages)
                content.append({"type": "text", "text": search_context})

            # コンテキストを付与してユーザの入力文を追加
            converted_messages.append(HumanMessage(content=content))
        else:
            self.logger.debug("チャットのオプションはすべて無効です。")
            converted_messages.append(HumanMessage(content=user_input))

        return converted_messages

    def create_metadata(
        self, response_metadata: dict[Any], generate_time: float
    ) -> ResponseMetadata:
        """返答生成のメタデータを生成する

        Args:
            response_metadata (dict[Any]): 返答のメタ情報
            generate_time (float): 生成全体にかかった時間

        Returns:
            ResponseMetadata: 返答生成のメタ情報
        """
        # token/secの計算
        eval_count = response_metadata.get("eval_count")
        eval_duration = response_metadata.get("eval_duration")
        if eval_count is not None and eval_duration:
            tokens_per_second = round(eval_count / (eval_duration / 1_000_000_000), 2)
        else:
            tokens_per_second = None

        return ResponseMetadata(
            model_name=self.model_name,
            tokens_per_second=tokens_per_second,
            elapsed_time=round(generate_time, 2),
            executed_at=datetime.now().strftime("%Y/%m/%d %H:%M:%S"),
        )
