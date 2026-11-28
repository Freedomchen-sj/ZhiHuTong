import os
from abc import ABC, abstractmethod
from typing import Optional
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_openai import ChatOpenAI
from langchain_core.embeddings import Embeddings
from langchain.chat_models import BaseChatModel
from utils.config_handler import rag_conf

# ChatTongyi(dashscope SDK)存在错误被KeyError'request'吞掉的兼容性问题，
# 统一改用OpenAI兼容接口（与项目一/二一致），Key仅走环境变量
_BASE_URL = 'https://dashscope.aliyuncs.com/compatible-mode/v1'


class BaseModelFactory(ABC):
    @abstractmethod
    def generator(self)->Optional[Embeddings | BaseChatModel]:
        pass

class ChatModelFactory(BaseModelFactory):
    def generator(self)->Optional[Embeddings | BaseChatModel]:
        return ChatOpenAI(model=rag_conf['chat_model_name'], base_url=_BASE_URL,
                          api_key=os.environ.get('DASHSCOPE_API_KEY'))

class EmbeddingsFactory(BaseModelFactory):
    def generator(self)->Optional[Embeddings | BaseChatModel]:
        return DashScopeEmbeddings(model=rag_conf['embedding_model_name'])

chat_model=ChatModelFactory().generator()
embed_model=EmbeddingsFactory().generator()