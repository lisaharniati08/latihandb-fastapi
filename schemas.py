# schemas.py
from pydantic import BaseModel

class ProdiCreate(BaseModel):
   id: str
   nama: str
   fakultas: str


class ProdiUpdate(BaseModel):
    nama: str
    fakultas: str 
 

# --- TAMBAHKAN KODE BERIKUT ---
class UserAuth(BaseModel):
   username: str
   password: str 