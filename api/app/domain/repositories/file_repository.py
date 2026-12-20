from typing import Optional, Protocol

from app.domain.models.file import File

class FileRepository(Protocol):
    async def save(self,file:File)->None:
        ...
    async def get_by_id(self,file_id:str)->Optional[File]:
        ...