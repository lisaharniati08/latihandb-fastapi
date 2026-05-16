# database.py
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Tambahkan import untuk load_dotenv
from dotenv import load_dotenv

# Memuat variabel dari file .env
load_dotenv()

# Format URL: mysql+pymysql://username:password@host:port/nama_database
SQLALCHEMY_DATABASE_URL = "mysql+pymysql://root:@localhost:3306/siakad"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base() 