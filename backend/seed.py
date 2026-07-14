"""Optional: seed the DB with a couple of demo HCPs so the frontend has something to search."""
from app.database import SessionLocal, Base, engine
from app import crud, schemas

Base.metadata.create_all(bind=engine)

db = SessionLocal()
demo_hcps = [
    schemas.HCPCreate(name="Dr. Sharma", specialty="Oncology", institution="Apollo Hospital"),
    schemas.HCPCreate(name="Dr. Smith", specialty="Cardiology", institution="City General"),
    schemas.HCPCreate(name="Dr. Mehta", specialty="Endocrinology", institution="Fortis Clinic"),
]
for hcp in demo_hcps:
    if not crud.find_hcp_by_name(db, hcp.name):
        crud.create_hcp(db, hcp)
        print(f"Seeded {hcp.name}")
db.close()
