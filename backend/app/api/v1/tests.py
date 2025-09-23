from fastapi import APIRouter, HTTPException, Body
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db.session import SessionLocal
from app.db import models
from typing import Dict, Any

router = APIRouter(tags=["tests"])

@router.post("/tests")
def create_test(suite_id: str = Body(...), name: str = Body(...), type: str = Body(...), config: Dict[str, Any] = Body(default_factory=dict)):
    """Create a new test"""
    with SessionLocal() as db:
        # Verify suite exists
        suite = db.get(models.TestSuite, suite_id)
        if not suite:
            raise HTTPException(404, "Suite not found")
            
        test = models.Test(suite_id=suite_id, name=name, type=type, config=config)
        db.add(test)
        db.commit()
        db.refresh(test)
        return {"id": test.id, "name": test.name, "type": test.type}

@router.get("/tests/{test_id}")
def get_test(test_id: str):
    """Get a test by ID"""
    with SessionLocal() as db:
        test = db.get(models.Test, test_id)
        if not test:
            raise HTTPException(404, "Test not found")
        return {
            "id": test.id,
            "suite_id": test.suite_id,
            "name": test.name,
            "type": test.type,
            "config": test.config,
            "created_at": test.created_at
        }

@router.get("/suites/{suite_id}/tests")
def list_tests(suite_id: str):
    """List all tests in a suite"""
    with SessionLocal() as db:
        tests = db.query(models.Test).filter(models.Test.suite_id == suite_id).all()
        return [
            {
                "id": test.id,
                "name": test.name,
                "type": test.type,
                "config": test.config,
                "created_at": test.created_at
            }
            for test in tests
        ]

@router.delete("/tests/{test_id}")
def delete_test(test_id: str):
    """Delete a test and all its steps"""
    with SessionLocal() as db:
        test = db.get(models.Test, test_id)
        if not test:
            raise HTTPException(404, "Test not found")
        db.delete(test)
        db.commit()
        return {"ok": True}