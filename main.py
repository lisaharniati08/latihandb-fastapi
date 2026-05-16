# main.py
from fastapi import FastAPI, Depends, HTTPException, Response, Request
from sqlalchemy.orm import Session
from sqlalchemy import text # Import modul text untuk eksekusi raw query
import models
from schemas import ProdiCreate, ProdiUpdate, UserAuth
from database import SessionLocal, engine

# Import untuk Autentikasi & Env
import os
from dotenv import load_dotenv
import jwt
import datetime
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher 

# Memuat variabel dari file .env
load_dotenv()

# Inisialisasi aplikasi FastAPI
app = FastAPI(title="Praktikum Web API", version="1.0.0")

# Membuat tabel di database (jika belum ada)
models.Base.metadata.create_all(bind=engine)

# KONFIGURASI KEAMANAN & JWT]
# Ambil SECRET_KEY dari .env
SECRET_KEY = os.getenv("SECRET_KEY", "fallback_rahasia_default")
REFRESH_SECRET_KEY = os.getenv("REFRESH_SECRET_KEY", "rahasia_refresh")
ALGORITHM = os.getenv("ALGORITHM", "HS256")

# Umur Token
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 15))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", 7))

# Inisialisasi library untuk hashing password
pwd_context = PasswordHash([BcryptHasher()]) 

# Dependency untuk mendapatkan koneksi database per request
def get_db():
   db = SessionLocal()
   try:
       yield db
   finally:
       db.close()

# Endpoint GET dari MySQL
@app.get("/prodi/", status_code=200, description="Menampilkan data prodi")
def list_prodi(db: Session = Depends(get_db)):
   query = text("SELECT * FROM prodi")
   data_prodi = db.execute(query).mappings().fetchall()
   return {"total": len(data_prodi), "data": data_prodi}  


# Endpoint POST ke MySQL
@app.post("/prodi/", status_code=201, description="Menambahkan data prodi baru ke database")
def create_prodi(pro: ProdiCreate, db: Session = Depends(get_db)):
   try:
       # Eksekusi INSERT query mentah dengan binding parameter untuk cegah SQL Injection
       query = text("INSERT INTO prodi VALUES (:pid, :pnama, :pfakultas)")
       db.execute(query, {"pid": pro.id, "pnama": pro.nama, "pfakultas": pro.fakultas})
       db.commit()       
       return {
               "message": "Data berhasil disimpan",
               "data":{"id": pro.id, "nama": pro.nama, "fakultas": pro.fakultas}
               }
   except Exception as e:
       db.rollback()
       raise HTTPException(status_code=400, detail=str(e))
       # pada project real hindari menampilkan eror apa adanya


# Endpoint PUT ke MySQL
@app.put("/prodi/{prodi_id}", status_code=200, description="Memperbarui data prodi")
def update_prodi(prodi_id: str, pro: ProdiUpdate, db: Session = Depends(get_db)):
    try:
       # Eksekusi UPDATE query mentah dengan binding parameter untuk cegah SQL Injection
       query = text("UPDATE prodi SET nama=:pnama, fakultas=:pfakultas WHERE id=:pid")
       result = db.execute(query, 
                    { 
                    "pid": prodi_id, "pnama": pro.nama, "pfakultas": pro.fakultas 
                    } 
                ) 
       db.commit()
       if result.rowcount == 0:
           raise HTTPException(status_code=404, detail="Prodi tidak ditemukan")
       return {
                "message": "Data berhasil diperbarui",  
                "data": {"id": prodi_id, "nama": pro.nama, "fakultas": pro.fakultas} 
            } 
    except Exception as e:
       db.rollback()
       raise HTTPException(status_code=400, detail=str(e))
    

# Endpoint DELETE ke MySQL
@app.delete("/prodi/{prodi_id}", status_code=200, description="Menghapus data prodi")
def delete_prodi(prodi_id: str, db: Session = Depends(get_db)):
   try:
       # Eksekusi DELETE query mentah dengan binding parameter untuk cegah SQL Injection
       query = text("DELETE FROM prodi WHERE id=:pid")
       result = db.execute(query, {"pid": prodi_id})
       db.commit()
       if result.rowcount == 0:
           raise HTTPException(status_code=404, detail="Prodi tidak ditemukan")
       return {"message": f"Data dengan ID {prodi_id} berhasil dihapus"}
   except Exception as e:
       db.rollback()
       raise HTTPException(status_code=400, detail=str(e))
   


   # Endpoint untuk registrasi user baru
@app.post("/register", status_code=201, tags=["Auth"])
def register_user(user_data: UserAuth, db: Session = Depends(get_db)):
   try:
       # Cek apakah username sudah dipakai
       query_cek = text("SELECT id FROM users WHERE username = :u")
       cek_user = db.execute(query_cek, {"u": user_data.username}).fetchone()
      
       if cek_user:
           raise HTTPException(status_code=400, detail="Username sudah terdaftar")

       # Hash password
       hashed_pw = pwd_context.hash(user_data.password)

       # Simpan ke database MySQL menggunakan Raw Query
       query_insert = text("""INSERT INTO users (username, password, role) 
                            VALUES (:u, :p, :r)""")
       db.execute(query_insert, 
	                {"u": user_data.username, "p": hashed_pw, "r": "admin"} 
                    ) 
       db.commit()
       
       return {"message": "Registrasi berhasil, silakan login"}
   except Exception as e:
       db.rollback()
       raise HTTPException(status_code=400, detail=str(e))
   


   # Endpoint untuk login user
@app.post("/login", tags=["Auth"])
def login_user(user_data: UserAuth, response: Response, db: Session = Depends(get_db)):
   query_user = text("SELECT * FROM users WHERE username = :u")
   user = db.execute(query_user, {"u": user_data.username}).mappings().fetchone()

   if not user or not pwd_context.verify(user_data.password, user["password"]):
       raise HTTPException(status_code=401, detail="Username atau password salah")

   # 1. Buat Access Token (Umur Pendek)
   access_payload = {
       "username": user["username"],
       "role": user["role"],
       "exp": datetime.datetime.now(datetime.timezone.utc) + 
                    datetime.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES) 
   }

   access_token = jwt.encode(access_payload, SECRET_KEY, algorithm=ALGORITHM)

   # 2. Buat Refresh Token (Umur Panjang)
   refresh_payload = {
       "username": user["username"],
       "exp": datetime.datetime.now(datetime.timezone.utc) + 
                    datetime.timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS) 
   }

   refresh_token = jwt.encode(refresh_payload, REFRESH_SECRET_KEY, algorithm=ALGORITHM)

 # 3. Set Keduanya di HttpOnly Cookie
   response.set_cookie(key="access_token", value=access_token, httponly=True, 
                       max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60) 

   response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, 
                       max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60) 

   return {"message": "Login berhasil, token telah diset."}



# Endpoint untuk refresh access token
@app.post("/refresh", tags=["Auth"])
def refresh_access_token(request: Request, response: Response, 
                         db: Session = Depends(get_db)): 
   # Ambil refresh token dari cookie
   refresh_token = request.cookies.get("refresh_token")
   if not refresh_token:
       raise HTTPException(status_code=401, detail="Refresh token tidak ditemukan. Silakan login kembali.") 

   try:
       # Verifikasi Refresh Token menggunakan REFRESH_SECRET_KEY
       payload = jwt.decode(refresh_token, REFRESH_SECRET_KEY, algorithms=[ALGORITHM])
       username = payload.get("username")

       # Ambil data user dari database (untuk memastikan user masih aktif/role terbaru)
       query_user = text("SELECT * FROM users WHERE username = :u")
       user = db.execute(query_user, {"u": username}).mappings().fetchone()

       if not user:
           raise HTTPException(status_code=401, detail="User tidak ditemukan.")

       # Buat Access Token BARU
       new_access_payload = {
           "username": user["username"],
           "role": user["role"],
           "exp": datetime.datetime.now(datetime.timezone.utc) + 
                    datetime.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES) 
       }

       new_access_token = jwt.encode(new_access_payload, SECRET_KEY, 
                                     algorithm=ALGORITHM) 

       # Timpa access_token lama di cookie dengan yang baru
       response.set_cookie(key="access_token", value=new_access_token, httponly=True, 
                           max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60) 

       return {"message": "Access token berhasil diperbarui."}

   except jwt.ExpiredSignatureError:
       raise HTTPException(status_code=401, detail="Refresh token kedaluwarsa. Silakan login kembali.") 
   
   except jwt.InvalidTokenError:
       raise HTTPException(status_code=401, detail="Refresh token tidak valid.")



# DEPENDENCY PROTEKSI
def verify_token(request: Request):
   access_token = request.cookies.get("access_token")
   if not access_token:
       raise HTTPException(status_code=403, detail="Akses ditolak. Access Token tidak ditemukan.") 
   try:
       decoded_data = jwt.decode(access_token, SECRET_KEY, algorithms=[ALGORITHM])
       return decoded_data
   except jwt.ExpiredSignatureError:
       raise HTTPException(status_code=401, detail="Access Token kedaluwarsa. Silakan gunakan endpoint /refresh.") 
   
   except jwt.InvalidTokenError:
       raise HTTPException(status_code=401, detail="Access Token tidak valid.")
   


   # Endpoint yang dilindungi, hanya bisa diakses dengan token yang valid
@app.get("/profil", tags=["Protected"])
def profil_user(user_info: dict = Depends(verify_token)):
   # user_info secara otomatis berisi data dari return fungsi verify_token
   return {
       "message": "Selamat datang di area rahasia",
       "data_login": user_info
   }




# Endpoint untuk logout user   
@app.post("/logout", tags=["Auth"])
def logout_user(response: Response):
   # Menghapus cookie access_token dan refresh_token dari browser
   response.delete_cookie("access_token")
   response.delete_cookie("refresh_token")
   return {"message": "Logout berhasil, cookie telah dihapus."}
 
