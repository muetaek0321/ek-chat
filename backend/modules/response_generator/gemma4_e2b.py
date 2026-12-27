import gc
import os
import time
from pathlib import Path

import torch
from accelerate.hooks import remove_hook_from_module
from transformers import AutoModelForCausalLM, AutoProcessor

from modules.extractor.songs_extractor import SongsExtractor
from modules.logger import get_logger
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

from .base import ResponseGenerator


class Gemma4HuggingFaceResponseGenerator(ResponseGenerator):
    """Gemma4:E2Bを使用した返答生成クラス"""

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
            name=ChatModel.GEMMA4_E2B,
            is_use=torch.cuda.is_available(),
            vectordb=vectordb,
            extractor=extractor,
            searcher=searcher,
        )
        self.data_dir = Path(os.getenv("DATA_DIR", "./develop"))

        self.target_model_id = self.data_dir.joinpath("models", "gemma-4-E2B-it")
        self.assistant_model_id = self.data_dir.joinpath("models", "gemma-4-E2B-it-assistant")
        self.model_name = self.target_model_id.name
        self.max_new_tokens = 512

        self.processor = None
        self.target_model = None
        self.assistant_model = None
        self.metadata = ResponseMetadata()

        # モデルのパラメータ
        self.temperature = 0.1

    def setup(self) -> None:
        """モデルのセットアップ"""
        # 対象モデル
        self.processor = AutoProcessor.from_pretrained(self.target_model_id)
        self.target_model = AutoModelForCausalLM.from_pretrained(
            self.target_model_id,
            dtype="auto",
            device_map="auto",
        )

        # 補助モデル
        self.assistant_model = AutoModelForCausalLM.from_pretrained(
            self.assistant_model_id,
            dtype="auto",
            device_map="auto",
        )

        self.logger.info("モデルのセットアップが完了しました。")

    def cleanup(self) -> None:
        """モデル切り替え時にメモリを開放する"""
        # 1. accelerateのdispatchフックを除去（.to()の横取りを防ぐ）
        # 2. モデルをCPUに移動（GPUテンソルを解放）
        # 3. 参照を削除
        if self.target_model is not None:
            remove_hook_from_module(self.target_model, recurse=True)
            self.target_model.to("cpu")
            del self.target_model
            self.target_model = None
        if self.assistant_model is not None:
            remove_hook_from_module(self.assistant_model, recurse=True)
            self.assistant_model.to("cpu")
            del self.assistant_model
            self.assistant_model = None
        if self.processor is not None:
            del self.processor
            self.processor = None

        # ガベージコレクションを実行
        gc.collect()
        # CUDAキャッシュをクリア
        torch.cuda.empty_cache()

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
        # 入力データの変換
        formatted_messages = list(input_messages)
        user_content = user_message.content
        if options.is_rag_enabled and self.vectordb is not None:
            self.logger.info("ベクトルDBからコンテキストを取得します。")
            song_ids = self.extractor.extract_songs(user_content)
            user_content = self.vectordb.get_context(user_content, ids=song_ids, k=3)
        else:
            self.logger.debug("チャットのオプションはすべて無効です。")
        formatted_messages.append({"role": Role.USER, "content": user_content})

        # チャットテンプレートの設定
        text = self.processor.apply_chat_template(
            formatted_messages,
            tokenize=False,
            add_generation_prompt=True,
        )

        # 入力データの処理
        inputs = self.processor(text=text, return_tensors="pt").to(self.target_model.device)
        input_len = inputs["input_ids"].shape[-1]

        # 返答の生成
        start_time = time.perf_counter()
        outputs = self.target_model.generate(
            **inputs,
            assistant_model=self.assistant_model,
            max_new_tokens=self.max_new_tokens,
            temperature=self.temperature,
            do_sample=True,
        )
        generate_time = time.perf_counter() - start_time
        self.logger.debug(f"返答の生成時間: {generate_time:.2f}s")

        # 生成された返答のデコード
        output_tokens = outputs[0][input_len:]
        raw_response = self.processor.decode(output_tokens, skip_special_tokens=False)

        # メタデータの取得
        try:
            eval_count = len(output_tokens)
        except TypeError:
            eval_count = None
        eval_duration = generate_time * 1_000_000_000
        response_metadata = {
            "eval_count": eval_count,
            "eval_duration": eval_duration,
        }
        self.metadata = self.create_metadata(response_metadata, generate_time)

        # 返答をパースしてcontentのみを取得
        response = self.processor.parse_response(raw_response)["content"]

        return response, self.metadata
