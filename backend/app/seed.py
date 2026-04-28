from .database import Base, engine
from .demo_data import seed_demo_data


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    seed_demo_data()
    print("Demo seed data is ready.")


if __name__ == "__main__":
    seed()
