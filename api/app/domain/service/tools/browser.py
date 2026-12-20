from typing import Optional

from app.domain.models.tool_result import ToolResult

from .base import BaseTool,tool
from app.domain.externals.browser import Browser

class BrowserTool(BaseTool):
    """浏览器工具包"""
    name :str = "browser"

    def __init__(self,browser:Browser) -> None:
        super().__init__()
        self._browser = browser

    @tool(name="browser_view",description="查看当前页面内容",parameters={},required=[])
    async def browser_view(self) -> ToolResult:
        return await self._browser.view_page()

    @tool(
        name = "browser_navigate",
        description="浏览器导航到对应页面",
        parameters={
            "url":{
                "type":"string",
                "description":"要访问的完整url，必须包含协议前缀(例如https://)"
            }
        },
        required=["url"],
    )
    async def browser_navigate(self,url:str)->ToolResult:
        return await self._browser.navigate(url)

    @tool(
        name = "browser_restart",
        description="重新启动浏览器并导航至指定URL",
        parameters={
            "url":{
                "type":"string",
                "description":"要访问的完整url，必须包含协议前缀(例如https://)"
            }
        },
        required=[],
    )
    async def browser_restart(self,url:str)->ToolResult:
        return await self._browser.restart(url)

    @tool(
        name="brower_click",
        description="点击当前页面的元素",
        parameters={
            "index":
            {
                "type":"integer",
                "description":"(可选)需要点击的元素索引",
            },
            "coordinate_x":
            {
                "type":"number",
                "description":"(可选)需要点击的元素的x坐标",
            },
            "coordinate_y":
            {
                "type":"number",
                "description":"(可选)需要点击的元素y坐标",
            }
        },
        required=[]
    )
    async def browser_click(self,
                            index:Optional[int]=None,
                            coordinate_x:Optional[float]=None,
                            coordinate_y:Optional[float]=None)->ToolResult:
        return await self._browser.click(index,coordinate_x,coordinate_y)

    @tool(
        name="browser_input",
        description="查询浏览器当前页面可编辑区域的文本(input/textare输入框),在需要填充的时候填充",
        parameters={
            "text":{
                "type":"string",
                "description":"需要填充到输入框的完整文本内容"
            },
            "press_enter":{
                "type":"boolean",
                "description":"输入后是否按下回车键",
            },
            "index":
            {
                "type":"integer",
                "description":"(可选)需要填充文本的元素索引",
            },
            "coordinate_x":
            {
                "type":"number",
                "description":"(可选)需要填充文本的元素的x坐标",
            },
            "coordinate_y":
            {
                "type":"number",
                "description":"(可选)需要填充文本的元素y坐标",
            }
        },
        required=["text","press_enter"]
    )
    async def browser_input(self,
                            text:str,
                            press_enter:bool,
                            index:Optional[int]=None,
                            coordinate_x:Optional[float]=None,
                            coordinate_y:Optional[float]=None)->ToolResult:
        return await self._browser.input(text,press_enter,index,coordinate_x,coordinate_y)

    @tool(
        name="browser_move_mouse",
        description="将鼠标光标移动到浏览器页面的指定位置，哦那个与模拟用户的鼠标移动",
        parameters={
                    "coordinate_x":
                    {
                        "type":"number",
                        "description":"(可选)需要点击的元素的x坐标",
                    },
                    "coordinate_y":
                    {
                        "type":"number",
                        "description":"(可选)需要点击的元素y坐标",
                    }
                },
        required=["coordinate_x","coordinate_y"]
    )
    async def browser_move_mouse(self,coordinate_x:float,coordinate_y:float)->ToolResult:
        return await self._browser.move_mouse(coordinate_x,coordinate_y)

    @tool(
        name = "browser_press_key",
        description="在当前浏览器页面模拟按键，当需要指定特定的键盘操作时使用",
        parameters={
            "key":
            {
                "type":"string",
                "description":"要模拟的按键名称(例如：Enter、tab)、支持键盘上的操作",
            }
        },
        required=["key"],
    )
    async def browser_press_key(self,key:str)->ToolResult:
        return await self._browser.press_key(key)

    @tool(
        name="brower_select_option",
        description="在下拉菜单来找到指定的选项，用于选择下拉菜单栏中的选项卡",
        parameters={
            "index":
            {
                "type":"integer",
                "descrition":"对应下来菜单元素的索引"
            },
            "option":
            {
                "type":"integer",
                "description":"下拉菜单下对应的选项卡"
            }
        },
        required=["index","option"]
    )
    async def browser_select_option(self,index:int,option:int)->ToolResult:
        return await self._browser.select_option

    @tool(
        name = "browser_scroll_up",
        description="向上滚动浏览器页面，必要时直接回到顶部",
        parameters={
            "to_top":
            {
                "type":"boolean",
                "description":"(可选)，没有该字段向上滚动一页，有该字段则直接回到顶部",
            }
        },
        required=[],
    )
    async def browser_scroll_up(self,to_top:Optional[bool])->ToolResult:
        return await self._browser.scroll_up(to_top)

    @tool(
        name = "browser_scroll_down",
        description="向下滚动浏览器页面，必要时直接回到底部",
        parameters={
            "to_down":
            {
                "type":"boolean",
                "description":"(可选)，没有该字段向下滚动一页，有该字段则直接回到底部",
            }
        },
        required=[],
    )
    async def browser_scroll_down(self,to_down:Optional[bool])->ToolResult:
        return await self._browser.scroll_down(to_down)

    @tool(
        name = "browser_console_exec",
        description="在浏览器控制台中执行JavaScript代码，当需要自定义脚本时使用",
        parameters={
            "javascript":
            {
                "type":"string",
                "description":"要制定的JavaScript代码，请注意运行时环境为浏览器控制台"
            }
        },
        required=["javascript"]
    )
    async def browser_console_exec(self,javascript:str)->ToolResult:
        return await self._browser.console_exec(javascript)

    @tool(
        name="browser_console_view",
        description="查看浏览器控制台输出，用于检查JavaScript日志或调试页面错误",
        parameters={
            "max_lines":{
                "type":"integer",
                "description":"(可选)返回的日志最大行数",
            }
        },
        required=[],
    )
    async def browser_console_view(self,max_lines:Optional[int])->ToolResult:
        return await self._browser.console_view(max_lines)
    
    