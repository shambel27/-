"""
የመነሻ ዳታ መጫኛ ስክሪፕት (Initial data import)
==========================================
ከቢሮው ነባር የExcel መረጃ የተዘጋጁ data/terminals_seed.json እና data/shelters_seed.json
ፋይሎችን ወደ ዳታቤዝ ይጭናል። አንዴ ብቻ ይሄንን አስኪድ፦

    cd backend
    python seed_from_json.py

(ቀድሞ የገባ መረጃ ካለ ድግግሞሽ እንዳይፈጠር ስም/ኮድ በማመሳከር ይዘላል።)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from app.database import SessionLocal, Base, engine
from app import models

Base.metadata.create_all(bind=engine)

HERE = os.path.dirname(__file__)


def load_json(name):
    path = os.path.join(HERE, "data", name)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def seed_terminals(db):
    items = load_json("terminals_seed.json")
    added = 0
    for item in items:
        exists = db.query(models.Terminal).filter(models.Terminal.name == item["name"]).first()
        if exists:
            continue
        t = models.Terminal(
            name=item.get("name"),
            sub_city=item.get("sub_city"),
            woreda=str(item.get("woreda")) if item.get("woreda") is not None else None,
            coordinates=item.get("coordinates"),
            area_sqm=str(item.get("area_sqm")) if item.get("area_sqm") is not None else None,
            bus_capacity=str(item.get("bus_capacity")) if item.get("bus_capacity") is not None else None,
            taxi_capacity=str(item.get("taxi_capacity")) if item.get("taxi_capacity") is not None else None,
            ground_condition=item.get("ground_condition"),
            has_fence=item.get("has_fence"),
            has_toilet=item.get("has_toilet"),
            has_lighting=item.get("has_lighting"),
            damage_notes=item.get("damage_notes"),
            status=models.AssetStatusEnum.active,
        )
        db.add(t)
        added += 1
    db.commit()
    print(f"[seed] {added} አዲስ ተርሚናል ተመዝግቧል (ጠቅላላ በፋይሉ ውስጥ፦ {len(items)})")


def seed_shelters(db):
    items = load_json("shelters_seed.json")
    added = 0
    for item in items:
        exists = db.query(models.Shelter).filter(models.Shelter.code == item.get("code"),
                                                   models.Shelter.name == item.get("name")).first()
        if exists:
            continue
        status = (models.AssetStatusEnum.active if item.get("status") == "active"
                  else models.AssetStatusEnum.needs_attention)
        s = models.Shelter(
            code=item.get("code"),
            name=item.get("name"),
            sub_city=item.get("sub_city"),
            shelter_type=item.get("shelter_type"),
            status_note=item.get("status_note"),
            status=status,
        )
        db.add(s)
        added += 1
    db.commit()
    print(f"[seed] {added} አዲስ መጠለያ ተመዝግቧል (ጠቅላላ በፋይሉ ውስጥ፦ {len(items)})")


if __name__ == "__main__":
    db = SessionLocal()
    try:
        seed_terminals(db)
        seed_shelters(db)
    finally:
        db.close()
    print("[seed] ተጠናቋል።")
