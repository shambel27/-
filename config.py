"""
TIAM (Transport Infrastructure Asset Management) — የማዋቀሪያ (Config) ፋይል
========================================================================
ይህ ፋይል ከ environment variable ላይ ቅንብሮችን ያነባል።
Render.com ላይ እነዚህን በ Environment Variables ስር ታስገባቸዋለህ።
"""
import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # --- Database ---
    # Render PostgreSQL ዳታቤዝ ከፈጠርክ በኋላ የምታገኘው Internal/External URL እዚህ ይገባል።
    # አካባቢያዊ (local) ሙከራ ለማድረግ ከፈለግህ ያለ DATABASE_URL ቢተው እንኳ SQLite ፋይል ይጠቀማል።
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./tiam_local.db")

    # --- Security ---
    secret_key: str = os.getenv("SECRET_KEY", "CHANGE-THIS-SECRET-KEY-BEFORE-DEPLOY")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480"))  # 8 ሰዓት

    # --- First admin account (first boot only) ---
    first_admin_username: str = os.getenv("FIRST_ADMIN_USERNAME", "admin")
    first_admin_password: str = os.getenv("FIRST_ADMIN_PASSWORD", "ChangeMe#2026")
    first_admin_full_name: str = os.getenv("FIRST_ADMIN_FULL_NAME", "ሲስተም አስተዳዳሪ")

    # --- CORS: ፍሮንትኤንድህ የሚኖርበት URL(ዎች)፣ በኮማ ተለያይተው ---
    cors_origins: str = os.getenv("CORS_ORIGINS", "*")

    class Config:
        env_file = ".env"


settings = Settings()
