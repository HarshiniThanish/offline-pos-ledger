
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)

class Base(DeclarativeBase):
    pass

'''Component	Responsibility
load_dotenv()	Loads database credentials
create_engine()	Creates database connection infrastructure
pool_pre_ping	Checks connections before reusing them
SessionLocal	Creates database sessions
Base	Parent class for our database models'''