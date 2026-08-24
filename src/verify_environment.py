import sys
import importlib

DEPENDENCIES = ["pandas", "pyarrow", "requests", "sqlalchemy", "psycopg2"]


def verify_dependencies():
    print("Verifying Python packages...")
    missing_pkgs = []
    for package in DEPENDENCIES:
        try:
            module = importlib.import_module(package)
            version = getattr(module, "__version__", "unknown")
            print(f"  ✔ {package} (version: {version})")
        except ImportError:
            print(f"  ✘ {package} not found")
            missing_pkgs.append(package)

    if missing_pkgs:
        print("\nMissing packages:", missing_pkgs)
        print("Install them with: pip install -r requirements.txt")
        return False
    return True


def verify_postgres():
    print("\nTesting PostgreSQL connection...")
    try:
        from sqlalchemy import create_engine, text
    except ImportError:
        print("  ✘ SQLAlchemy not installed — please run 'pip install -r requirements.txt'")
        return False

    engine = create_engine(
        "postgresql+psycopg2://dss150p:dss150p_lab@localhost:5432/dss150p_lab"
    )
    try:
        with engine.connect() as conn:
            db_version = conn.execute(text("SELECT version();")).scalar()
            db_name = conn.execute(text("SELECT current_database();")).scalar()
            print(f"  ✔ Connected to database: {db_name}")
            print(f"  ✔ PostgreSQL version: {db_version}")
        return True
    except Exception as e:
        print(f"  ✘ Connection failed: {e}")
        print("  Ensure 'docker compose up -d' is running and the container is healthy.")
        return False


def run_checks():
    deps_ok = verify_dependencies()
    db_ok = verify_postgres()

    print("\n" + "=" * 45)
    if deps_ok and db_ok:
        print("Environment check SUCCESSFUL.")
        sys.exit(0)
    else:
        print("Environment check FAILED — see details above.")
        sys.exit(1)


if __name__ == "__main__":
    run_checks()

