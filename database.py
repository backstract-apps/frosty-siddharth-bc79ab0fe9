

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

engine = create_engine(
     "sqlite+libsql:///embedded.db",
     connect_args={
         "sync_url": "libsql://coll-4d070cc3bdc941a99df25af0e2cfad11-mayson.aws-ap-south-1.turso.io",
         "auth_token": "eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.eyJpYXQiOjE3ODA3MjI2NjcsInAiOnsicm9hIjp7Im5zIjpbIjAxOWU5YjU3LTg0MDEtN2IyMC05YTBmLTRlN2I1Y2U4NDQ5NCJdfSwicnciOnsibnMiOlsiMDE5ZTliNTctODQwMS03YjIwLTlhMGYtNGU3YjVjZTg0NDk0Il19fSwicmlkIjoiNjk0MDk3ZGYtYmIzMS00MjlhLWE1ZWEtNzA4MjFkN2Y1M2YzIn0.S-DkrpTM9p48m4mxbbq5fQkYL0XlG05ytehI3mvDH5dSu0nYe5gi3BUoBwTs3e38UhA-AoU_Ky1heFI85lr7Bw",
     },
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)
Base = declarative_base()

