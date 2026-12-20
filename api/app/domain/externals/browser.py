from typing import Optional, Protocol

from app.domain.models.tool_result import ToolResult

class Browser(Protocol):
    async def view_page(self) -> ToolResult:
        """获取当前流浪其页面的内容原源码"""
        ...

    async def navigate(self,url)->ToolResult:
        """传递对应的url使用浏览器导航对应到该页面"""
        ...

    async def restart(self,url:str) -> ToolResult:
        """重启浏览器"""
        ...

    async def click(self,
                    index:Optional[int] = None,
                    coordinate_x:Optional[float] = None,
                    coordinate_y:Optional[float] = None,
                    ) ->ToolResult:
        """点击"""
        ...

    async def input(
            self,
            text:str,
            press_enter:bool,
            index:Optional[int] = None,
            coordinate_x:Optional[float] = None,
            coordinate_y:Optional[float] = None,
    )->ToolResult:
        """传递文本+回车标识"""
        ...

    async def move_mouse(self,coordinate_x:float,coordinate_y:float)->ToolResult:
        """鼠标移动"""

    async def press_key(self,key:str)->ToolResult:
        """传递鼠标标识Enter/Control+C"""
        ...

    async def select_option(self,index:int,option:int)->ToolResult:
        """传递索引+选项序号标识在下拉菜单中选择指定的选项"""
        ...

    async def scroll_up(self,to_top:Optional[bool]=None) -> ToolResult:
        """向上滚动浏览器，如果没传递则向上滚动一页，否则混动到最顶部"""
        ...

    async def scroll_down(self,to_down:Optional[bool]=None)->ToolResult:
        """向下滚动浏览器"""
        ...

    async def screenshot(self,full_page:Optional[bool]=None)->bytes:
        """对当前浏览器截图"""
        ...

    async def console_exec(self,javascript:str)->ToolResult:
        """传递对应的js脚本在浏览器的当前页面控制台执行"""
        ...

    async def console_view(self,max_lines:Optional[int]=None)->ToolResult:
        """传递最大输出行数，获取控制台的输出结果。如果不则表示获取所有工具结果"""
        ...