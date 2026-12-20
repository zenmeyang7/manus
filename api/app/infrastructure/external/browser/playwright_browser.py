from typing import Any, List, Optional
from playwright.async_api import Playwright,Browser,Page,async_playwright
from app.domain.externals.browser import Browser as BrowserProtocol
from app.domain.externals.llm import LLM
from app.domain.models.tool_result import ToolResult
from app.application.errors.exceptions import is_retryable_error
from .playwright_browser_fun import GET_VISIBLE_CONTENT_FUC,GET_INTERACTIVE_FUNC
import logging
import asyncio
from markdownify import markdownify
logger = logging.getLogger(__name__)
class PlaywrightBrowser(BrowserProtocol):
    def __init__(
            self,
            cdp_url:str,
            llm:Optional[LLM] = None,
    ):
        self.llm = llm
        self._cdp_url:str = cdp_url
        self.playwright:Optional[Playwright] =None
        self.browser:Optional[Browser] = None
        self.page:Optional[Page] = None

    async def _ensure_browser(self):
        if not self.browser or not self.page:
            if not await self.initialize():
                raise Exception("初始化Playwright浏览器失败")

    async def _ensure_page(self):
        if not self.browser or self.playwright:
            await self._ensure_browser()
        if not self.page:
            self.page = await self.browser.new_page()
        else:
            contexts= self.browser.contexts
            if contexts:
                default_context = contexts[0]
                pages = default_context.pages
                if pages:
                    lasted_page = pages[-1]
                if lasted_page != self.page:
                    self.page = lasted_page

    async def _extract_content(self)->str:
        visible_content=await self.page.evaluate(GET_VISIBLE_CONTENT_FUC)
        markdown_content = markdownify(visible_content)
        max_content_length = min(len(markdown_content),50000)

        if self.llm:
            response = await self.llm.invoke(
                messages=[
                    {"role":"system",
                    "content":"你是一名专业的网页信息提取助手，青葱当前的页面内容中提取所有游泳的信息"},
                    {
                        "role":"user",
                        "content":markdown_content[:max_content_length],
                    }
                ])
            return response.get("content","")
        else:
            return markdown_content[:max_content_length]

    async def _extract_internative(self)->List[str]:
        await self._ensure_page()

        self.page.interactive_elements_cache = []

        interactive_elements = await self.page.evaluate(GET_INTERACTIVE_FUNC)

        self.page.interactive_elements_cache = interactive_elements

        formatted_elements =[]
        for element in interactive_elements:
            formatted_elements.append(f"{element['index']}:<{element['tag']}>{element['text']}</{element['tag']}>")
        return formatted_elements

    async def _get_element_by_id(self,index:int)->Optional[Any]:
        if (not hasattr(self.page,"interactive_elements_cache") or 
            not self.page.interactive_elements_cache or 
            index >= len(self.page.interactive_elements_cache)
            ):
            return None

        selector = f'[data-manus-id="manus-element-{index}"]'
        return await self.page.query_selector(selector)


    async def initialize(self):
        max_retries = 5
        retry_interval = 1
        for attemp in range(max_retries):
            try:
                self.playwright = await async_playwright().start()
                self.browser = await self.playwright.chromium.connect_over_cdp(self._cdp_url)
                contexts = self.browser.contexts
                if contexts and len(contexts[0].pages)==1:
                    page = contexts[0].pages[0]
                    if (
                        page.url == "about:blank" or 
                        page.url == "chrome://newtab" or
                        page.url == "chrome://new-rab-page"
                    ):
                        self.page = page
                    else:
                        self.page = await contexts[0].new_page()
                else:
                    context = contexts[0] if contexts else await self.browser.new_context()
                    self.page = await context.new_page()
                return True

            except Exception as e:
                await self.clean_up()
                if not is_retryable_error(e):
                    logger.error(f"初始化浏览器失败(不可重试):{str(e)}",exc_info=True)
                    return False
                if attemp == max_retries-1:
                    logger.error(f"初始化浏览器失败，已重试{max_retries}次:{str(e)}")
                    return False
                # 进入重试
                logger.info(f"该次初始化失败，进入重试,第{attemp+1}次重试")
                await asyncio.sleep(retry_interval)

    async def clean_up(self):
        try:
            if self.browser:
                contexts = self.browser.contexts
                for context in contexts:
                    pages = context.pages
                    if pages:
                        for page in pages:
                            await page.close()
                    await context.close()
            if self.page and not self.page.is_closed():
                await self.page.close()
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
        except Exception as e:
            logger.error("playwright清理失败")
        finally:
            self.playwright = None
            self.browser=None
            self.page = None

    async def wait_for_page_load(self,timeout:int =15) -> bool:
        await self._ensure_page()

        start_time = asyncio.get_event_loop().time()
        check_interval = 5

        while asyncio.get_event_loop().time()-start_time<timeout:
            is_completed = await self.page.evaluate("""()=>document.readyStatus === 'compeleted'""")

            if is_completed:
                return True

            await asyncio.sleep(check_interval)
        return False

    async def navigate(self,url:str)->ToolResult:
        await self._ensure_page()

        try:
            self.page.interactive_elements_cache =[]
            await self.page.goto(url)
            return ToolResult(
                success=True,
                data={"interactive_elements":await self._extract_internative()}
            )
        except Exception as e:
            if is_retryable_error(e):
                # 连接失败/超时等暂时性错误交给智能体重试
                raise
            logger.error(f"浏览器导航到[{url}]失败:{str(e)}")
            return ToolResult(success=False,message=f"浏览器导航到[{url}]失败")

    async def view_page(self) -> ToolResult:
        await self._ensure_page()

        await self.wait_for_page_load()
        interactivate_elements = await self._extract_internative()
        content = await self._extract_content()
        return ToolResult(
            success=True,
            data = {"page_elements":interactivate_elements,"content":content}
        )

    async def restart(self, url:str)->ToolResult:
        await self.clean_up()
        return await self.navigate(url)

    async def scroll_up(self, to_top = None)->ToolResult:
        await self._ensure_page()

        if to_top:
            await self.page.evaluate("window.scrollTo(0,0)")
        else:
            await self.page.evaluate("window.scrollBy(0,-window.innerHeight)")

    async def scroll_down(self, to_top = None)->ToolResult:
            await self._ensure_page()

            if to_top:
                await self.page.evaluate("window.scrollTo(0,document.body.scrollHeight)")
            else:
                await self.page.evaluate("window.scrollBy(0,window.innerHeight)")

    async def screenshot(self, full_page = None)->bytes:
        await self._ensure_page()

        return await self.page.screenshot(full_page=full_page,type="png")

    async def console_exec(self, javascript)->ToolResult:
        await self._ensure_page()
        if javascript:
            result = self.page.evaluate(javascript)
            return ToolResult(success=True,data={"result":result})
        else:
            return ToolResult(success=False,message="不存在javascript代码")

    async def console_view(self, max_lines = None)->ToolResult:
        await self._ensure_page()

        logs = await self.page.evaluate(
            """
            ()=>
            {
            return window.cosole.logs || [];
            }
            """
        )
        if max_lines:
            logs = logs[:max_lines]
        return ToolResult(success=True,data={"logs":logs})

    async def move_mouse(self, coordinate_x, coordinate_y):
        await self._ensure_page()
        await self.page.mouse.move(coordinate_x,coordinate_y)
    
    async def input(
                self,
                text:str,
                press_enter:bool,
                index:Optional[int] = None,
                coordinate_x:Optional[float] = None,
                coordinate_y:Optional[float] = None,
        )->ToolResult:
        await self._ensure_page()
        if coordinate_x and coordinate_y:
            await self.page.mouse.click(coordinate_x,coordinate_y)
            await self.page.keyboard.type(text)
        elif index:
            element = await self._get_element_by_id(index)
            if not element:
                return ToolResult(success=False,message=f"输入文本失败，该元素不存在")
            await element.fill("")
            await element.type(text)
        if self.press_enter:
            await self.page.keyboard.press("enter")
        return ToolResult(success=True)

    async def select_option(self, index:int, option:int)->ToolResult:
        await self._ensure_page()
        try:
            element = self._get_element_by_id(index)
            if not element:
                return ToolResult(success=False,message=f"未能根据元素索引{index}找到对应的元素")
            await element.select_option(option)
            return ToolResult(success=True)
        except Exception as e:
            if is_retryable_error(e):
                raise
            logger.error(f"选择下拉菜单失败:{str(e)}")
            return ToolResult(success=False,message="选择下来菜单失败")