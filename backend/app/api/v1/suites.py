from fastapi import APIRouter, HTTPException, Body
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.db import models
from typing import List, Dict, Any

router = APIRouter(tags=["suites"])

@router.post("/suites")
def create_suite(tenant_id: str = Body(...), name: str = Body(...), description: str = Body(None)):
    """Create a new test suite"""
    with SessionLocal() as db:
        suite = models.TestSuite(tenant_id=tenant_id, name=name, description=description)
        db.add(suite)
        db.commit()
        db.refresh(suite)
        return {"id": suite.id, "name": suite.name, "description": suite.description}

@router.get("/suites/{suite_id}")
def get_suite(suite_id: str):
    """Get a test suite by ID"""
    with SessionLocal() as db:
        suite = db.get(models.TestSuite, suite_id)
        if not suite:
            raise HTTPException(404, "Suite not found")
        return {
            "id": suite.id,
            "tenant_id": suite.tenant_id,
            "name": suite.name,
            "description": suite.description,
            "created_at": suite.created_at
        }

@router.get("/tenants/{tenant_id}/suites")
def list_suites(tenant_id: str):
    """List all suites for a tenant"""
    with SessionLocal() as db:
        suites = db.query(models.TestSuite).filter(models.TestSuite.tenant_id == tenant_id).all()
        return [
            {
                "id": suite.id,
                "name": suite.name,
                "description": suite.description,
                "created_at": suite.created_at
            }
            for suite in suites
        ]

@router.post("/tenants")
def create_tenant(name: str = Body(...)):
    """Create a new tenant"""
    with SessionLocal() as db:
        tenant = models.Tenant(name=name)
        db.add(tenant)
        db.commit()
        db.refresh(tenant)
        return {"id": tenant.id, "name": tenant.name}