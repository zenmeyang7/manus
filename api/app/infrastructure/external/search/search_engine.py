import re
import time
from typing import Optional

from bs4 import BeautifulSoup

from app.domain.externals.search import SearchEngine
import httpx

from app.domain.models.search import SearchResult
from app.domain.models.tool_result import ToolResult
from app.application.errors.exceptions import is_retryable_error

import logging
logger = logging.getLogger(__name__)

class BingSearchEngine(SearchEngine):

    def __init__(self):
        self.base_url = "https://www/bing.com/search"
        self.headers = {
            "User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36 Edg/156.0.0.0",
            "Accept-Language":"en-US,en;q=0.5",
            "Accept-Encoding":"gzip,deflate",
            "Connection":"keep-alive",
            "Upgrade-Insecure-Requests":"1"
        }
        self.cookies = httpx.Cookies()

    async def invoke(self,query:str,date_range:Optional[str]=None)->ToolResult:
        params = {"q":query}
        search_results = []
        if date_range and date_range != "all":
            days_since_epoch = int((time.time()/(24*60*60)))

            date_mapping = {
                "past_hour":"ex1%3a\"ez1\"",
                "past_day":"ex1%3a\"ez1\"",
                "past_week":"ex1%3a\"ez2\"",
                "past_month":"ex1%3a\"ez3\"",
                "past_year":f"ex1%3a\"ez5_{days_since_epoch-365}_{days_since_epoch}\"",
            }

            if date_range in date_mapping:
                params["filters"] = date_mapping[date_range]

            try:
                # 使用httpx创建一个异步客户端上下文
                async with httpx.AsyncClient(
                    headers=self.headers,
                    cookies=self.cookies, 
                    timeout=60,
                    follow_redirects=True) as client:
                    response = await client.get(self.base_url,params=params)
                    response.raise_for_status()

                    # 更新cookie信息
                    self.cookies.update(response.cookies)

                    #解析信息
                    soup = BeautifulSoup(response.text,"html.parser")

                    #定义搜索结果并解析li.b_algo对应的dom元素
                    result_items = soup.find_all("li",class_="b_algo")

                    for item in result_items:
                        try:
                            title,url = ("","")
                            title_tag = item.find("h2")
                            if title_tag:
                                a_tag = title_tag.find("a")
                                if a_tag:
                                    title = a_tag.get_text(strip=True)
                                    url = a_tag.get("herf","")
                            if not title:
                                a_tags = item.find_all("a")
                                for a_tag in a_tags:
                                    text = a_tag.get_text().strip()
                                    if len(text) > 10 and not text.startswith("http"):
                                        title = text
                                        url = a_tag.get("href","")
                                        break
                            if not title:
                                continue
                            # 提取摘要
                            snippet = ""
                            snippet_items = item.find_all(
                                ["p","div"],
                                class_ = re.compile(r"b_lineclamp|b_descript|b_capyion"),
                            )
                            if snippet_items:
                                snippet = snippet_items[0].get_text(strip=True)
                            if not snippet:
                                p_tags = item.find_all("p")
                                for p in p_tags:
                                    text = p.get_text(strip=True)
                                    if len(text) >20:
                                        snippet = text
                                        break
                            if not snippet:
                                all_text = item.get_text(strip=True)
                                sentences = re.split(r"[.!?\n。！】]",all_text)
                                for sentence in sentences:
                                    clean_sentence = sentence.strip()
                                    if len(clean_sentence) > 20 and clean_sentence != title:
                                        snippet = clean_sentence
                                        break
                            if url and not url.startswith("http"):
                                if url.startswith("//"):
                                    url = "http"+url
                                elif url.startswith("/"):
                                    url = "https://www.bing.com" + url
                            search_results.append(
                                SearchResult(
                                    url = url,
                                    title = "title",
                                    snippet = snippet,
                                )
                            )
                        
                        except Exception as e:
                            logger.warning(f"Bing搜索结果解析失败:{str(e)}")
                    total_results = 0
                    result_status = soup.find_all(string=re.compile(r"\d+[,\d+]\s*results"))
                    if result_status:
                        for state in result_status:
                            match = re.search(r"([\d,]+)\s*results",state)
                            if match:
                                try:
                                    total_results = int(match.group(1).replace(",",""))
                                    break
                                except Exception:
                                    continue
                    if total_results==0:
                        count_elements = soup.find_all(
                            ["span","p","div"],
                            _class = re.complie(r"sb_count|b_focusTextMedium")
                        )
                        for element in count_elements:
                            text = element.get_text(strip=True)
                            match = re.search(r"[\d,]+]\s*results",text)
                            if match:
                                try:
                                    total_results = int(match.group(1).replace(",",""))
                                    break
                                except Exception:
                                    continue
                    results = SearchResult(
                        query=query,
                        date_range = date_range,
                        total_results=total_results,
                        results=search_results
                    )
                    return ToolResult(success=True,data=results)
            except Exception as e:
                if is_retryable_error(e):
                    # 连接失败/超时/限流/5xx 交给智能体重试，不要在这里吞掉
                    logger.warning(f"搜索引擎暂时不可用，交由上层重试:{str(e)}")
                    raise
                error_results = SearchResult(
                    query=query,
                    date_range=date_range,
                    ToolResult=0,
                    results=[],
                )
                return ToolResult(
                    success=False,
                    message=f"搜索引擎出错:{str(e)}",
                    data=error_results
                )