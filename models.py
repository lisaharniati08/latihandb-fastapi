# models.py
from sqlalchemy import Column, Integer, String
from database import Base

class Prodi(Base):
   __tablename__ = "prodi"
   id = Column(String(10), primary_key=True, index=True)
   nama = Column(String(100))
   fakultas = Column(String(100))
   
# --- TAMBAHKAN KODE BERIKUT ---
class User(Base):
   __tablename__ = "users"
   id = Column(Integer, primary_key=True, index=True, autoincrement=True)
   username = Column(String(50), unique=True, index=True)
   password = Column(String(255)) # Diset 255 karena hasil hash lumayan panjang
   role = Column(String(20), default="user")
 
